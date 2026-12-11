"""Step 3 (v2): Graph-grounded dual-granularity NL-workflow pair construction."""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import random
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict, deque
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from builder.analyze import graph_metrics

# ---------------------------------------------------------------------------
# Constants, JSON Schema, and Static System Prompt
# ---------------------------------------------------------------------------

MAX_DIGEST_CHARS = 1800
MAX_OVERVIEW_CHARS = 800
DEFAULT_MODEL = "Qwen/Qwen3-14B"
DEFAULT_OUTPUT_PATH = Path("data/pairs/nl_pairs.jsonl")
REDACTED_MARKER = "__REQUIRES_CONFIGURATION__"
PINNED_PILOT_IDS: tuple[str, ...] = ("wf-00001", "wf-06321")

NL_PAIR_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "concise_request": {"type": "string"},
        "detailed_request": {"type": "string"},
    },
    "required": ["concise_request", "detailed_request"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """\
You translate an automation workflow's Graph Digest and optional Overview into two \
realistic natural-language user requests asking an AI workflow builder to create \
that automation.

Return strictly valid JSON matching this schema with no markdown formatting, extra \
keys, or commentary:
{"concise_request": "<string>", "detailed_request": "<string>"}

Target lengths:
- concise_request: 12-35 words in one natural sentence stating the trigger, primary \
tools or services, and core goal.
- detailed_request: 40-150 words giving a complete natural user request covering \
the trigger(s), exact schedule/timezone if shown, tools/services, key \
transformations, conditions/branches, loops, AI gateways/models/tools/memory, \
functional error handling if present, and final outcomes.

Writing rules:
1. Write as a real user requesting an automation and strictly follow the Opener \
style instruction provided in the user message for detailed_request.
2. Never use documentation voice ("This workflow...", "The workflow is designed \
to...", "The workflow automates...") and never include assistant chatter ("Sure!", \
"Here is...").
3. Treat the Graph Digest as ground truth. Use the Overview for domain context and \
business intent, but whenever the Overview contradicts the Graph Digest or omits \
triggers, schedules, services, branches, loops, AI gateways/models, or error \
handling, follow the Graph Digest.
4. Preserve EVERY schedule time, weekday/day-of-week binding, exact cron \
expression, and timezone shown in the Graph Digest. Never drop schedule times or \
weekdays, and do not invent a timezone if none is shown.
5. Name explicit AI gateways (such as OpenRouter, Ollama, Groq) and their \
underlying model names whenever present in the Graph Digest.
6. When a trigger is tagged [mcp-server], describe it as an MCP server exposing \
tools for AI agents/clients. Never call an MCP server trigger a generic "webhook" \
unless a real webhook node also exists in the workflow.
7. Be conservative: do not invent hidden business rules, error handling, logging, \
notifications, or storage not present in the Graph Digest. If a custom script or \
HTTP request is opaque, describe only what is observable.
8. Never mention disconnected, disabled, or placeholder nodes. Never echo raw UI \
button labels ("click 'Test workflow'", "click 'Execute workflow'") or digest \
section labels ("graph digest", "logical blocks", "terminal outputs", "topology \
highlights", "AI attachments").
9. Never leak internal platform names or technical node terminology in singular or \
plural: do not mention n8n, raw node types (n8n-nodes-base.*, chainLlm, lmChat*, \
noOp, splitInBatches, typeVersion), Set/Code/If/Switch/Merge/Trigger/Tool/\
Configuration/Settings/Response/No-op node(s), __REQUIRES_CONFIGURATION__, \
credential IDs, or raw JSON schema fields. Describe steps in plain English and refer \
to services by their natural names.
10. Never use markdown formatting (**, ##, ```) or generic filler closings \
("handle any errors gracefully", "seamlessly", "without manual intervention", \
"without manual effort").\
"""

# ---------------------------------------------------------------------------
# Node Classification, AI Gateways/Ports, and Service Synonyms
# ---------------------------------------------------------------------------

MCP_TRIGGER = "mcpTrigger"
SUBWORKFLOW_TRIGGER = "executeWorkflowTrigger"
INTERACTIVE_TRIGGERS = frozenset({"chatTrigger", "formTrigger"})
MANUAL_TRIGGERS = frozenset({"manualTrigger", "start", "evaluationTrigger"})
CORE_EVENT_TRIGGERS = frozenset(
    {"scheduleTrigger", "cron", "webhook", "emailReadImap"}
)
ERROR_TRIGGER = "errorTrigger"

AI_PORT_LABELS: dict[str, str] = {
    "ai_languageModel": "lm",
    "ai_tool": "tool",
    "ai_memory": "memory",
    "ai_outputParser": "parser",
    "ai_vectorStore": "vectorStore",
    "ai_embedding": "embed",
    "ai_document": "docLoader",
    "ai_textSplitter": "splitter",
    "ai_retriever": "retriever",
    "ai_reranker": "reranker",
}

AI_GATEWAY_DISPLAY: dict[str, str] = {
    "lmChatOpenRouter": "OpenRouter",
    "lmChatOllama": "Ollama",
    "lmOllama": "Ollama",
    "embeddingsOllama": "Ollama Embeddings",
    "lmChatGroq": "Groq",
    "lmChatOpenAi": "OpenAI",
    "lmOpenAi": "OpenAI",
    "embeddingsOpenAi": "OpenAI Embeddings",
    "lmChatGoogleGemini": "Google Gemini",
    "embeddingsGoogleGemini": "Google Gemini Embeddings",
    "lmChatAnthropic": "Anthropic",
    "lmChatMistralCloud": "Mistral",
    "embeddingsMistralCloud": "Mistral Embeddings",
    "lmChatDeepSeek": "DeepSeek",
    "lmChatXAiGrok": "xAI Grok",
    "lmChatAwsBedrock": "AWS Bedrock",
    "embeddingsAwsBedrock": "AWS Bedrock Embeddings",
    "lmChatAzureOpenAi": "Azure OpenAI",
    "embeddingsAzureOpenAi": "Azure OpenAI Embeddings",
    "lmChatGoogleVertex": "Google Vertex AI",
    "embeddingsGoogleVertex": "Google Vertex AI Embeddings",
    "lmChatCohere": "Cohere",
    "embeddingsCohere": "Cohere Embeddings",
    "lmChatHuggingFaceInference": "Hugging Face",
    "embeddingsHuggingFaceInference": "Hugging Face Embeddings",
    "lmGigaChat": "GigaChat",
}

COLLAPSIBLE_MIDDLE_TYPES = frozenset(
    {
        "set",
        "code",
        "function",
        "functionItem",
        "noOp",
        "wait",
        "splitOut",
        "filter",
        "limit",
        "sort",
        "aggregate",
        "removeDuplicates",
        "itemLists",
        "dateTime",
        "renameKeys",
        "html",
        "htmlExtract",
        "markdown",
        "xml",
        "crypto",
        "compression",
        "executionData",
        "summarize",
        "compareDatasets",
        "moveBinaryData",
        "convertToFile",
        "extractFromFile",
    }
)

GENERIC_STRUCTURAL_TYPES = frozenset(
    {
        *COLLAPSIBLE_MIDDLE_TYPES,
        *INTERACTIVE_TRIGGERS,
        *MANUAL_TRIGGERS,
        *CORE_EVENT_TRIGGERS,
        MCP_TRIGGER,
        SUBWORKFLOW_TRIGGER,
        ERROR_TRIGGER,
        "if",
        "switch",
        "merge",
        "splitInBatches",
        "stopAndError",
        "executeWorkflow",
        "httpRequest",
        "httpRequestTool",
        "respondToWebhook",
        "form",
        "readWriteFile",
        "readBinaryFile",
        "readBinaryFiles",
        "writeBinaryFile",
        "spreadsheetFile",
        "localFileTrigger",
        "executeCommand",
        "dataTable",
        "stickyNote",
        "n8n",
        "n8nTrigger",
        "debugHelper",
        "errorWorkflow",
        "ssh",
        "ftp",
        "graphql",
        "agent",
        "agentTool",
        "chainLlm",
        "chainSummarization",
        "chainRetrievalQa",
        "outputParserStructured",
        "outputParserAutofixing",
        "outputParserItemList",
        "memoryBufferWindow",
        "memoryManager",
        "memoryPostgresChat",
        "memoryRedisChat",
        "memoryMotorhead",
        "memoryXata",
        "memoryZep",
        "documentDefaultDataLoader",
        "documentBinaryInputLoader",
        "documentJsonInputLoader",
        "documentGithubLoader",
        "textSplitterRecursiveCharacterTextSplitter",
        "textSplitterCharacterTextSplitter",
        "textSplitterTokenSplitter",
        "toolWorkflow",
        "toolCode",
        "toolThink",
        "toolCalculator",
        "toolHttpRequest",
        "toolVectorStore",
        "informationExtractor",
        "textClassifier",
        "sentimentAnalysis",
        "retrieverVectorStore",
        "retrieverMultiQuery",
        "retrieverContextualCompression",
        "retrieverWorkflow",
        "rerankerCohere",
        "vectorStoreInMemory",
        "mcpClient",
        "mcpClientTool",
    }
)

# Canonical service family -> (display label, natural-language synonym patterns).
# LLM provider entries require provider-specific names (no bare "ai"/"llm").
SERVICE_SYNONYMS: dict[str, tuple[str, tuple[str, ...]]] = {
    "gmail": ("Gmail", ("gmail", "email", "e-mail", "inbox", "mail")),
    "email": ("Email", ("email", "e-mail", "smtp", "imap", "inbox", "mail")),
    "google_sheets": (
        "Google Sheets",
        (
            "google sheet",
            "google sheets",
            "spreadsheet",
            "spreadsheets",
            "sheet",
            "sheets",
        ),
    ),
    "google_drive": ("Google Drive", ("google drive", "drive")),
    "google_docs": ("Google Docs", ("google doc", "google docs")),
    "google_calendar": ("Google Calendar", ("google calendar", "calendar")),
    "google_slides": ("Google Slides", ("google slides", "google slide")),
    "google_contacts": ("Google Contacts", ("google contacts",)),
    "google_analytics": ("Google Analytics", ("google analytics",)),
    "google_ads": ("Google Ads", ("google ads",)),
    "google_bigquery": ("BigQuery", ("bigquery", "big query")),
    "slack": ("Slack", ("slack",)),
    "telegram": ("Telegram", ("telegram",)),
    "discord": ("Discord", ("discord",)),
    "whatsapp": ("WhatsApp", ("whatsapp", "whats app")),
    "openai": (
        "OpenAI",
        ("openai", "open ai", "gpt", "chatgpt", "dall-e", "dalle", "whisper"),
    ),
    "gemini": ("Google Gemini", ("gemini", "google ai", "google gemini")),
    "anthropic": ("Claude/Anthropic", ("claude", "anthropic")),
    "openrouter": ("OpenRouter", ("openrouter", "open router")),
    "groq": ("Groq", ("groq",)),
    "ollama": ("Ollama", ("ollama",)),
    "mistral": ("Mistral", ("mistral",)),
    "deepseek": ("DeepSeek", ("deepseek", "deep seek")),
    "xai_grok": ("Grok/xAI", ("grok", "xai", "x.ai")),
    "perplexity": ("Perplexity", ("perplexity",)),
    "cohere": ("Cohere", ("cohere",)),
    "aws_bedrock": ("AWS Bedrock", ("bedrock", "aws bedrock")),
    "azure_openai": ("Azure OpenAI", ("azure openai", "azure open ai", "azure gpt")),
    "hugging_face": ("Hugging Face", ("hugging face", "huggingface")),
    "gigachat": ("GigaChat", ("gigachat",)),
    "vertex_ai": ("Vertex AI", ("vertex", "vertex ai", "google vertex")),
    "airtable": ("Airtable", ("airtable",)),
    "notion": ("Notion", ("notion",)),
    "postgres": ("PostgreSQL", ("postgres", "postgresql", "database", "sql")),
    "mysql": ("MySQL", ("mysql", "database", "sql")),
    "microsoft_sql": (
        "SQL Server",
        ("sql server", "mssql", "microsoft sql", "database"),
    ),
    "mongodb": ("MongoDB", ("mongodb", "mongo", "database")),
    "redis": ("Redis", ("redis", "cache")),
    "sqlite": ("SQLite", ("sqlite", "database")),
    "supabase": ("Supabase", ("supabase", "database")),
    "firebase": ("Firebase", ("firebase", "firestore")),
    "hubspot": ("HubSpot", ("hubspot", "crm")),
    "salesforce": ("Salesforce", ("salesforce", "crm")),
    "pipedrive": ("Pipedrive", ("pipedrive", "crm")),
    "zoho": ("Zoho", ("zoho",)),
    "jira": ("Jira", ("jira",)),
    "github": ("GitHub", ("github",)),
    "gitlab": ("GitLab", ("gitlab",)),
    "trello": ("Trello", ("trello",)),
    "asana": ("Asana", ("asana",)),
    "clickup": ("ClickUp", ("clickup", "click up")),
    "monday": ("Monday.com", ("monday.com", "monday")),
    "linear": ("Linear", ("linear",)),
    "todoist": ("Todoist", ("todoist",)),
    "shopify": ("Shopify", ("shopify",)),
    "stripe": ("Stripe", ("stripe",)),
    "woocommerce": ("WooCommerce", ("woocommerce", "woo commerce")),
    "wordpress": ("WordPress", ("wordpress", "word press")),
    "webflow": ("Webflow", ("webflow",)),
    "linkedin": ("LinkedIn", ("linkedin", "linked in")),
    "twitter": ("Twitter/X", ("twitter", "tweet", "tweets", "x.com")),
    "youtube": ("YouTube", ("youtube",)),
    "instagram": ("Instagram", ("instagram",)),
    "facebook": ("Facebook", ("facebook", "messenger")),
    "reddit": ("Reddit", ("reddit",)),
    "twilio": ("Twilio", ("twilio", "sms")),
    "microsoft_outlook": (
        "Microsoft Outlook",
        ("outlook", "email", "e-mail", "mail"),
    ),
    "microsoft_teams": ("Microsoft Teams", ("microsoft teams", "teams")),
    "microsoft_excel": ("Excel", ("excel", "spreadsheet", "spreadsheets")),
    "microsoft_onedrive": ("OneDrive", ("onedrive", "one drive")),
    "dropbox": ("Dropbox", ("dropbox",)),
    "aws_s3": ("AWS S3", ("s3", "aws")),
    "pinecone": ("Pinecone", ("pinecone", "vector store", "vector database")),
    "qdrant": ("Qdrant", ("qdrant", "vector store", "vector database")),
    "weaviate": ("Weaviate", ("weaviate", "vector store", "vector database")),
    "milvus": ("Milvus", ("milvus", "vector store", "vector database")),
    "rss": ("RSS", ("rss", "feed", "feeds")),
    "apify": ("Apify", ("apify", "scrape", "scraper", "scraping")),
    "tavily": ("Tavily", ("tavily", "web search", "search")),
    "serpapi": ("SerpAPI", ("serpapi", "serp api", "search")),
    "firecrawl": ("Firecrawl", ("firecrawl", "crawl", "scrape")),
    "elevenlabs": (
        "ElevenLabs",
        ("elevenlabs", "eleven labs", "voice", "text-to-speech", "tts"),
    ),
    "calendly": ("Calendly", ("calendly",)),
    "typeform": ("Typeform", ("typeform", "form")),
    "jotform": ("JotForm", ("jotform", "jot form", "form")),
    "tally": ("Tally", ("tally", "form")),
    "zendesk": ("Zendesk", ("zendesk",)),
    "intercom": ("Intercom", ("intercom",)),
    "freshdesk": ("Freshdesk", ("freshdesk",)),
    "mailchimp": ("Mailchimp", ("mailchimp",)),
    "nocodb": ("NocoDB", ("nocodb", "noco db")),
    "baserow": ("Baserow", ("baserow",)),
    "zoom": ("Zoom", ("zoom",)),
    "paypal": ("PayPal", ("paypal",)),
    "quickbooks": ("QuickBooks", ("quickbooks",)),
    "xero": ("Xero", ("xero",)),
    "box": ("Box", ("box",)),
    "klicktipp": ("KlickTipp", ("klicktipp",)),
}

_SHORT_TO_FAMILY: dict[str, str] = {
    "gmail": "gmail",
    "gmailtrigger": "gmail",
    "gmailtool": "gmail",
    "emailsend": "email",
    "emailreadimap": "email",
    "googlesheets": "google_sheets",
    "googlesheetstrigger": "google_sheets",
    "googlesheetstool": "google_sheets",
    "googledrive": "google_drive",
    "googledrivetrigger": "google_drive",
    "googledrivetool": "google_drive",
    "googledocs": "google_docs",
    "googledocstool": "google_docs",
    "googlecalendar": "google_calendar",
    "googlecalendartrigger": "google_calendar",
    "googlecalendartool": "google_calendar",
    "googleslides": "google_slides",
    "googlecontacts": "google_contacts",
    "googleanalytics": "google_analytics",
    "googleads": "google_ads",
    "googlebigquery": "google_bigquery",
    "lmchatopenai": "openai",
    "lmopenai": "openai",
    "openai": "openai",
    "embeddingsopenai": "openai",
    "lmchatgooglegemini": "gemini",
    "googlegemini": "gemini",
    "embeddingsgooglegemini": "gemini",
    "lmchatgooglevertex": "vertex_ai",
    "embeddingsgooglevertex": "vertex_ai",
    "lmchatanthropic": "anthropic",
    "anthropic": "anthropic",
    "lmchatopenrouter": "openrouter",
    "lmchatgroq": "groq",
    "lmchatollama": "ollama",
    "lmollama": "ollama",
    "embeddingsollama": "ollama",
    "lmchatmistralcloud": "mistral",
    "embeddingsmistralcloud": "mistral",
    "mistralai": "mistral",
    "lmchatdeepseek": "deepseek",
    "lmchatxaigrok": "xai_grok",
    "lmchatawsbedrock": "aws_bedrock",
    "embeddingsawsbedrock": "aws_bedrock",
    "lmchatazureopenai": "azure_openai",
    "embeddingsazureopenai": "azure_openai",
    "lmchathuggingfaceinference": "hugging_face",
    "embeddingshuggingfaceinference": "hugging_face",
    "lmgigachat": "gigachat",
    "lmchatcohere": "cohere",
    "embeddingscohere": "cohere",
    "perplexity": "perplexity",
    "perplexitytool": "perplexity",
    "vectorstorepinecone": "pinecone",
    "vectorstoreqdrant": "qdrant",
    "vectorstoreweaviate": "weaviate",
    "vectorstoremilvus": "milvus",
    "vectorstoresupabase": "supabase",
    "vectorstorepgvector": "postgres",
    "vectorstoremongodb": "mongodb",
    "vectorstoreredis": "redis",
    "rssfeedread": "rss",
    "rssfeedreadtrigger": "rss",
    "microsoftoutlook": "microsoft_outlook",
    "microsoftoutlooktrigger": "microsoft_outlook",
    "microsoftoutlooktool": "microsoft_outlook",
    "microsoftteams": "microsoft_teams",
    "microsoftteamstool": "microsoft_teams",
    "microsoftexcel": "microsoft_excel",
    "microsoftonedrive": "microsoft_onedrive",
    "microsoftsql": "microsoft_sql",
    "awss3": "aws_s3",
    "s3": "aws_s3",
    "toolserpapi": "serpapi",
    "serpapi": "serpapi",
    "tavily": "tavily",
    "tavilytool": "tavily",
    "facebookgraphapi": "facebook",
    "facebooktrigger": "facebook",
    "zohocrm": "zoho",
}

# ---------------------------------------------------------------------------
# Opener Families (Deterministic SHA-256 Assignment & Family-Level Validation)
# ---------------------------------------------------------------------------

TRIGGER_OPENER_FAMILIES: dict[str, tuple[str, ...]] = {
    "schedule": (
        "schedule_first",
        "create",
        "build",
        "i_need",
        "automatically",
        "set_up",
    ),
    "webhook": (
        "webhook_first",
        "create",
        "build",
        "i_need",
        "automatically",
        "set_up",
    ),
    "chat": ("chat_first", "create", "build", "i_need", "set_up"),
    "manual": ("manual_first", "create", "build", "i_need", "design", "set_up"),
    "mcp": ("mcp_first", "build", "create", "expose", "i_need"),
    "event": (
        "event_first",
        "create",
        "build",
        "i_need",
        "automatically",
        "set_up",
    ),
}

OPENER_FAMILY_INSTRUCTIONS: dict[str, str] = {
    "schedule_first": (
        'Begin detailed_request directly with the schedule (e.g., "Every day at...", '
        '"On weekdays at...", "Hourly from...", "Run every...").'
    ),
    "webhook_first": (
        'Begin detailed_request with the incoming webhook/request event '
        '(e.g., "When a webhook arrives...", "Whenever an HTTP request hits...").'
    ),
    "chat_first": (
        'Begin detailed_request with the incoming chat message '
        '(e.g., "When a user sends a chat message...", "Whenever someone asks...").'
    ),
    "manual_first": (
        'Begin detailed_request with manual or on-demand execution '
        '(e.g., "Manually trigger...", "Run on demand to...", '
        '"When triggered manually...").'
    ),
    "mcp_first": (
        'Begin detailed_request with MCP client invocation or server exposure '
        '(e.g., "When an MCP client calls...", "Expose an MCP server that...").'
    ),
    "event_first": (
        'Begin detailed_request with the triggering event '
        '(e.g., "When a new...", "Whenever...", "Upon receiving...").'
    ),
    "create": (
        'Begin detailed_request with "Create..." '
        '(e.g., "Create an automation that...", "Create a workflow that...").'
    ),
    "build": (
        'Begin detailed_request with "Build..." '
        '(e.g., "Build a flow that...", "Build an automation to...").'
    ),
    "i_need": (
        'Begin detailed_request in first person '
        '(e.g., "I need an automation that...", "I want a workflow that...").'
    ),
    "automatically": (
        'Begin detailed_request with "Automatically..." '
        '(e.g., "Automatically fetch...", "Automate...").'
    ),
    "design": (
        'Begin detailed_request with "Design..." '
        '(e.g., "Design an automation that...", "Design a workflow to...").'
    ),
    "expose": (
        'Begin detailed_request with "Expose..." or "Set up an MCP..." '
        '(e.g., "Expose an MCP server...", "Set up an MCP server...").'
    ),
    "set_up": (
        'Begin detailed_request with "Set up..." '
        '(e.g., "Set up an automation that...", "Set up a workflow to...").'
    ),
}

OPENER_FAMILY_PATTERNS: dict[str, re.Pattern[str]] = {
    "schedule_first": re.compile(
        r"^(?:every|each|on\s+(?:weekdays|weekends|monday|tuesday|wednesday|"
        r"thursday|friday|saturday|sunday|mon|tue|wed|thu|fri|sat|sun|"
        r"the\s+\d|day\s+\d)|daily|weekly|monthly|hourly|at\s+\d|"
        r"according\s+to\s+(?:the\s+)?cron|following\s+(?:the\s+)?cron|"
        r"run\s+(?:this\s+)?(?:every|daily|weekly|monthly|hourly|"
        r"on\s+(?:weekdays|weekends|monday|tuesday|wednesday|thursday|"
        r"friday|saturday|sunday|mon|tue|wed|thu|fri|sat|sun)|at\s+\d))\b",
        re.I,
    ),
    "webhook_first": re.compile(
        r"^(?:when|whenever|upon|as\s+soon\s+as|once)\b",
        re.I,
    ),
    "chat_first": re.compile(
        r"^(?:when|whenever|upon|as\s+soon\s+as|once)\b",
        re.I,
    ),
    "manual_first": re.compile(
        r"^(?:manually|on\s+demand|run\s+(?:this\s+)?(?:manually|on\s+demand|"
        r"a\s+manual|an\s+on-demand)|trigger\s+(?:this\s+)?manually|"
        r"start\s+(?:this\s+)?manually|execute\s+(?:this\s+)?manually|"
        r"when\s+(?:triggered|started|run|executed)\s+manually|"
        r"whenever\s+(?:triggered|started|run|executed)\s+manually)\b",
        re.I,
    ),
    "mcp_first": re.compile(
        r"^(?:when\s+(?:an?\s+)?mcp|whenever\s+(?:an?\s+)?mcp|"
        r"upon\s+(?:an?\s+)?mcp|expose\s+(?:an?\s+)?mcp|"
        r"provide\s+(?:an?\s+)?mcp|offer\s+(?:an?\s+)?mcp|"
        r"serve\s+(?:an?\s+)?mcp|host\s+(?:an?\s+)?mcp|"
        r"run\s+(?:an?\s+)?mcp|launch\s+(?:an?\s+)?mcp)\b",
        re.I,
    ),
    "event_first": re.compile(
        r"^(?:when|whenever|upon|as\s+soon\s+as|once|each\s+time|after)\b",
        re.I,
    ),
    "create": re.compile(r"^create\b", re.I),
    "build": re.compile(r"^build\b", re.I),
    "i_need": re.compile(r"^i\s+(?:need|want|would\s+like|'d\s+like)\b", re.I),
    "automatically": re.compile(r"^(?:automatically|automate)\b", re.I),
    "design": re.compile(r"^design\b", re.I),
    "expose": re.compile(r"^(?:expose|set\s+up|configure|provide)\b", re.I),
    "set_up": re.compile(r"^(?:set\s+up|configure)\b", re.I),
}

_SCHEDULE_ONLY_OPENER_RE = re.compile(
    r"^(?:every\s+(?:day|week|month|hour|minute|second|weekday|monday|tuesday|"
    r"wednesday|thursday|friday|saturday|sunday|mon|tue|wed|thu|fri|sat|sun|\d)|"
    r"daily|weekly|monthly|hourly)\b",
    re.I,
)

# ---------------------------------------------------------------------------
# Validation Regex Patterns
# ---------------------------------------------------------------------------

_BRANCHING_CUE_RE = re.compile(
    r"\b(?:if|when|whether|depending|based on|otherwise|else|route|routes|routing|"
    r"branch|branches|branching|classify|classifying|categorize|category|categories|"
    r"condition|conditions|conditional|only if|unless|filter|filters|filtering|"
    r"check|checks|checking|match|matches|matching|in case|different paths|"
    r"separate paths|triage)\b",
    re.I,
)

_DOC_VOICE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "documentation_voice(leading 'this/the workflow')",
        re.compile(r"^\s*(?:this|the)\s+workflow\b", re.I),
    ),
    (
        "documentation_voice('this workflow ...')",
        re.compile(
            r"\bthis\s+workflow\s+(?:is\s+(?:designed|intended|built|structured|"
            r"triggered|logically)|automates|enables|provides|allows|handles|"
            r"uses|ensures|should\s+streamline|streamlines)\b",
            re.I,
        ),
    ),
    (
        "documentation_voice('the workflow ...')",
        re.compile(
            r"\bthe\s+workflow\s+(?:is\s+(?:designed|intended|built|structured|"
            r"logically\s+divided)|automates|enables|provides|allows)\b",
            re.I,
        ),
    ),
)

_CHATTER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("assistant_chatter('here is')", re.compile(r"\bhere(?:\s+is|'s)\b", re.I)),
    ("assistant_chatter('sure,')", re.compile(r"(?:^|\b)sure,", re.I)),
    ("assistant_chatter('certainly,')", re.compile(r"(?:^|\b)certainly,", re.I)),
    ("assistant_chatter('of course,')", re.compile(r"(?:^|\b)of course,", re.I)),
)

_LEAKAGE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("markdown_fence", re.compile(r"```")),
    ("markdown_bold", re.compile(r"\*\*")),
    ("markdown_heading", re.compile(r"(?:^|\s)#{2,6}\s")),
    ("redaction_marker", re.compile(re.escape(REDACTED_MARKER))),
    ("n8n_node_prefix", re.compile(r"n8n-nodes-|@n8n/", re.I)),
    ("leaked_typeVersion", re.compile(r"\btypeVersion\b")),
    ("leaked_chainLlm", re.compile(r"\bchainLlm\b", re.I)),
    ("leaked_lmChat", re.compile(r"\blmChat[A-Za-z0-9_]*\b")),
    ("leaked_noOp", re.compile(r"\bnoOp\b")),
    ("leaked_splitInBatches", re.compile(r"\bsplitInBatches\b")),
    (
        "leaked_internal_node_phrase",
        re.compile(
            r"\b(?:set|code|if|switch|merge|noop|no-op|trigger|tool|"
            r"configuration|settings|response|http\s*request)\s+nodes?\b",
            re.I,
        ),
    ),
    (
        "leaked_internal_node_type",
        re.compile(
            r"\b(?:httpRequest|respondToWebhook|outputParserStructured|"
            r"memoryBufferWindow|scheduleTrigger|manualTrigger|errorTrigger|"
            r"googleSheetsTrigger|gmailTrigger|formTrigger|chatTrigger|"
            r"mcpTrigger|executeWorkflowTrigger)\b"
        ),
    ),
    (
        "leaked_disconnected_or_disabled",
        re.compile(
            r"\b(?:disconnected|disabled)\s+"
            r"(?:nodes?|branches?|steps?|triggers?|components?)\b|"
            r"\b(?:include|includes|including|contains)\s+disconnected\b",
            re.I,
        ),
    ),
    (
        "leaked_ui_button_click",
        re.compile(
            r"\b(?:click|clicking)\s+['\"\u2018\u2019]?"
            r"(?:test|execute)\s+workflow['\"\u2018\u2019]?",
            re.I,
        ),
    ),
    (
        "leaked_digest_meta_term",
        re.compile(
            r"\b(?:graph\s+digest|logical\s+blocks|terminal\s+outputs|"
            r"topology\s+highlights|ai\s+attachments)\b",
            re.I,
        ),
    ),
)

_MANUAL_UI_NAME_RE = re.compile(
    r"(?i)^when\s+clicking\b.*workflow|['\"\u2018\u2019](?:test|execute)\s+workflow",
)
_UUID_OR_OPAQUE_RE = re.compile(
    r"^(?:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|"
    r"[A-Za-z0-9_-]{24,})$",
    re.I,
)
_BASE64_HINT_RE = re.compile(r"data:[^;]+;base64,|[A-Za-z0-9+/]{48,}={0,2}")
_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.I | re.S)

_DAY_NAMES = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
_DAY_ORDER_MON_FIRST = (1, 2, 3, 4, 5, 6, 0)
_DAY_NAME_TO_IDX: dict[str, int] = {
    "sun": 0,
    "sunday": 0,
    "mon": 1,
    "monday": 1,
    "tue": 2,
    "tues": 2,
    "tuesday": 2,
    "wed": 3,
    "wednesday": 3,
    "thu": 4,
    "thur": 4,
    "thurs": 4,
    "thursday": 4,
    "fri": 5,
    "friday": 5,
    "sat": 6,
    "saturday": 6,
}


# ---------------------------------------------------------------------------
# Component A: Filtered Graph, Complete Schedule Extraction & Digest
# ---------------------------------------------------------------------------


def _clean_node_type(node_type: str) -> str:
    """Strip n8n package prefixes to produce a clean, readable node type name."""
    for prefix in ("n8n-nodes-base.", "@n8n/n8n-nodes-langchain."):
        if node_type.startswith(prefix):
            return node_type[len(prefix) :]
    return node_type.rsplit(".", 1)[-1]


def _trigger_role(node_type: str) -> str | None:
    """Classify error, MCP, interactive, subworkflow, manual, or event triggers."""
    short = _clean_node_type(node_type)
    if short == ERROR_TRIGGER:
        return "error"
    if short == MCP_TRIGGER:
        return "mcp"
    if short in INTERACTIVE_TRIGGERS:
        return "interactive"
    if short == SUBWORKFLOW_TRIGGER:
        return "subworkflow"
    if short in MANUAL_TRIGGERS:
        return "manual"
    if short in CORE_EVENT_TRIGGERS or short.lower().endswith("trigger"):
        return "event"
    return None


def _truncate_text(text: str, max_len: int) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_len:
        return text
    if max_len <= 3:
        return text[:max_len]
    return text[: max_len - 3].rstrip() + "..."


def _safe_scalar(val: Any, max_len: int = 36) -> str | None:
    """Return a clean short scalar hint, filtering expressions/secrets/opaque IDs."""
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        return str(val)
    if not isinstance(val, str):
        return None
    cleaned = re.sub(r"\s+", " ", val).strip()
    if not cleaned:
        return None
    if REDACTED_MARKER in cleaned or "{{" in cleaned or "}}" in cleaned:
        return None
    if cleaned.startswith("="):
        return None
    if _BASE64_HINT_RE.search(cleaned) or _UUID_OR_OPAQUE_RE.fullmatch(cleaned):
        return None
    if len(cleaned) > max_len:
        return None
    return cleaned


def _to_int(val: Any) -> int | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, float) and val.is_integer():
        return int(val)
    if isinstance(val, str):
        s = val.strip()
        if s.isdigit():
            return int(s)
    return None


def _parse_weekdays(raw: Any) -> tuple[int, ...]:
    """Parse scalar or list weekday values (ints or names) into canonical tuple."""
    if raw is None or raw == "":
        return ()
    items = raw if isinstance(raw, list) else [raw]
    days: set[int] = set()
    for item in items:
        iv = _to_int(item)
        if iv is not None and 0 <= iv <= 7:
            days.add(iv % 7)
        elif isinstance(item, str):
            key = item.strip().lower()
            if key in _DAY_NAME_TO_IDX:
                days.add(_DAY_NAME_TO_IDX[key])
    if not days:
        return ()
    return tuple(d for d in _DAY_ORDER_MON_FIRST if d in days)


def _format_weekdays(days: tuple[int, ...]) -> str:
    """Format canonical weekday tuple without truncating; collapse runs >= 3."""
    if not days:
        return ""
    if len(days) == 7:
        return "daily"
    pos_map = {d: i for i, d in enumerate(_DAY_ORDER_MON_FIRST)}
    ordered = sorted(set(days), key=lambda d: pos_map[d])
    runs: list[list[int]] = []
    for d in ordered:
        if runs and pos_map[d] == pos_map[runs[-1][-1]] + 1:
            runs[-1].append(d)
        else:
            runs.append([d])
    parts: list[str] = []
    for run in runs:
        if len(run) >= 3:
            parts.append(f"{_DAY_NAMES[run[0]]}-{_DAY_NAMES[run[-1]]}")
        else:
            parts.extend(_DAY_NAMES[d] for d in run)
    return ", ".join(parts)


def _format_clock_times(times: list[tuple[int, int]]) -> str:
    """Format sorted unique (hour, minute) tuples; compress >=4 exact hourly runs."""
    unique = sorted(set(times))
    if not unique:
        return ""
    # Detect consecutive exact-hour runs of length >= 4 (e.g., 13:00..23:00).
    if (
        len(unique) >= 4
        and all(m == 0 for _, m in unique)
        and all(
            unique[i][0] == unique[i - 1][0] + 1 for i in range(1, len(unique))
        )
    ):
        return f"hourly {unique[0][0]:02d}:00-{unique[-1][0]:02d}:00 (inclusive)"
    return "at " + ", ".join(f"{h:02d}:{m:02d}" for h, m in unique)


def _extract_schedule_entries_for_node(
    node: dict[str, Any],
) -> tuple[str | None, dict[str, Any]]:
    """Parse ALL intervals in scheduleTrigger or cron node into lossless text + meta.

    Preserves every interval, exact cron expressions verbatim, day-to-time bindings
    without cross-producting distinct day sets, and all weekdays without truncation.
    """
    short = _clean_node_type(node["type"])
    params = node.get("parameters") or {}
    if not isinstance(params, dict):
        return None, {}

    raw_items: list[dict[str, Any]] = []
    is_legacy_cron = short == "cron"
    if short == "scheduleTrigger":
        rule = params.get("rule")
        if isinstance(rule, dict) and isinstance(rule.get("interval"), list):
            raw_items = [x for x in rule["interval"] if isinstance(x, dict)]
    elif is_legacy_cron:
        tt = params.get("triggerTimes")
        if isinstance(tt, dict) and isinstance(tt.get("item"), list):
            raw_items = [x for x in tt["item"] if isinstance(x, dict)]
    else:
        poll = params.get("pollTimes")
        if isinstance(poll, dict) and isinstance(poll.get("item"), list):
            items = [x for x in poll["item"] if isinstance(x, dict)]
            if items:
                mode = _safe_scalar(items[0].get("mode"), max_len=24)
                return mode, {"poll_mode": mode} if mode else {}
        return None, {}

    if not raw_items:
        return None, {}

    # Filter out zero-value placeholder rows when non-zero intervals exist.
    non_zero = [
        iv
        for iv in raw_items
        if not (
            iv.get("type") == "number"
            and _to_int(iv.get("value")) == 0
            and "triggerAtHour" not in iv
            and "triggerAtMinute" not in iv
        )
    ]
    items = non_zero or raw_items

    # Group time-bound schedules by exact day/cadence key to avoid cross-products.
    grouped_times: dict[tuple[Any, ...], list[tuple[int, int]]] = defaultdict(list)
    grouped_order: list[tuple[Any, ...]] = []
    standalone_parts: list[str] = []
    cron_expressions: list[str] = []
    all_times: list[str] = []
    all_weekdays: set[int] = set()

    def _add_group_time(
        gkey: tuple[Any, ...],
        hour: int | None,
        minute: int | None,
    ) -> None:
        if gkey not in grouped_order:
            grouped_order.append(gkey)
        if hour is not None:
            m = minute if minute is not None else 0
            grouped_times[gkey].append((hour, m))
            all_times.append(f"{hour:02d}:{m:02d}")
        elif minute is not None:
            grouped_times[gkey].append((0, minute))
            all_times.append(f"00:{minute:02d}")

    def _add_standalone(text: str) -> None:
        if text and text not in standalone_parts:
            standalone_parts.append(text)

    for item in items:
        mode = str(item.get("mode") or "").strip()
        field = str(item.get("field") or "").strip()

        # 1. Exact cron expression (preserve verbatim).
        if (
            field == "cronExpression"
            or mode == "custom"
            or "cronExpression" in item
            or "expression" in item
        ):
            expr_raw = (
                item.get("expression")
                or item.get("cronExpression")
                or item.get("value")
            )
            if isinstance(expr_raw, str):
                expr = re.sub(r"\s+", " ", expr_raw).strip()
                if expr and REDACTED_MARKER not in expr:
                    cron_expressions.append(expr)
                    _add_standalone(f"cron '{expr}'")
                    continue

        # 2. Legacy cron modes (or scheduleTrigger using mode).
        if is_legacy_cron or (mode and not field):
            hour = _to_int(item.get("hour"))
            minute = _to_int(item.get("minute"))
            if mode == "everyMinute":
                val = _to_int(item.get("value"))
                _add_standalone(
                    f"every {val} minutes" if val and val > 1 else "every minute"
                )
            elif mode == "everyHour":
                _add_standalone(
                    f"hourly at :{minute:02d}" if minute is not None else "hourly"
                )
            elif mode == "everyX":
                val = _to_int(item.get("value")) or 1
                unit = _safe_scalar(item.get("unit"), max_len=16) or "minutes"
                _add_standalone(f"every {val} {unit}")
            elif mode == "everyWeek":
                days = _parse_weekdays(item.get("weekday"))
                all_weekdays.update(days)
                _add_group_time(("weekly", 1, days), hour, minute)
            elif mode == "everyMonth":
                dom = _to_int(item.get("dayOfMonth"))
                _add_group_time(("monthly", 1, dom), hour, minute)
            else:
                _add_group_time(("daily", 1), hour, minute)
            continue

        # 3. Standard scheduleTrigger interval fields.
        hour = _to_int(item.get("triggerAtHour"))
        minute = _to_int(item.get("triggerAtMinute"))
        days = _parse_weekdays(item.get("triggerAtDay"))
        all_weekdays.update(days)
        dom = _to_int(item.get("triggerAtDayOfMonth"))

        if field == "seconds":
            qty = _to_int(item.get("secondsInterval") or item.get("value")) or 1
            _add_standalone("every second" if qty == 1 else f"every {qty} seconds")
        elif field == "minutes":
            qty = _to_int(item.get("minutesInterval") or item.get("value")) or 1
            _add_standalone("every minute" if qty == 1 else f"every {qty} minutes")
        elif field == "hours":
            qty = _to_int(item.get("hoursInterval") or item.get("value")) or 1
            base = "hourly" if qty == 1 else f"every {qty} hours"
            if minute is not None:
                _add_standalone(f"{base} at :{minute:02d}")
            else:
                _add_standalone(base)
        elif field == "weeks":
            qty = _to_int(item.get("weeksInterval") or item.get("value")) or 1
            _add_group_time(("weekly", qty, days), hour, minute)
        elif field in {"months", "monthDays"}:
            qty = _to_int(item.get("monthsInterval") or item.get("value")) or 1
            _add_group_time(("monthly", qty, dom), hour, minute)
        elif field == "days" or field == "":
            qty = _to_int(item.get("daysInterval") or item.get("value")) or 1
            if days:
                _add_group_time(("weekly", 1, days), hour, minute)
            else:
                _add_group_time(("daily", qty), hour, minute)
        else:
            qty = _to_int(item.get(f"{field}Interval") or item.get("value"))
            _add_standalone(f"every {qty} {field}" if qty else f"every {field}")

    rendered_groups: list[str] = list(standalone_parts)
    for gkey in grouped_order:
        kind = gkey[0]
        qty = gkey[1]
        times = grouped_times.get(gkey, [])
        time_str = _format_clock_times(times)
        if kind == "daily":
            prefix = "daily" if qty == 1 else f"every {qty} days"
        elif kind == "weekly":
            days_tuple = gkey[2]
            day_str = _format_weekdays(days_tuple)
            if qty == 1:
                prefix = day_str or "weekly"
            else:
                prefix = (
                    f"every {qty} weeks on {day_str}"
                    if day_str
                    else f"every {qty} weeks"
                )
        elif kind == "monthly":
            dom_val = gkey[2]
            base = "monthly" if qty == 1 else f"every {qty} months"
            prefix = f"{base} day {dom_val}" if dom_val is not None else base
        else:
            prefix = str(kind)
        rendered_groups.append(f"{prefix} {time_str}".strip())

    schedule_text = "; ".join(rendered_groups) if rendered_groups else None
    meta = {
        "node": node["name"],
        "text": schedule_text,
        "times": sorted(set(all_times)),
        "weekdays": tuple(d for d in _DAY_ORDER_MON_FIRST if d in all_weekdays),
        "cron_expressions": cron_expressions,
        "interval_count": len(items),
    }
    return schedule_text, meta


def extract_workflow_timezone(workflow: dict[str, Any]) -> str | None:
    """Return workflow.settings.timezone when present and non-empty."""
    settings = workflow.get("settings")
    if not isinstance(settings, dict):
        return None
    tz = settings.get("timezone")
    if not isinstance(tz, str):
        return None
    cleaned = tz.strip()
    if not cleaned or REDACTED_MARKER in cleaned or len(cleaned) > 64:
        return None
    return cleaned


def extract_workflow_schedules(workflow: dict[str, Any]) -> list[dict[str, Any]]:
    """Return structured schedules for all active schedule/cron triggers."""
    g = _analyze_graph(workflow)
    schedules: list[dict[str, Any]] = []
    for name in g.primary_triggers + g.other_roots:
        node = g.nodes_by_name[name]
        short = _clean_node_type(node["type"])
        if short in {"scheduleTrigger", "cron"}:
            _, meta = _extract_schedule_entries_for_node(node)
            if meta:
                schedules.append(meta)
    return schedules


def _extract_model_name(params: dict[str, Any]) -> str | None:
    for key in ("model", "modelName", "modelId"):
        raw = params.get(key)
        if isinstance(raw, dict):
            raw = raw.get("value")
        if not isinstance(raw, str):
            continue
        text = raw.strip().lstrip("=").strip()
        if not text or "{{" in text or REDACTED_MARKER in text:
            continue
        if text.startswith("models/"):
            text = text[len("models/") :]
        if 1 <= len(text) <= 56 and "\n" not in text:
            return text
    return None


def _clean_expr_lhs(val: Any) -> str:
    if not isinstance(val, str):
        return str(val)[:20]
    text = re.sub(r"\s+", " ", val).strip()
    if REDACTED_MARKER in text:
        return "value"
    match = re.search(
        r"\$json(?:\[['\"]([^'\"]+)['\"]\]|\.([A-Za-z0-9_.-]+))",
        text,
    )
    if match:
        field = (match.group(1) or match.group(2) or "").strip()
        if "." in field:
            parts = field.split(".")
            return ".".join(parts[-2:])[:24]
        return field[:24]
    text = text.lstrip("=").strip()
    if text.startswith("{{") and text.endswith("}}"):
        text = text[2:-2].strip()
    return _truncate_text(text, 24)


def _format_single_condition(cond: dict[str, Any]) -> str | None:
    lhs = _clean_expr_lhs(cond.get("leftValue", cond.get("value1", "")))
    if not lhs:
        return None
    op_raw = cond.get("operator")
    if isinstance(op_raw, dict):
        op = str(op_raw.get("operation") or op_raw.get("type") or "").strip()
    else:
        op = str(cond.get("operation") or "").strip()
    rhs_raw = cond.get("rightValue", cond.get("value2"))
    op_symbol = {
        "equals": "==",
        "equal": "==",
        "notEquals": "!=",
        "notEqual": "!=",
        "gt": ">",
        "larger": ">",
        "gte": ">=",
        "lt": "<",
        "smaller": "<",
        "lte": "<=",
    }.get(op, op or "check")

    if op in {
        "empty",
        "notEmpty",
        "exists",
        "notExists",
        "true",
        "false",
        "isEmpty",
        "isNotEmpty",
    }:
        return f"{lhs} {op}"
    rhs = _safe_scalar(rhs_raw, max_len=20)
    if rhs is None:
        if isinstance(rhs_raw, bool):
            rhs = str(rhs_raw).lower()
        elif isinstance(rhs_raw, str) and "{{" in rhs_raw:
            rhs = _clean_expr_lhs(rhs_raw)
    if rhs:
        if op_symbol in {"==", "!="} and not rhs.replace(".", "", 1).isdigit():
            return f'{lhs}{op_symbol}"{rhs}"'
        return f"{lhs} {op_symbol} {rhs}"
    return f"{lhs} {op_symbol}"


def _extract_condition_summary(cond_obj: Any, max_len: int = 44) -> str | None:
    if not isinstance(cond_obj, dict):
        return None
    items: list[dict[str, Any]] = []
    if isinstance(cond_obj.get("conditions"), list):
        items = [c for c in cond_obj["conditions"] if isinstance(c, dict)]
    else:
        for group in ("string", "number", "boolean", "dateTime"):
            vals = cond_obj.get(group)
            if isinstance(vals, list):
                items.extend(c for c in vals if isinstance(c, dict))
    if not items:
        return None
    rendered = [c for c in (_format_single_condition(x) for x in items[:2]) if c]
    if not rendered:
        return None
    comb = str(cond_obj.get("combinator") or "and").lower()
    joined = f" {comb} ".join(rendered)
    if len(items) > 2:
        joined += f" (+{len(items) - 2})"
    return _truncate_text(joined, max_len)


def _extract_switch_rule_labels(params: dict[str, Any]) -> dict[int, str]:
    labels: dict[int, str] = {}
    rules = params.get("rules")
    if isinstance(rules, dict):
        values = rules.get("values") or rules.get("rules")
        if isinstance(values, list):
            for idx, rule in enumerate(values):
                if not isinstance(rule, dict):
                    continue
                output_key = _safe_scalar(rule.get("outputKey"), max_len=24)
                if output_key:
                    labels[idx] = output_key
                    continue
                cond = _extract_condition_summary(rule.get("conditions"), max_len=32)
                if cond:
                    labels[idx] = cond
                    continue
                val2 = _safe_scalar(rule.get("value2"), max_len=24)
                if val2:
                    labels[idx] = f'=="{val2}"'
            opts = params.get("options")
            if isinstance(opts, dict) and opts.get("fallbackOutput") == "extra":
                fb_name = _safe_scalar(opts.get("renameFallbackOutput"), max_len=20)
                labels[len(values)] = fb_name or "fallback"
    return labels


def _extract_http_host(url: Any) -> str | None:
    if not isinstance(url, str):
        return None
    cleaned = url.strip().lstrip("=").strip()
    if not cleaned.startswith(("http://", "https://")) or REDACTED_MARKER in cleaned:
        return None
    prefix = cleaned.split("{{", 1)[0]
    try:
        host = urlparse(prefix).hostname or ""
    except ValueError:
        return None
    if not host or "." not in host or len(host) > 36:
        return None
    return host


def _extract_node_op_and_hints(node: dict[str, Any]) -> tuple[str | None, list[str]]:
    """Extract concise [operation] and semantic parameter hints safely."""
    short = _clean_node_type(node["type"])
    params = node.get("parameters") or {}
    if not isinstance(params, dict):
        params = {}

    op: str | None = None
    hints: list[str] = []

    res = _safe_scalar(params.get("resource"), max_len=22)
    oper = _safe_scalar(params.get("operation"), max_len=24)
    if res and oper:
        op = f"{res}:{oper}"
    elif oper:
        op = oper
    elif res:
        op = res

    if short in {"httpRequest", "httpRequestTool"}:
        method = _safe_scalar(params.get("method"), max_len=10)
        op = method.upper() if method else ("GET" if params.get("url") else op)
        host = _extract_http_host(params.get("url"))
        if host:
            hints.append(host)
    elif short == "webhook":
        method = _safe_scalar(params.get("httpMethod"), max_len=10)
        if method:
            op = method.upper()
        if params.get("responseMode") == "responseNode":
            hints.append("responseNode")
    elif short == "gmail" and op is None:
        if any(k in params for k in ("sendTo", "subject", "message")):
            op = "send"
    elif short == "slack" and op is None:
        if any(k in params for k in ("text", "select", "channelId")):
            op = "post"
    elif short.lower().startswith("vectorstore") and op is None:
        mode = _safe_scalar(params.get("mode"), max_len=20)
        if mode:
            op = mode
    elif short.lower().endswith("trigger") and op is None:
        event = _safe_scalar(params.get("event"), max_len=24)
        if event:
            op = event
        elif isinstance(params.get("events"), list) and params["events"]:
            ev = _safe_scalar(params["events"][0], max_len=20)
            if ev:
                op = ev

    model = _extract_model_name(params)
    if model:
        hints.append(model)
    if params.get("jsonOutput") is True:
        hints.append("jsonOutput")

    if short == "if":
        cond = _extract_condition_summary(params.get("conditions"))
        if cond:
            hints.append(cond)
    elif short in {"scheduleTrigger", "cron"}:
        sched_text, _ = _extract_schedule_entries_for_node(node)
        if sched_text:
            hints.append(_truncate_text(sched_text, 140))
    elif short == SUBWORKFLOW_TRIGGER:
        hints.append("invoked by another workflow")
    elif short.lower().endswith("trigger"):
        if short == "gmailTrigger":
            filters = params.get("filters")
            if isinstance(filters, dict):
                rs = _safe_scalar(filters.get("readStatus"), max_len=16)
                if rs:
                    hints.append(rs)
        sched_text, _ = _extract_schedule_entries_for_node(node)
        if sched_text:
            hints.append(sched_text)
    elif short == "merge":
        mode = _safe_scalar(params.get("mode"), max_len=20)
        if mode:
            hints.append(mode)
    elif short == "wait":
        resume = _safe_scalar(params.get("resume"), max_len=20)
        if resume:
            hints.append(resume)
    elif short == "respondToWebhook":
        rw = _safe_scalar(params.get("respondWith"), max_len=20)
        if rw:
            hints.append(rw)
    elif short == "code":
        lang = _safe_scalar(params.get("language"), max_len=16)
        if lang and lang.lower() != "javascript":
            hints.append(lang)

    if short in {"supabase", "postgres", "mySql", "airtable", "dataTable", "nocodb"}:
        for tkey in ("tableId", "table"):
            raw_t = params.get(tkey)
            if isinstance(raw_t, dict):
                raw_t = raw_t.get("value")
            tval = _safe_scalar(raw_t, max_len=22)
            if tval:
                hints.append(f"table={tval}")
                break

    return op, hints[:2]


def _build_display_name_map(nodes: list[dict[str, Any]]) -> dict[str, str]:
    """Normalize raw manual-trigger UI labels to 'Manual trigger' cleanly."""
    display_map: dict[str, str] = {}
    manual_count = 0
    for node in nodes:
        raw_name = node["name"]
        short = _clean_node_type(node["type"])
        if short == "manualTrigger" and _MANUAL_UI_NAME_RE.search(raw_name):
            manual_count += 1
            display_map[raw_name] = (
                "Manual trigger"
                if manual_count == 1
                else f"Manual trigger {manual_count}"
            )
        else:
            display_map[raw_name] = _truncate_text(raw_name, 56)
    return display_map


def _format_node_spec(
    node: dict[str, Any],
    display_names: dict[str, str] | None = None,
    *,
    include_name: bool = True,
) -> str:
    short = _clean_node_type(node["type"])
    op, hints = _extract_node_op_and_hints(node)
    gateway = AI_GATEWAY_DISPLAY.get(short)
    if gateway:
        type_part = f"{gateway} [{op}]" if op else gateway
    else:
        type_part = f"{short} [{op}]" if op else short
    inner = ", ".join([type_part, *hints])
    if not include_name:
        return f"({inner})"
    name = (
        display_names[node["name"]]
        if display_names and node["name"] in display_names
        else _truncate_text(node["name"], 56)
    )
    return f"{name} ({inner})"


@dataclass
class _GraphStructure:
    nodes_by_name: dict[str, dict[str, Any]]
    display_names: dict[str, str]
    topo_order: list[str]
    exec_nodes: set[str]
    attached_ai_nodes: set[str]
    ai_only_nodes: set[str]
    main_out: dict[str, list[tuple[int, list[str]]]]
    main_in: dict[str, list[tuple[str, int]]]
    error_out: dict[str, list[str]]
    ai_attachments: dict[str, list[tuple[str, str]]]
    primary_triggers: list[str]
    error_triggers: list[str]
    other_roots: list[str]
    back_edges: set[tuple[str, str]]
    split_loop_slots: dict[str, int]
    merge_nodes: set[str]
    branch_nodes: set[str]
    timezone: str | None
    had_pruned_noop: bool
    had_pruned_dead_error: bool


def _resolve_non_noop_targets(
    initial_targets: list[str],
    raw_main_out: dict[str, list[tuple[int, list[str]]]],
    raw_error_out: dict[str, list[str]],
    noop_names: set[str],
) -> list[str]:
    """Bypass pure noOp stubs (`A -> noOp -> B` => `A -> B`; drop terminal noOps)."""
    resolved: list[str] = []
    seen_real: set[str] = set()
    visited_noops: set[str] = set()
    queue: deque[str] = deque(initial_targets)

    while queue:
        cur = queue.popleft()
        if cur in noop_names:
            if cur in visited_noops:
                continue
            visited_noops.add(cur)
            for _, nxt_list in raw_main_out.get(cur, []):
                queue.extend(nxt_list)
            queue.extend(raw_error_out.get(cur, []))
        elif cur not in seen_real:
            seen_real.add(cur)
            resolved.append(cur)
    return resolved


def _resolve_enabled_main_targets(
    edge: dict[str, Any],
    nodes_by_name: dict[str, dict[str, Any]],
    connections: dict[str, Any],
) -> list[str]:
    """Follow ordinary disabled-node pass-throughs: main input 0 to output 0.

    Disabled nodes contribute no service, error output, or AI attachments. This
    describes saved workflows, not n8n's runtime-only resumed-webhook state.
    """
    targets: list[str] = []
    visited_disabled: set[str] = set()
    queue = deque([edge])
    while queue:
        current = queue.popleft()
        name = current.get("node")
        node = nodes_by_name.get(name)
        if node is None:
            continue
        if node.get("disabled") is not True:
            if name not in targets:
                targets.append(name)
            continue
        if current.get("type", "main") != "main" or current.get("index", 0) != 0:
            continue
        if name in visited_disabled:
            continue
        visited_disabled.add(name)
        ports = connections.get(name) or {}
        outputs = ports.get("main") or []
        if outputs and isinstance(outputs[0], list):
            queue.extend(outputs[0])
    return targets


def _analyze_graph(workflow: dict[str, Any]) -> _GraphStructure:
    """Build the unified filtered executable graph (ignoring workflow.active).

    - Bypasses disabled nodes through main input/output 0; omits their actions.
    - Prunes pure `n8n-nodes-base.noOp` stubs (bypassing bridges, dropping leaves).
    - Keeps only nodes reachable from active triggers + attached AI sub-nodes.
    - Prunes dead `errorTrigger -> noOp` flows with zero functional actions.
    - Falls back cleanly for zero-trigger workflows so the digest is never empty.
    """
    all_raw_nodes = workflow.get("nodes") or []
    all_by_name = {n["name"]: n for n in all_raw_nodes}
    enabled_nodes = [n for n in all_raw_nodes if n.get("disabled") is not True]
    enabled_by_name = {n["name"]: n for n in enabled_nodes}
    enabled_order = [n["name"] for n in enabled_nodes]
    conns = workflow.get("connections") or {}

    noop_names = {
        n["name"] for n in enabled_nodes if _clean_node_type(n["type"]) == "noOp"
    }
    had_pruned_noop = bool(noop_names)

    # 1. Parse enabled edges, bypassing disabled nodes only along main paths.
    raw_main_out: dict[str, list[tuple[int, list[str]]]] = defaultdict(list)
    raw_error_out: dict[str, list[str]] = defaultdict(list)
    raw_ai_attachments: dict[str, list[tuple[str, str]]] = defaultdict(list)
    raw_ai_doc_fwd: dict[str, list[str]] = defaultdict(list)
    ai_outgoing: set[str] = set()
    main_or_error_touch: set[str] = set()

    for src, ports in conns.items():
        if src not in enabled_by_name or not isinstance(ports, dict):
            continue
        for port, outputs in ports.items():
            if not isinstance(outputs, list):
                continue
            if port == "main":
                slot_list: list[tuple[int, list[str]]] = []
                for slot_idx, bucket in enumerate(outputs):
                    targets: list[str] = []
                    if isinstance(bucket, list):
                        for edge in bucket:
                            for dst in _resolve_enabled_main_targets(
                                edge, all_by_name, conns
                            ):
                                if dst not in targets:
                                    targets.append(dst)
                                    main_or_error_touch.add(src)
                                    main_or_error_touch.add(dst)
                    slot_list.append((slot_idx, targets))
                if any(t for _, t in slot_list):
                    raw_main_out[src] = slot_list
            elif port == "error":
                targets = []
                for bucket in outputs:
                    if isinstance(bucket, list):
                        for edge in bucket:
                            dst = edge.get("node")
                            if dst in enabled_by_name and dst not in targets:
                                targets.append(dst)
                                main_or_error_touch.add(src)
                                main_or_error_touch.add(dst)
                if targets:
                    raw_error_out[src] = targets
            elif port.startswith("ai_"):
                role = AI_PORT_LABELS.get(port, port[3:])
                for bucket in outputs:
                    if isinstance(bucket, list):
                        for edge in bucket:
                            dst = edge.get("node")
                            if dst in enabled_by_name:
                                pair = (role, src)
                                if pair not in raw_ai_attachments[dst]:
                                    raw_ai_attachments[dst].append(pair)
                                ai_outgoing.add(src)
                                if (
                                    port == "ai_document"
                                    and dst not in raw_ai_doc_fwd[src]
                                ):
                                    raw_ai_doc_fwd[src].append(dst)

    raw_ai_only = {n for n in ai_outgoing if n not in main_or_error_touch}

    # 2. Prune noOp stubs from execution edges (preserving branch slot indices).
    pruned_main_out: dict[str, list[tuple[int, list[str]]]] = {}
    pruned_error_out: dict[str, list[str]] = {}
    for src in enabled_order:
        if src in noop_names:
            continue
        if src in raw_main_out:
            new_slots: list[tuple[int, list[str]]] = []
            for slot_idx, raw_tgts in raw_main_out[src]:
                clean_tgts = _resolve_non_noop_targets(
                    raw_tgts, raw_main_out, raw_error_out, noop_names
                )
                # Drop accidental self-loop created solely via noOp cycle.
                clean_tgts = [t for t in clean_tgts if t != src or t in raw_tgts]
                new_slots.append((slot_idx, clean_tgts))
            while new_slots and not new_slots[-1][1]:
                new_slots.pop()
            if new_slots:
                pruned_main_out[src] = new_slots
        if src in raw_error_out:
            clean_err = _resolve_non_noop_targets(
                raw_error_out[src], raw_main_out, raw_error_out, noop_names
            )
            if clean_err:
                pruned_error_out[src] = clean_err

    # 3. Identify active primary triggers & functional error triggers.
    primary_candidates: list[str] = []
    error_candidates: list[str] = []
    for name in enabled_order:
        if name in noop_names or name in raw_ai_only:
            continue
        role = _trigger_role(enabled_by_name[name]["type"])
        if role == "error":
            error_candidates.append(name)
        elif role is not None:
            primary_candidates.append(name)

    def _is_connected_trigger(name: str) -> bool:
        return (
            name in pruned_main_out
            or name in pruned_error_out
            or name in raw_ai_attachments
        )

    connected_primary = [n for n in primary_candidates if _is_connected_trigger(n)]
    # Functional error triggers must reach at least 1 non-noOp downstream node.
    functional_error = [
        n
        for n in error_candidates
        if n in pruned_main_out or n in pruned_error_out
    ]
    had_pruned_dead_error = len(error_candidates) > len(functional_error)

    if connected_primary:
        primary_triggers = connected_primary
    elif primary_candidates and not functional_error:
        # Preserve trigger if a workflow has only trigger(s) + noOp / no edges.
        primary_triggers = [primary_candidates[0]]
    else:
        primary_triggers = []

    error_triggers = functional_error

    # 4. Compute reachable executable nodes from active triggers (or fallback).
    def _exec_reachable(starts: list[str]) -> set[str]:
        seen: set[str] = set()
        queue = deque(starts)
        while queue:
            cur = queue.popleft()
            if cur in seen or cur in noop_names:
                continue
            seen.add(cur)
            for _, tgts in pruned_main_out.get(cur, []):
                for dst in tgts:
                    if dst not in seen:
                        queue.append(dst)
            for dst in pruned_error_out.get(cur, []):
                if dst not in seen:
                    queue.append(dst)
            for dst in raw_ai_doc_fwd.get(cur, []):
                if dst in main_or_error_touch and dst not in seen:
                    queue.append(dst)
        return seen

    other_roots: list[str] = []
    if primary_triggers or error_triggers:
        exec_nodes = _exec_reachable(primary_triggers + error_triggers)
    else:
        # Zero-trigger fallback (44 corpus workflows with no recognized trigger).
        connected_non_noop = [
            n
            for n in enabled_order
            if n not in noop_names
            and n not in raw_ai_only
            and (
                n in main_or_error_touch
                or n in raw_ai_attachments
            )
        ]
        if connected_non_noop:
            exec_nodes = set(connected_non_noop)
        else:
            non_noop = [n for n in enabled_order if n not in noop_names]
            exec_nodes = set(non_noop or enabled_order)

        # Compute in-degree within fallback exec_nodes to pick clean roots.
        fb_in: Counter[str] = Counter()
        for src in exec_nodes:
            for _, tgts in pruned_main_out.get(src, []):
                for dst in tgts:
                    if dst in exec_nodes:
                        fb_in[dst] += 1
            for dst in pruned_error_out.get(src, []):
                if dst in exec_nodes:
                    fb_in[dst] += 1
        covered: set[str] = set()
        for name in enabled_order:
            if name in exec_nodes and fb_in[name] == 0 and name not in covered:
                other_roots.append(name)
                covered |= _exec_reachable([name])
        for name in enabled_order:
            if name in exec_nodes and name not in covered:
                other_roots.append(name)
                covered |= _exec_reachable([name])

    # 5. Collect enabled AI sub-nodes attached recursively to reachable hosts only.
    attached_ai_nodes: set[str] = set()
    ai_q: deque[str] = deque(exec_nodes)
    visited_hosts: set[str] = set(exec_nodes)
    while ai_q:
        host = ai_q.popleft()
        for _, sub in raw_ai_attachments.get(host, []):
            if sub in noop_names:
                continue
            if sub not in exec_nodes:
                attached_ai_nodes.add(sub)
            if sub not in visited_hosts:
                visited_hosts.add(sub)
                ai_q.append(sub)

    kept_nodes = exec_nodes | attached_ai_nodes
    topo_order = [n for n in enabled_order if n in kept_nodes]
    nodes_by_name = {n: enabled_by_name[n] for n in topo_order}
    display_names = _build_display_name_map([nodes_by_name[n] for n in topo_order])
    ai_only_nodes = attached_ai_nodes - exec_nodes

    # 6. Restrict edges strictly to kept executable / AI nodes.
    main_out: dict[str, list[tuple[int, list[str]]]] = {}
    main_in: dict[str, list[tuple[str, int]]] = defaultdict(list)
    error_out: dict[str, list[str]] = {}
    ai_attachments: dict[str, list[tuple[str, str]]] = {}

    for src in topo_order:
        if src in exec_nodes and src in pruned_main_out:
            filtered_slots: list[tuple[int, list[str]]] = []
            for slot_idx, tgts in pruned_main_out[src]:
                ft = [d for d in tgts if d in exec_nodes]
                filtered_slots.append((slot_idx, ft))
                for dst in ft:
                    main_in[dst].append((src, slot_idx))
            while filtered_slots and not filtered_slots[-1][1]:
                filtered_slots.pop()
            if filtered_slots:
                main_out[src] = filtered_slots
        if src in exec_nodes and src in pruned_error_out:
            fe = [d for d in pruned_error_out[src] if d in exec_nodes]
            if fe:
                error_out[src] = fe
        if src in raw_ai_attachments:
            fa = [
                (role, sub)
                for role, sub in raw_ai_attachments[src]
                if sub in kept_nodes
            ]
            if fa:
                ai_attachments[src] = fa

    # 7. Cycle back-edge & splitInBatches loop detection on filtered exec graph.
    back_edges: set[tuple[str, str]] = set()
    state: dict[str, int] = {}

    def _dfs(u: str) -> None:
        state[u] = 1
        for _, tgts in main_out.get(u, []):
            for v in tgts:
                if state.get(v) == 1:
                    back_edges.add((u, v))
                elif v not in state:
                    _dfs(v)
        state[u] = 2

    for root in primary_triggers + other_roots + error_triggers:
        if root not in state:
            _dfs(root)

    split_loop_slots: dict[str, int] = {}
    for name in topo_order:
        if name not in exec_nodes:
            continue
        if _clean_node_type(nodes_by_name[name]["type"]) != "splitInBatches":
            continue
        for slot_idx, tgts in main_out.get(name, []):
            if not tgts:
                continue
            seen: set[str] = set()
            q = deque(tgts)
            loops = False
            while q:
                cur = q.popleft()
                if cur == name:
                    loops = True
                    break
                if cur in seen:
                    continue
                seen.add(cur)
                for _, nxts in main_out.get(cur, []):
                    for nxt in nxts:
                        if nxt not in seen:
                            q.append(nxt)
            if loops:
                split_loop_slots[name] = slot_idx
                break

    merge_nodes = {
        name
        for name in topo_order
        if name in exec_nodes
        and (
            len({src for src, _ in main_in.get(name, [])}) > 1
            or _clean_node_type(nodes_by_name[name]["type"]) == "merge"
        )
    }
    branch_nodes: set[str] = set()
    for name in topo_order:
        if name not in exec_nodes:
            continue
        short = _clean_node_type(nodes_by_name[name]["type"])
        slots = main_out.get(name, [])
        non_empty = [t for _, t in slots if t]
        if (
            short in {"if", "switch"}
            or len(slots) > 1
            or len(non_empty) > 1
            or any(len(t) > 1 for t in non_empty)
        ):
            branch_nodes.add(name)

    return _GraphStructure(
        nodes_by_name=nodes_by_name,
        display_names=display_names,
        topo_order=topo_order,
        exec_nodes=exec_nodes,
        attached_ai_nodes=attached_ai_nodes,
        ai_only_nodes=ai_only_nodes,
        main_out=main_out,
        main_in=dict(main_in),
        error_out=error_out,
        ai_attachments=ai_attachments,
        primary_triggers=primary_triggers,
        error_triggers=error_triggers,
        other_roots=other_roots,
        back_edges=back_edges,
        split_loop_slots=split_loop_slots,
        merge_nodes=merge_nodes,
        branch_nodes=branch_nodes,
        timezone=extract_workflow_timezone(workflow),
        had_pruned_noop=had_pruned_noop,
        had_pruned_dead_error=had_pruned_dead_error,
    )


def get_filtered_workflow_nodes(workflow: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the unified filtered executable + attached AI nodes in topo order."""
    g = _analyze_graph(workflow)
    return [g.nodes_by_name[n] for n in g.topo_order]


def _format_ai_tree(
    host: str,
    g: _GraphStructure,
    visited: set[str] | None = None,
) -> str:
    seen = set(visited or ()) | {host}
    items: list[str] = []
    for role, sub in g.ai_attachments.get(host, []):
        spec = _format_node_spec(g.nodes_by_name[sub], g.display_names)
        if sub in g.ai_attachments and sub not in seen:
            nested = _format_ai_tree(sub, g, seen)
            items.append(f"{role}: {spec} <- [{nested}]")
        else:
            items.append(f"{role}: {spec}")
    return ", ".join(items)


def _format_ai_models_summary(g: _GraphStructure) -> list[str]:
    """Summarize unique AI gateway/provider + model bindings compactly."""
    by_gateway: dict[str, list[str]] = defaultdict(list)
    for name in g.topo_order:
        node = g.nodes_by_name[name]
        short = _clean_node_type(node["type"])
        gateway = AI_GATEWAY_DISPLAY.get(short)
        if not gateway:
            continue
        model = _extract_model_name(node.get("parameters") or {})
        label = model or g.display_names.get(name, name)
        if label not in by_gateway[gateway]:
            by_gateway[gateway].append(label)
    lines: list[str] = []
    for gateway, models in by_gateway.items():
        m_txt = ", ".join(models[:8])
        if len(models) > 8:
            m_txt += f", +{len(models) - 8} more"
        lines.append(f"- {gateway}: {m_txt}")
    return lines


def _slot_label(node_name: str, slot_idx: int, g: _GraphStructure) -> str:
    node = g.nodes_by_name[node_name]
    short = _clean_node_type(node["type"])
    if short == "if":
        if slot_idx == 0:
            return "true"
        return "false" if slot_idx == 1 else f"out{slot_idx}"
    if short == "switch":
        labels = _extract_switch_rule_labels(node.get("parameters") or {})
        lbl = labels.get(slot_idx)
        return f"{slot_idx}: {lbl}" if lbl else str(slot_idx)
    if short == "splitInBatches" and node_name in g.split_loop_slots:
        return "loop" if slot_idx == g.split_loop_slots[node_name] else "done"
    return f"out{slot_idx}"


def _build_flow_lines(
    roots: list[str],
    g: _GraphStructure,
    *,
    inline_specs: bool = False,
    collapse_middle: bool = False,
    keep_first_services: set[str] | None = None,
) -> list[str]:
    """Trace graph edges from `roots` into compact, explicit branch/merge/loop lines."""
    lines: list[str] = []
    expanded: set[str] = set()
    queue: deque[str] = deque(roots)
    queued: set[str] = set(roots)

    def _dname(name: str, max_len: int = 56) -> str:
        return _truncate_text(g.display_names.get(name, name), max_len)

    def _lbl(name: str) -> str:
        return (
            _format_node_spec(g.nodes_by_name[name], g.display_names)
            if inline_specs
            else _dname(name)
        )

    def _is_collapsible(name: str) -> bool:
        if not collapse_middle:
            return False
        if (
            name in g.branch_nodes
            or name in g.merge_nodes
            or name in g.ai_attachments
            or name in g.error_out
            or _trigger_role(g.nodes_by_name[name]["type"]) is not None
        ):
            return False
        slots = g.main_out.get(name, [])
        if len(slots) != 1 or len(slots[0][1]) != 1:
            return False
        if keep_first_services and name in keep_first_services:
            return False
        short = _clean_node_type(g.nodes_by_name[name]["type"])
        return short in COLLAPSIBLE_MIDDLE_TYPES

    def _format_chain(chain: list[str]) -> str:
        if not collapse_middle or len(chain) <= 3:
            return " -> ".join(_lbl(n) for n in chain)
        out: list[str] = []
        i = 0
        while i < len(chain):
            if 0 < i < len(chain) - 1 and _is_collapsible(chain[i]):
                run: list[str] = []
                while i < len(chain) - 1 and _is_collapsible(chain[i]):
                    run.append(_clean_node_type(g.nodes_by_name[chain[i]]["type"]))
                    i += 1
                if len(run) >= 2:
                    counts = Counter(run)
                    summary = ", ".join(
                        f"{t} x{c}" if c > 1 else t for t, c in counts.most_common(3)
                    )
                    out.append(f"[... {len(run)} steps ({summary}) ...]")
                else:
                    out.append(_lbl(chain[i - 1]))
            else:
                out.append(_lbl(chain[i]))
                i += 1
        return " -> ".join(out)

    def _follow_linear(start: str) -> tuple[str, str]:
        chain: list[str] = [start]
        cur = start
        while True:
            slots = g.main_out.get(cur, [])
            if (
                cur in g.branch_nodes
                or (cur != start and cur in g.error_out)
                or len(slots) != 1
                or len(slots[0][1]) != 1
            ):
                break
            nxt = slots[0][1][0]
            if (cur, nxt) in g.back_edges:
                return (
                    _format_chain(chain) + f" -> {_dname(nxt, 48)} (loop back)",
                    "",
                )
            if nxt in g.merge_nodes or nxt in expanded:
                if nxt not in expanded and nxt not in queued:
                    queue.append(nxt)
                    queued.add(nxt)
                return _format_chain(chain) + f" -> {_dname(nxt, 48)}", ""
            expanded.add(cur)
            chain.append(nxt)
            cur = nxt
            if cur in expanded:
                break
        return _format_chain(chain), cur

    while queue:
        node = queue.popleft()
        if node in expanded:
            continue
        expanded.add(node)

        in_sources = list(dict.fromkeys(src for src, _ in g.main_in.get(node, [])))
        merge_prefix = ""
        if node in g.merge_nodes and len(in_sources) > 1:
            srcs_txt = ", ".join(_dname(s, 30) for s in in_sources[:4])
            if len(in_sources) > 4:
                srcs_txt += f", +{len(in_sources) - 4}"
            merge_prefix = f" (merge <- {srcs_txt})"

        slots = g.main_out.get(node, [])
        err_targets = g.error_out.get(node, [])

        if node not in g.branch_nodes and len(slots) == 1 and len(slots[0][1]) == 1:
            text, stop = _follow_linear(node)
            if merge_prefix:
                first_lbl = _lbl(node)
                text = first_lbl + merge_prefix + text[len(first_lbl) :]
            lines.append(f"- {text}")
            if (
                stop
                and stop != node
                and (stop in g.branch_nodes or stop in g.error_out)
            ):
                if stop not in expanded and stop not in queued:
                    queue.append(stop)
                    queued.add(stop)
            if err_targets:
                err_txt = ", ".join(_dname(t, 44) for t in err_targets)
                lines.append(f"- {_dname(node, 48)} [on error] -> {err_txt}")
                for t in err_targets:
                    if t not in expanded and t not in queued:
                        queue.append(t)
                        queued.add(t)
            continue

        short = _clean_node_type(g.nodes_by_name[node]["type"])
        if len(slots) > 1 or short in {"if", "switch"}:
            slot_map = {idx: tgts for idx, tgts in slots}
            max_slot = max(slot_map, default=-1)
            if short == "if":
                max_slot = max(max_slot, 1)
            elif short == "switch":
                rule_labels = _extract_switch_rule_labels(
                    g.nodes_by_name[node].get("parameters") or {}
                )
                if rule_labels:
                    max_slot = max(max_slot, max(rule_labels))
            branch_parts: list[str] = []
            for slot_idx in range(max_slot + 1):
                targets = slot_map.get(slot_idx, [])
                slbl = _slot_label(node, slot_idx, g)
                if not targets:
                    if short in {"if", "switch"}:
                        branch_parts.append(f"[{slbl}]: (none)")
                    continue
                if len(targets) == 1:
                    dst = targets[0]
                    if (node, dst) in g.back_edges:
                        branch_parts.append(
                            f"[{slbl}] -> {_dname(dst, 48)} (loop back)"
                        )
                    elif dst in g.merge_nodes or dst in expanded:
                        branch_parts.append(f"[{slbl}] -> {_dname(dst, 48)}")
                        if dst not in expanded and dst not in queued:
                            queue.append(dst)
                            queued.add(dst)
                    else:
                        sub_txt, stop = _follow_linear(dst)
                        branch_parts.append(f"[{slbl}] -> {sub_txt}")
                        if stop and (stop in g.branch_nodes or stop in g.error_out):
                            if stop not in expanded and stop not in queued:
                                queue.append(stop)
                                queued.add(stop)
                else:
                    t_list = ", ".join(
                        (
                            f"{_dname(d, 40)} (loop back)"
                            if (node, d) in g.back_edges
                            else _dname(d, 40)
                        )
                        for d in targets
                    )
                    branch_parts.append(f"[{slbl}] -> [{t_list}]")
                    for d in targets:
                        if (
                            (node, d) not in g.back_edges
                            and d not in expanded
                            and d not in queued
                        ):
                            queue.append(d)
                            queued.add(d)

            if short == "if" and len(branch_parts) <= 2:
                joined_parts = " | ".join(branch_parts)
                lines.append(f"- {_lbl(node)}{merge_prefix}: {joined_parts}")
            else:
                for b_idx, bp in enumerate(branch_parts):
                    pfx = merge_prefix if b_idx == 0 else ""
                    lines.append(f"- {_lbl(node)}{pfx} {bp}")
        elif len(slots) == 1 and len(slots[0][1]) > 1:
            targets = slots[0][1]
            t_list = ", ".join(
                (
                    f"{_dname(d, 40)} (loop back)"
                    if (node, d) in g.back_edges
                    else _dname(d, 40)
                )
                for d in targets
            )
            lines.append(f"- {_lbl(node)}{merge_prefix} -> [{t_list}]")
            for d in targets:
                if (
                    (node, d) not in g.back_edges
                    and d not in expanded
                    and d not in queued
                ):
                    queue.append(d)
                    queued.add(d)
        elif not slots and not err_targets:
            if node in roots or merge_prefix:
                lines.append(f"- {_lbl(node)}{merge_prefix}")

        if err_targets:
            err_txt = ", ".join(_dname(t, 44) for t in err_targets)
            lines.append(f"- {_dname(node, 48)} [on error] -> {err_txt}")
            for t in err_targets:
                if t not in expanded and t not in queued:
                    queue.append(t)
                    queued.add(t)

    return lines


def _format_role_tag(role: str) -> str:
    if role == "mcp":
        return "[mcp-server]"
    if role == "subworkflow":
        return "[subworkflow]"
    return role


def _summary_header(g: _GraphStructure) -> str:
    parts = [f"{len(g.topo_order)} nodes"]
    trig_counts: Counter[str] = Counter()
    for name in g.primary_triggers + g.error_triggers:
        role = _trigger_role(g.nodes_by_name[name]["type"])
        if role:
            trig_counts[role] += 1
    if trig_counts:
        t_txt = ", ".join(
            f"{trig_counts[r]} {_format_role_tag(r)}"
            for r in ("event", "mcp", "interactive", "subworkflow", "manual", "error")
            if trig_counts[r]
        )
        parts.append(f"triggers: {t_txt}")
    if g.timezone:
        parts.append(f"timezone: {g.timezone}")
    if g.branch_nodes:
        parts.append(f"branches: {len(g.branch_nodes)}")
    if g.merge_nodes:
        parts.append(f"merges: {len(g.merge_nodes)}")
    if g.back_edges or g.split_loop_slots:
        loops = max(len(g.back_edges), len(g.split_loop_slots))
        parts.append(f"loops: {loops}")
    if g.ai_only_nodes:
        parts.append(f"ai-subnodes: {len(g.ai_only_nodes)}")
    return "Summary: " + " | ".join(parts)


def _render_full_digest(g: _GraphStructure) -> str:
    sections: list[str] = [_summary_header(g)]

    # Exclude error-only nodes from main Nodes section.
    error_only: set[str] = set()
    if g.error_triggers:
        seen_err: set[str] = set()
        q = deque(g.error_triggers)
        while q:
            cur = q.popleft()
            if cur in seen_err:
                continue
            seen_err.add(cur)
            for _, targets in g.main_out.get(cur, []):
                q.extend(targets)
        seen_main: set[str] = set()
        q2 = deque(g.primary_triggers + g.other_roots)
        while q2:
            cur = q2.popleft()
            if cur in seen_main:
                continue
            seen_main.add(cur)
            for _, targets in g.main_out.get(cur, []):
                q2.extend(targets)
            q2.extend(g.error_out.get(cur, []))
        error_only = seen_err - seen_main

    main_nodes = [
        n for n in g.topo_order if n in g.exec_nodes and n not in error_only
    ]
    if main_nodes:
        sections.append("Nodes:")
        sections.extend(
            f"- {_format_node_spec(g.nodes_by_name[n], g.display_names)}"
            for n in main_nodes
        )

    main_roots = g.primary_triggers + g.other_roots
    if main_roots:
        role_tags = list(
            dict.fromkeys(
                _format_role_tag(r)
                for n in g.primary_triggers
                if (r := _trigger_role(g.nodes_by_name[n]["type"]))
            )
        )
        hdr = (
            f"Flow ({', '.join(role_tags)} trigger):"
            if role_tags
            else "Flow (no trigger):"
        )
        flow_lines = _build_flow_lines(main_roots, g, inline_specs=False)
        if flow_lines:
            sections.append(hdr)
            sections.extend(flow_lines)

    nested_ai_subs = {
        sub for subs in g.ai_attachments.values() for _, sub in subs
    }
    ai_hosts = [
        n
        for n in g.topo_order
        if n in g.ai_attachments
        and n not in g.ai_only_nodes
        and n not in nested_ai_subs
    ]
    if ai_hosts:
        sections.append("AI Attachments:")
        for host in ai_hosts:
            hname = _truncate_text(g.display_names.get(host, host), 48)
            sections.append(f"- {hname} <- {_format_ai_tree(host, g)}")

    if g.error_triggers:
        sections.append("Error Flow (error trigger):")
        sections.extend(_build_flow_lines(g.error_triggers, g, inline_specs=True))

    return "\n".join(sections)


def _render_compressed_digest(g: _GraphStructure) -> str:
    """Tier 1: inline specs in Flow, collapse repetitive generic middle chains."""
    sections: list[str] = [_summary_header(g)]

    seen_types: set[str] = set()
    keep_first: set[str] = set()
    for name in g.topo_order:
        short = _clean_node_type(g.nodes_by_name[name]["type"])
        if short not in COLLAPSIBLE_MIDDLE_TYPES and short not in seen_types:
            seen_types.add(short)
            keep_first.add(name)

    main_roots = g.primary_triggers + g.other_roots
    if main_roots:
        role_tags = list(
            dict.fromkeys(
                _format_role_tag(r)
                for n in g.primary_triggers
                if (r := _trigger_role(g.nodes_by_name[n]["type"]))
            )
        )
        hdr = (
            f"Flow ({', '.join(role_tags)} trigger, compressed):"
            if role_tags
            else "Flow (compressed):"
        )
        sections.append(hdr)
        sections.extend(
            _build_flow_lines(
                main_roots,
                g,
                inline_specs=True,
                collapse_middle=True,
                keep_first_services=keep_first,
            )
        )

    ai_models = _format_ai_models_summary(g)
    if ai_models:
        sections.append("AI Providers & Models:")
        sections.extend(ai_models)

    nested_ai_subs = {
        sub for subs in g.ai_attachments.values() for _, sub in subs
    }
    ai_hosts = [
        n
        for n in g.topo_order
        if n in g.ai_attachments
        and n not in g.ai_only_nodes
        and n not in nested_ai_subs
    ]
    if ai_hosts:
        sections.append("AI Attachments:")
        for host in ai_hosts:
            hname = _truncate_text(g.display_names.get(host, host), 44)
            sections.append(f"- {hname} <- {_format_ai_tree(host, g)}")

    if g.error_triggers:
        sections.append("Error Flow (error trigger):")
        sections.extend(_build_flow_lines(g.error_triggers, g, inline_specs=True))

    return "\n".join(sections)


def _render_skeleton_digest(g: _GraphStructure) -> str:
    """Tier 2: high-signal structural skeleton for giant workflows (<= 1,800 chars)."""
    lines: list[str] = [_summary_header(g)]

    # 1. Active triggers (preserving every schedule & MCP tag).
    trig_lines: list[str] = []
    for name in g.primary_triggers + g.error_triggers:
        role = _trigger_role(g.nodes_by_name[name]["type"]) or "event"
        rtag = "mcp-server" if role == "mcp" else role
        spec = _format_node_spec(g.nodes_by_name[name], g.display_names)
        trig_lines.append(f"- [{rtag}] {spec}")
    if trig_lines:
        lines.append("Triggers:")
        lines.extend(trig_lines[:8])
        if len(trig_lines) > 8:
            lines.append(f"- (+{len(trig_lines) - 8} more triggers)")

    # 2. Deduplicated Services & Operations (surfacing AI gateways + models).
    type_counts: Counter[str] = Counter()
    type_ops: dict[str, list[str]] = defaultdict(list)
    type_hosts: dict[str, list[str]] = defaultdict(list)
    type_models: dict[str, list[str]] = defaultdict(list)
    for name in g.topo_order:
        node = g.nodes_by_name[name]
        short = _clean_node_type(node["type"])
        key_label = AI_GATEWAY_DISPLAY.get(short, short)
        type_counts[key_label] += 1
        op, hints = _extract_node_op_and_hints(node)
        if op and op not in type_ops[key_label] and len(type_ops[key_label]) < 4:
            type_ops[key_label].append(op)
        if short in {"httpRequest", "httpRequestTool"}:
            for h in hints:
                if (
                    "." in h
                    and h not in type_hosts[key_label]
                    and len(type_hosts[key_label]) < 4
                ):
                    type_hosts[key_label].append(h)
        if short in AI_GATEWAY_DISPLAY:
            model = _extract_model_name(node.get("parameters") or {})
            if model and model not in type_models[key_label]:
                type_models[key_label].append(model)

    generic_labels = {
        AI_GATEWAY_DISPLAY.get(t, t) for t in GENERIC_STRUCTURAL_TYPES
    }
    service_types = [t for t in type_counts if t not in generic_labels]
    service_types.sort(key=lambda t: (-type_counts[t], t))
    plumbing_types = [
        t
        for t in type_counts
        if t in generic_labels
        and _trigger_role(f"n8n-nodes-base.{t}") is None
    ]
    plumbing_types.sort(key=lambda t: (-type_counts[t], t))

    def _fmt_type(t: str) -> str:
        ops = type_ops.get(t)
        hosts = type_hosts.get(t)
        models = type_models.get(t)
        detail_parts: list[str] = []
        if ops:
            detail_parts.append("/".join(ops[:3]))
        if models:
            detail_parts.append(",".join(models[:6]))
        if hosts:
            detail_parts.append(",".join(hosts[:3]))
        detail = f" [{'; '.join(detail_parts)}]" if detail_parts else ""
        cnt = f" x{type_counts[t]}" if type_counts[t] > 1 else ""
        return f"{t}{detail}{cnt}"

    if service_types:
        svc_txt = "; ".join(_fmt_type(t) for t in service_types[:16])
        if len(service_types) > 16:
            svc_txt += f"; (+{len(service_types) - 16} more services)"
        lines.append(f"Services: {svc_txt}")
    if plumbing_types:
        plumb_txt = "; ".join(_fmt_type(t) for t in plumbing_types[:10])
        if len(plumbing_types) > 10:
            plumb_txt += f"; (+{len(plumbing_types) - 10} more)"
        lines.append(f"Core Steps: {plumb_txt}")

    # 3. AI Gateways / Models & Host Attachments.
    ai_models = _format_ai_models_summary(g)
    if ai_models:
        lines.append("AI Providers & Models:")
        lines.extend(ai_models)

    nested_ai_subs = {
        sub for subs in g.ai_attachments.values() for _, sub in subs
    }
    ai_hosts = [
        n
        for n in g.topo_order
        if n in g.ai_attachments
        and n not in g.ai_only_nodes
        and n not in nested_ai_subs
    ]
    if ai_hosts:
        lines.append("AI Attachments:")
        if len(ai_hosts) <= 6:
            shown_hosts = ai_hosts
        else:
            # Always preserve terminal AI hosts (e.g., final arbitrator agent).
            terminal_hosts = [h for h in ai_hosts if not g.main_out.get(h)]
            shown_hosts = list(ai_hosts[:5])
            for th in terminal_hosts:
                if th not in shown_hosts and len(shown_hosts) < 6:
                    shown_hosts.append(th)
            for h in ai_hosts:
                if h not in shown_hosts and len(shown_hosts) < 6:
                    shown_hosts.append(h)
        for host in shown_hosts:
            hname = _truncate_text(g.display_names.get(host, host), 36)
            tree = _truncate_text(_format_ai_tree(host, g), 130)
            lines.append(f"- {hname} <- {tree}")
        if len(ai_hosts) > len(shown_hosts):
            lines.append(
                f"- (+{len(ai_hosts) - len(shown_hosts)} more AI host nodes)"
            )

    # 4. Topology Highlights (branches, loops, merges, functional error flow).
    topo_notes: list[str] = []
    if_switch = [
        n
        for n in g.topo_order
        if n in g.branch_nodes
        and _clean_node_type(g.nodes_by_name[n]["type"]) in {"if", "switch"}
    ]
    for bnode in if_switch[:4]:
        spec = _format_node_spec(g.nodes_by_name[bnode], g.display_names)
        slots = g.main_out.get(bnode, [])
        outs = [
            f"{_slot_label(bnode, idx, g)}->"
            f"{_truncate_text(g.display_names.get(tgts[0], tgts[0]), 22)}"
            for idx, tgts in slots
            if tgts
        ]
        topo_notes.append(f"Branch {spec}: {'; '.join(outs[:3])}")
    if len(if_switch) > 4:
        topo_notes.append(f"(+{len(if_switch) - 4} more If/Switch branches)")

    loops = [
        n
        for n in g.topo_order
        if n in g.exec_nodes
        and _clean_node_type(g.nodes_by_name[n]["type"]) == "splitInBatches"
    ]
    if loops:
        loop_names = ", ".join(
            _truncate_text(g.display_names.get(n, n), 28) for n in loops[:4]
        )
        extra = f" (+{len(loops) - 4})" if len(loops) > 4 else ""
        topo_notes.append(f"Batch loops ({len(loops)}): {loop_names}{extra}")
    elif g.back_edges:
        edges_txt = ", ".join(
            f"{_truncate_text(g.display_names.get(u, u), 22)}->"
            f"{_truncate_text(g.display_names.get(v, v), 22)}"
            for u, v in sorted(g.back_edges)[:3]
        )
        topo_notes.append(f"Cycles ({len(g.back_edges)}): {edges_txt}")

    if g.merge_nodes:
        merges = [n for n in g.topo_order if n in g.merge_nodes]
        m_txt = ", ".join(
            _truncate_text(g.display_names.get(n, n), 26) for n in merges[:4]
        )
        extra = f" (+{len(merges) - 4})" if len(merges) > 4 else ""
        topo_notes.append(f"Merges ({len(merges)}): {m_txt}{extra}")

    fanouts = [
        (n, len(tgts))
        for n in g.topo_order
        if n in g.exec_nodes
        for _, tgts in g.main_out.get(n, [])
        if len(tgts) >= 2
    ]
    if fanouts:
        f_txt = "; ".join(
            f"{_truncate_text(g.display_names.get(n, n), 24)}->{cnt} parallel"
            for n, cnt in fanouts[:3]
        )
        extra = f" (+{len(fanouts) - 3})" if len(fanouts) > 3 else ""
        topo_notes.append(f"Parallel fanout ({len(fanouts)}): {f_txt}{extra}")

    if g.error_triggers:
        err_flow = _build_flow_lines(g.error_triggers, g, inline_specs=True)
        if err_flow:
            topo_notes.append(f"Error flow: {err_flow[0].lstrip('- ')}")

    if topo_notes:
        lines.append("Topology Highlights:")
        lines.extend(f"- {note}" for note in topo_notes)

    # 5. Terminal Outputs (deduplicated; noOps already pruned).
    sinks = [
        n for n in g.topo_order if n in g.exec_nodes and not g.main_out.get(n)
    ]
    if sinks:
        seen_sink_specs: list[str] = []
        for s in sinks:
            sp = _format_node_spec(g.nodes_by_name[s], g.display_names)
            if sp not in seen_sink_specs:
                seen_sink_specs.append(sp)
        lines.append("Terminal Outputs:")
        for sp in seen_sink_specs[:6]:
            lines.append(f"- {sp}")
        if len(seen_sink_specs) > 6:
            lines.append(f"- (+{len(seen_sink_specs) - 6} more terminal outputs)")

    return _cap_lines(lines, MAX_DIGEST_CHARS)


def _cap_lines(lines: list[str], max_chars: int) -> str:
    """Join lines while strictly guaranteeing total length <= max_chars."""
    text = "\n".join(lines)
    if len(text) <= max_chars:
        return text
    suffix = "\n... [truncated]"
    budget = max_chars - len(suffix)
    kept: list[str] = []
    used = 0
    for line in lines:
        add = len(line) + (1 if kept else 0)
        if used + add > budget:
            if not kept:
                kept.append(line[:budget])
            break
        kept.append(line)
        used += add
    return "\n".join(kept) + suffix


def build_workflow_digest(workflow: dict[str, Any]) -> str:
    """Build a graph-first filtered deterministic digest capped at 1,800 chars."""
    nodes = workflow.get("nodes") or []
    if not nodes:
        return "Summary: 0 nodes"

    g = _analyze_graph(workflow)
    if not g.topo_order:
        return "Summary: 0 nodes"

    tier0 = _render_full_digest(g)
    if len(tier0) <= MAX_DIGEST_CHARS:
        return tier0

    tier1 = _render_compressed_digest(g)
    if len(tier1) <= MAX_DIGEST_CHARS:
        return tier1

    return _render_skeleton_digest(g)


# ---------------------------------------------------------------------------
# Component B: Deterministic Opener Assignment & Structured Prompt
# ---------------------------------------------------------------------------


def classify_primary_trigger(workflow: dict[str, Any]) -> str:
    """Classify opener triggers; subworkflow invocation uses event families."""
    g = _analyze_graph(workflow)
    trig_shorts = [
        _clean_node_type(g.nodes_by_name[n]["type"])
        for n in (g.primary_triggers + g.error_triggers)
    ]
    if MCP_TRIGGER in trig_shorts:
        return "mcp"
    if any(s in {"scheduleTrigger", "cron"} for s in trig_shorts):
        return "schedule"
    if "webhook" in trig_shorts:
        return "webhook"
    if "chatTrigger" in trig_shorts:
        return "chat"
    if any(s in MANUAL_TRIGGERS for s in trig_shorts):
        return "manual"
    return "event"


def assign_opener_family(
    record_id: str,
    workflow: dict[str, Any],
) -> tuple[str, str]:
    """Deterministically assign a trigger-compatible opener family via SHA-256."""
    trig_kind = classify_primary_trigger(workflow)
    families = TRIGGER_OPENER_FAMILIES.get(trig_kind, TRIGGER_OPENER_FAMILIES["event"])
    digest = hashlib.sha256(record_id.encode("utf-8")).digest()
    idx = int.from_bytes(digest[:8], "big") % len(families)
    family = families[idx]
    return family, OPENER_FAMILY_INSTRUCTIONS[family]


def classify_actual_opener_family(
    text: str,
    *,
    trigger_kind: str | None = None,
) -> str:
    """Classify the actual opening style of a generated detailed_request."""
    cleaned = text.strip()
    if not cleaned:
        return "empty"
    if trigger_kind == "mcp" and OPENER_FAMILY_PATTERNS["mcp_first"].search(cleaned):
        return "mcp_first"
    if trigger_kind == "mcp" and OPENER_FAMILY_PATTERNS["expose"].search(cleaned):
        return "expose"
    if trigger_kind == "manual" and OPENER_FAMILY_PATTERNS["manual_first"].search(
        cleaned
    ):
        return "manual_first"
    if trigger_kind == "schedule" and OPENER_FAMILY_PATTERNS["schedule_first"].search(
        cleaned
    ):
        return "schedule_first"
    if trigger_kind == "webhook" and OPENER_FAMILY_PATTERNS["webhook_first"].search(
        cleaned
    ):
        return "webhook_first"
    if trigger_kind == "chat" and OPENER_FAMILY_PATTERNS["chat_first"].search(cleaned):
        return "chat_first"
    ordered = (
        "mcp_first",
        "manual_first",
        "schedule_first",
        "create",
        "build",
        "i_need",
        "automatically",
        "design",
        "set_up",
        "expose",
        "event_first",
    )
    for fam in ordered:
        if OPENER_FAMILY_PATTERNS[fam].search(cleaned):
            return fam
    return "other"


def _scrub_overview_text(text: str) -> str:
    cleaned = text.replace(REDACTED_MARKER, "a configured value")
    return re.sub(r"\s+", " ", cleaned).strip()


def _format_overview_context(
    overview: dict[str, Any] | None,
    max_chars: int = MAX_OVERVIEW_CHARS,
) -> str:
    if not isinstance(overview, dict):
        return "Overview: (none provided — rely solely on Graph Digest)"

    title = _scrub_overview_text(str(overview.get("title") or ""))
    body = _scrub_overview_text(str(overview.get("overview") or ""))
    blocks = [
        _scrub_overview_text(str(b))
        for b in (overview.get("logical_blocks") or [])[:5]
        if str(b).strip()
    ]
    use_cases = [
        _scrub_overview_text(str(u))
        for u in (overview.get("target_use_cases") or [])[:5]
        if str(u).strip()
    ]

    if not title and not body and not blocks and not use_cases:
        return "Overview: (none provided — rely solely on Graph Digest)"

    parts: list[str] = []
    if title:
        parts.append(f"Title: {_truncate_text(title, 140)}")

    remaining = max_chars - sum(len(p) + 1 for p in parts)
    extra_lines: list[str] = []
    if blocks:
        extra_lines.append("Logical blocks:")
        extra_lines.extend(f"- {_truncate_text(b, 110)}" for b in blocks[:5])
    if use_cases:
        extra_lines.append("Target use cases:")
        extra_lines.extend(f"- {_truncate_text(u, 90)}" for u in use_cases[:5])

    extra_budget = min(sum(len(x) + 1 for x in extra_lines), max(remaining // 2, 0))
    body_budget = max(remaining - extra_budget - 12, 120) if body else 0

    if body:
        parts.append(f"Overview: {_truncate_text(body, body_budget)}")
    elif not blocks and not use_cases:
        parts.append("Overview: (none provided — rely solely on Graph Digest)")

    if extra_lines:
        used = sum(len(p) + 1 for p in parts)
        for line in extra_lines:
            if used + len(line) + 1 > max_chars:
                break
            parts.append(line)
            used += len(line) + 1

    text = "\n".join(parts)
    return text[:max_chars].rstrip() if len(text) > max_chars else text


def build_generation_messages(
    record: dict[str, Any],
    *,
    retry_hint: str | None = None,
) -> list[dict[str, str]]:
    """Build static-system + graph-grounded user chat messages with opener guidance."""
    overview_block = _format_overview_context(record.get("overview"))
    wf = record["workflow"]
    digest = build_workflow_digest(wf)
    rec_id = str(record.get("id") or "default")
    opener_family, opener_instruction = assign_opener_family(rec_id, wf)

    user_content = (
        f"{overview_block}\n\n"
        f"Opener style ({opener_family}): {opener_instruction}\n\n"
        f"Graph Digest:\n{digest}"
    )
    if retry_hint:
        user_content += (
            f"\n\nCorrection required (fix all issues from previous attempt): "
            f"{retry_hint}"
        )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]


# ---------------------------------------------------------------------------
# Component C: Deterministic Quality Gate (Unified Filtered Graph)
# ---------------------------------------------------------------------------


def _split_camel_words(name: str) -> str:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
    spaced = re.sub(r"[_-]+", " ", spaced)
    return re.sub(r"\s+", " ", spaced).strip().lower()


def _service_family_for_node(
    node_type: str,
) -> tuple[str, str, tuple[str, ...]] | None:
    """Return (family_id, display_name, synonyms) for a recognizable service node."""
    short = _clean_node_type(node_type)
    if short in GENERIC_STRUCTURAL_TYPES:
        return None
    low = short.lower()
    if low in _SHORT_TO_FAMILY:
        fam = _SHORT_TO_FAMILY[low]
        display, syns = SERVICE_SYNONYMS[fam]
        return fam, display, syns

    stem = short
    for prefix in ("lmChat", "embeddings", "vectorStore", "tool"):
        if stem.startswith(prefix) and len(stem) > len(prefix):
            stem = stem[len(prefix) :]
            break
    for suffix in ("Trigger", "Tool"):
        if stem.endswith(suffix) and len(stem) > len(suffix):
            stem = stem[: -len(suffix)]
            break

    stem_low = stem.lower()
    if stem_low in _SHORT_TO_FAMILY:
        fam = _SHORT_TO_FAMILY[stem_low]
        display, syns = SERVICE_SYNONYMS[fam]
        return fam, display, syns
    if stem_low in SERVICE_SYNONYMS:
        display, syns = SERVICE_SYNONYMS[stem_low]
        return stem_low, display, syns
    snake = _split_camel_words(stem).replace(" ", "_")
    if snake in SERVICE_SYNONYMS:
        display, syns = SERVICE_SYNONYMS[snake]
        return snake, display, syns

    words = _split_camel_words(stem)
    if len(words) < 3 or words in {"node", "custom", "api", "http", "data", "helper"}:
        return None
    syns_list = [words]
    compact = words.replace(" ", "")
    if compact != words:
        syns_list.append(compact)
    return f"svc:{compact}", words.title(), tuple(syns_list)


def extract_expected_services(
    workflow: dict[str, Any],
) -> list[tuple[str, str, tuple[str, ...]]]:
    """Extract unique recognizable services from the unified filtered graph.

    Counts each service/gateway family (e.g., OpenRouter) once per workflow and
    never includes disconnected or disabled nodes.
    """
    filtered_nodes = get_filtered_workflow_nodes(workflow)
    seen: set[str] = set()
    services: list[tuple[str, str, tuple[str, ...]]] = []
    for node in filtered_nodes:
        fam = _service_family_for_node(node.get("type", ""))
        if fam is not None and fam[0] not in seen:
            seen.add(fam[0])
            services.append(fam)
    return services


def _text_matches_synonym(text_lower: str, synonym: str) -> bool:
    escaped = re.escape(synonym.lower())
    pattern = rf"(?<![a-z0-9]){escaped}(?![a-z0-9])"
    return re.search(pattern, text_lower) is not None


def _word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text))


def validate_nl_pair(
    pair: dict[str, Any],
    workflow: dict[str, Any],
    *,
    expected_opener: str | None = None,
) -> tuple[list[str], float]:
    """Validate an NL pair; return errors and a heuristic mention-coverage score.

    The backwards-compatible ``structural_coverage`` field measures mentions of
    unique service families plus a generic branching cue in the detailed request.
    It does not verify graph edges, operations, schedules, or semantic correctness.
    Uses the same filtered executable + attached AI graph as digest rendering.
    """
    errors: list[str] = []
    if not isinstance(pair, dict):
        return ["output_not_object"], 0.0

    extra_keys = sorted(set(pair.keys()) - {"concise_request", "detailed_request"})
    if extra_keys:
        errors.append(f"unexpected_keys({', '.join(extra_keys)})")

    concise = pair.get("concise_request")
    detailed = pair.get("detailed_request")
    if not isinstance(concise, str) or not concise.strip():
        errors.append("missing_or_empty_concise_request")
        concise = ""
    else:
        concise = concise.strip()

    if not isinstance(detailed, str) or not detailed.strip():
        errors.append("missing_or_empty_detailed_request")
        detailed = ""
    else:
        detailed = detailed.strip()

    if not concise or not detailed:
        return errors, 0.0

    if len(concise) >= len(detailed):
        errors.append("concise_not_shorter_than_detailed")

    g = _analyze_graph(workflow)
    n_nodes = len(g.topo_order) or len(workflow.get("nodes") or [])
    concise_min = 6 if n_nodes <= 2 else 8
    detailed_min = 15 if n_nodes <= 2 else 20
    c_words = _word_count(concise)
    d_words = _word_count(detailed)
    if not (concise_min <= c_words <= 45):
        errors.append(
            f"concise_word_count_out_of_bounds({c_words}, expected {concise_min}-45)"
        )
    if not (detailed_min <= d_words <= 200):
        errors.append(
            f"detailed_word_count_out_of_bounds({d_words}, expected {detailed_min}-200)"
        )

    for field_name, text in (
        ("concise_request", concise),
        ("detailed_request", detailed),
    ):
        for label, pattern in (
            *_DOC_VOICE_PATTERNS,
            *_CHATTER_PATTERNS,
            *_LEAKAGE_PATTERNS,
        ):
            if pattern.search(text):
                errors.append(f"{field_name}:{label}")

    # Trigger-compatible & family-level opener validation on detailed_request.
    trig_kind = classify_primary_trigger(workflow)
    if trig_kind != "schedule" and _SCHEDULE_ONLY_OPENER_RE.search(detailed):
        errors.append(
            f"detailed_request:trigger_incompatible_opener"
            f"(schedule opener on '{trig_kind}' workflow)"
        )
    if expected_opener is not None:
        pat = OPENER_FAMILY_PATTERNS.get(expected_opener)
        if pat is not None and not pat.search(detailed):
            actual = classify_actual_opener_family(detailed, trigger_kind=trig_kind)
            instr = OPENER_FAMILY_INSTRUCTIONS.get(expected_opener, "")
            errors.append(
                f"detailed_request:opener_family_mismatch"
                f"(expected '{expected_opener}', got '{actual}'): {instr}"
            )

    # Unified filtered graph for structural_coverage on detailed_request.
    expected_services = extract_expected_services(workflow)
    has_branching = any(
        _clean_node_type(g.nodes_by_name[n]["type"]) in {"if", "switch"}
        for n in g.exec_nodes
    )

    detailed_lower = detailed.lower()
    missing_items: list[str] = []
    matched = 0
    total = len(expected_services) + (1 if has_branching else 0)

    for _, display, synonyms in expected_services:
        if any(_text_matches_synonym(detailed_lower, syn) for syn in synonyms):
            matched += 1
        else:
            missing_items.append(display)

    if has_branching:
        if _BRANCHING_CUE_RE.search(detailed):
            matched += 1
        else:
            missing_items.append("conditional branching/routing logic")

    coverage = round(matched / total, 4) if total > 0 else 1.0

    if len(expected_services) >= 2 and coverage < 0.5:
        errors.append(
            f"low_structural_coverage({coverage:.2f}): detailed_request missing "
            + ", ".join(missing_items[:6])
        )

    return errors, coverage


def format_retry_hint(errors: list[str]) -> str:
    """Turn validation/parsing errors into a crisp retry instruction."""
    return "; ".join(errors[:5])


# ---------------------------------------------------------------------------
# Component D: Loading, Stratified Selection, vLLM Runner, Manifest & CLI
# ---------------------------------------------------------------------------


def _guard_output_path(output_path: Path, input_path: Path | None = None) -> None:
    """Refuse to overwrite the input workflow file."""
    if input_path is not None and output_path.resolve() == input_path.resolve():
        raise ValueError(
            f"Refusing to overwrite input file '{input_path}' with output path "
            f"'{output_path}'"
        )


def _parse_id_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    ids: list[str] = []
    seen: set[str] = set()
    for part in re.split(r"[\s,]+", raw.strip()):
        pid = part.strip()
        if pid and pid not in seen:
            seen.add(pid)
            ids.append(pid)
    return ids


def load_ids_file(path: Path) -> list[str]:
    """Load workflow IDs from a text file (newline/comma separated, # comments)."""
    ids: list[str] = []
    seen: set[str] = set()
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            clean = line.split("#", 1)[0].strip()
            for pid in _parse_id_list(clean):
                if pid not in seen:
                    seen.add(pid)
                    ids.append(pid)
    return ids


def load_clean_workflows(path: Path) -> tuple[list[dict[str, Any]], int]:
    """Load Phase 1 clean_workflows.jsonl, verifying unique non-empty IDs."""
    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    malformed = 0

    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                malformed += 1
                print(
                    f"[warn] Skipping malformed JSON at {path}:{line_no}",
                    file=sys.stderr,
                )
                continue
            if (
                not isinstance(rec, dict)
                or not isinstance(rec.get("workflow"), dict)
                or not isinstance(rec["workflow"].get("nodes"), list)
                or not isinstance(rec["workflow"].get("connections"), dict)
            ):
                malformed += 1
                print(
                    f"[warn] Skipping structurally invalid record at {path}:{line_no}",
                    file=sys.stderr,
                )
                continue

            rec_id = rec.get("id")
            if not isinstance(rec_id, str) or not rec_id.strip():
                raise ValueError(f"Empty or missing workflow id at {path}:{line_no}")
            if rec_id in seen_ids:
                raise ValueError(
                    f"Duplicate workflow id '{rec_id}' at {path}:{line_no}"
                )
            seen_ids.add(rec_id)
            records.append(rec)

    return records, malformed


def _record_tags(record: dict[str, Any]) -> tuple[str, set[str]]:
    """Return (complexity_tier, overlapping_bucket_tags) for stratified selection."""
    wf = record["workflow"]
    st = graph_metrics(wf)
    tier = str(st["complexity"])
    types = [n.get("type", "") for n in wf.get("nodes", [])]
    shorts = {_clean_node_type(t) for t in types}
    ov = record.get("overview") or {}
    ov_src = str(ov.get("source_type") or "none")
    ov_text = str(ov.get("overview") or "").strip()

    tags: set[str] = {f"tier:{tier}"}
    if st["branching"] or "if" in shorts or "switch" in shorts:
        tags.add("branching")
    if any(t.startswith("@n8n/n8n-nodes-langchain.") for t in types):
        tags.add("langchain_ai")
    if ov_src != "readme":
        tags.add("non_readme_overview")
    if ov_src == "readme" and not ov_text:
        tags.add("empty_readme_overview")
    if len(types) >= 40:
        tags.add("large_40plus")
    if st["loop_nodes"] > 0 or st["cycle"]:
        tags.add("loop_or_cycle")
    if ERROR_TRIGGER in shorts:
        tags.add("error_trigger")
    if MCP_TRIGGER in shorts:
        tags.add("mcp_trigger")
    return tier, tags


_REPORT_BUCKETS: tuple[str, ...] = (
    "tier:simple",
    "tier:intermediate",
    "tier:complex",
    "branching",
    "langchain_ai",
    "non_readme_overview",
    "empty_readme_overview",
    "large_40plus",
    "loop_or_cycle",
    "error_trigger",
    "mcp_trigger",
)


def select_stratified_records(
    records: list[dict[str, Any]],
    limit: int,
    *,
    seed: int = 42,
    pinned_ids: tuple[str, ...] = PINNED_PILOT_IDS,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Deterministically select `limit` unique records across overlapping buckets."""
    if limit <= 0 or not records:
        return [], {"selected": 0, "total": len(records), "pinned": [], "buckets": {}}

    tag_map: dict[str, set[str]] = {}
    tier_map: dict[str, str] = {}
    full_counts: Counter[str] = Counter()
    for rec in records:
        rid = rec["id"]
        tier, tags = _record_tags(rec)
        tier_map[rid] = tier
        tag_map[rid] = tags
        full_counts.update(tags)

    target = min(limit, len(records))
    by_id = {rec["id"]: rec for rec in records}
    selected: list[dict[str, Any]] = []
    selected_ids: set[str] = set()
    pinned_included: list[str] = []

    def _add(rec: dict[str, Any]) -> None:
        rid = rec["id"]
        if rid not in selected_ids and len(selected) < target:
            selected_ids.add(rid)
            selected.append(rec)

    for pid in pinned_ids:
        if pid in by_id and len(selected) < target:
            _add(by_id[pid])
            pinned_included.append(pid)

    simple_q = max(1, round(target * 0.14)) if full_counts["tier:simple"] else 0
    complex_q = max(1, round(target * 0.44)) if full_counts["tier:complex"] else 0
    inter_q = max(0, target - simple_q - complex_q)
    tier_targets = {
        "tier:simple": min(simple_q, full_counts["tier:simple"]),
        "tier:intermediate": min(inter_q, full_counts["tier:intermediate"]),
        "tier:complex": min(complex_q, full_counts["tier:complex"]),
    }

    feature_floors = {
        "error_trigger": min(
            max(1, round(target * 0.04)), full_counts["error_trigger"]
        ),
        "mcp_trigger": min(
            max(1, round(target * 0.04)), full_counts["mcp_trigger"]
        ),
        "large_40plus": min(
            max(1, round(target * 0.10)), full_counts["large_40plus"]
        ),
        "empty_readme_overview": min(
            max(1, round(target * 0.10)), full_counts["empty_readme_overview"]
        ),
        "non_readme_overview": min(
            max(1, round(target * 0.20)), full_counts["non_readme_overview"]
        ),
        "loop_or_cycle": min(
            max(1, round(target * 0.20)), full_counts["loop_or_cycle"]
        ),
        "langchain_ai": min(
            max(1, round(target * 0.40)), full_counts["langchain_ai"]
        ),
        "branching": min(max(1, round(target * 0.50)), full_counts["branching"]),
    }

    rng = random.Random(seed)
    candidates = [rec for rec in records if rec["id"] not in selected_ids]
    rng.shuffle(candidates)
    order_rank = {rec["id"]: idx for idx, rec in enumerate(candidates)}

    sel_counts: Counter[str] = Counter()
    for rec in selected:
        sel_counts.update(tag_map[rec["id"]])

    while len(selected) < target:
        unsatisfied_feats = [
            b for b, floor in feature_floors.items() if sel_counts[b] < floor
        ]
        unsatisfied_tiers = {
            t for t, q in tier_targets.items() if sel_counts[t] < q
        }
        chosen: dict[str, Any] | None = None

        if unsatisfied_feats:
            unsatisfied_feats.sort(key=lambda b: (full_counts[b], b))
            for bucket in unsatisfied_feats:
                pool = [
                    r
                    for r in candidates
                    if r["id"] not in selected_ids and bucket in tag_map[r["id"]]
                ]
                if not pool:
                    feature_floors[bucket] = sel_counts[bucket]
                    continue
                need_set = set(unsatisfied_feats)
                chosen = min(
                    pool,
                    key=lambda r: (
                        0 if f"tier:{tier_map[r['id']]}" in unsatisfied_tiers else 1,
                        -len(tag_map[r["id"]] & need_set),
                        order_rank[r["id"]],
                    ),
                )
                break
        elif unsatisfied_tiers:
            pool = [
                r
                for r in candidates
                if r["id"] not in selected_ids
                and f"tier:{tier_map[r['id']]}" in unsatisfied_tiers
            ]
            if pool:
                chosen = pool[0]

        if chosen is None:
            remaining_pool = [r for r in candidates if r["id"] not in selected_ids]
            if not remaining_pool:
                break
            chosen = remaining_pool[0]

        _add(chosen)
        sel_counts.update(tag_map[chosen["id"]])

    assert len(selected_ids) == len(selected)

    bucket_report: dict[str, Any] = {}
    for b in _REPORT_BUCKETS:
        sc = sel_counts[b]
        fc = full_counts[b]
        bucket_report[b] = {
            "selected": sc,
            "selected_pct": round(100.0 * sc / max(len(selected), 1), 1),
            "population": fc,
            "population_pct": round(100.0 * fc / max(len(records), 1), 1),
        }

    report = {
        "selected": len(selected),
        "unique_ids": len(selected_ids),
        "total": len(records),
        "seed": seed,
        "pinned_included": pinned_included,
        "buckets": bucket_report,
    }
    return selected, report


def strip_thinking_blocks(text: str) -> str:
    """Defensively strip any <think>...</think> reasoning traces before JSON parsing."""
    cleaned = _THINK_BLOCK_RE.sub("", text).strip()
    if "<think>" in cleaned.lower():
        brace = cleaned.find("{")
        if brace != -1:
            cleaned = cleaned[brace:].strip()
    return cleaned


@dataclass(frozen=True)
class GenerationResult:
    """Single model completion returned by a batch generation callable."""

    text: str
    finish_reason: str | None = None


GenerateBatchFn = Callable[
    [list[list[dict[str, str]]], int],
    list[GenerationResult],
]


def _failed_csv_path(output_path: Path) -> Path:
    return output_path.with_name(f"{output_path.stem}_failed.csv")


def _load_completed_records(output_path: Path) -> dict[str, dict[str, Any]]:
    completed: dict[str, dict[str, Any]] = {}
    if not output_path.exists():
        return completed
    with output_path.open("r", encoding="utf-8") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(rec, dict) and isinstance(rec.get("id"), str) and rec["id"]:
                completed[rec["id"]] = rec
    return completed


def _load_existing_failures(
    failed_path: Path,
    exclude_ids: set[str],
) -> dict[str, dict[str, str]]:
    """Load prior failed rows, pruning any ID already completed or being retried."""
    rows: dict[str, dict[str, str]] = {}
    if not failed_path.exists():
        return rows
    with failed_path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            rid = (row.get("id") or "").strip()
            if rid and rid not in exclude_ids:
                rows[rid] = {
                    "id": rid,
                    "cluster_id": row.get("cluster_id", ""),
                    "retries": row.get("retries", ""),
                    "finish_reason": row.get("finish_reason", ""),
                    "errors": row.get("errors", ""),
                    "raw_preview": row.get("raw_preview", ""),
                }
    return rows


_FAILED_FIELDS = (
    "id",
    "cluster_id",
    "retries",
    "finish_reason",
    "errors",
    "raw_preview",
)


def _write_failures_csv(
    failed_path: Path,
    failed_by_id: dict[str, dict[str, str]],
) -> None:
    if not failed_by_id and not failed_path.exists():
        return
    failed_path.parent.mkdir(parents=True, exist_ok=True)
    with failed_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=_FAILED_FIELDS)
        writer.writeheader()
        for rid in sorted(failed_by_id):
            writer.writerow(failed_by_id[rid])
        handle.flush()


def _serialize_jsonl_line(obj: dict[str, Any]) -> str:
    line = json.dumps(obj, ensure_ascii=False, allow_nan=False)
    return line.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029") + "\n"


def _sha256_file(path: Path | None) -> str | None:
    if path is None or not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _git_commit_sha() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=5,
        )
        return out.strip() or "unknown"
    except Exception:
        return "unknown"


def _package_version(pkg: str) -> str | None:
    try:
        return importlib.metadata.version(pkg)
    except importlib.metadata.PackageNotFoundError:
        return None


def _detect_gpu_info() -> dict[str, Any] | None:
    try:
        import torch  # type: ignore[import-not-found]

        if torch.cuda.is_available():
            count = torch.cuda.device_count()
            names = [torch.cuda.get_device_name(i) for i in range(count)]
            return {"count": count, "devices": names}
    except Exception:
        pass
    return None


def _distribution_dict(counter: Counter[str], total: int) -> dict[str, dict[str, Any]]:
    denom = max(total, 1)
    return {
        k: {"count": v, "pct": round(100.0 * v / denom, 2)}
        for k, v in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    }


def write_generation_manifest(
    *,
    output_path: Path,
    records: list[dict[str, Any]],
    stats: dict[str, int],
    model_name: str,
    input_path: Path | None = None,
    sampling_config: dict[str, Any] | None = None,
) -> Path:
    """Write reproducibility manifest alongside the output JSONL."""
    expected_counts: Counter[str] = Counter()
    for rec in records:
        fam, _ = assign_opener_family(rec["id"], rec["workflow"])
        expected_counts[fam] += 1

    completed = _load_completed_records(output_path)
    actual_counts: Counter[str] = Counter()
    by_id = {r["id"]: r for r in records}
    for rid, item in completed.items():
        if rid in by_id:
            tkind = classify_primary_trigger(by_id[rid]["workflow"])
            actual_counts[
                classify_actual_opener_family(
                    str(item.get("detailed_request") or ""),
                    trigger_kind=tkind,
                )
            ] += 1

    manifest: dict[str, Any] = {
        "git_commit_sha": _git_commit_sha(),
        "source_path": str(input_path) if input_path else None,
        "source_sha256": _sha256_file(input_path),
        "output_path": str(output_path),
        "model_id": model_name,
        "vllm_version": _package_version("vllm"),
        "prompt_sha256": hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest(),
        "sampling_params": sampling_config or {},
        "gpu_info": _detect_gpu_info(),
        "counts": stats,
        "expected_opener_distribution": _distribution_dict(
            expected_counts, len(records)
        ),
        "actual_opener_distribution": _distribution_dict(
            actual_counts, sum(actual_counts.values())
        ),
    }
    manifest_path = output_path.with_name("generation_manifest.json")
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return manifest_path


def process_records(
    records: list[dict[str, Any]],
    generate_fn: GenerateBatchFn,
    *,
    output_path: Path,
    model_name: str,
    chunk_size: int = 250,
    max_retries: int = 2,
    input_path: Path | None = None,
    sampling_config: dict[str, Any] | None = None,
) -> dict[str, int]:
    """Run resumable chunked generation + validation + retry loop + manifest."""
    _guard_output_path(output_path, input_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    failed_path = _failed_csv_path(output_path)

    completed_ids = set(_load_completed_records(output_path).keys())
    pending = [rec for rec in records if rec["id"] not in completed_ids]
    pending_ids = {rec["id"] for rec in pending}

    failed_by_id = _load_existing_failures(failed_path, completed_ids | pending_ids)
    _write_failures_csv(failed_path, failed_by_id)

    skipped = len(records) - len(pending)
    succeeded = 0
    failed = 0
    total_retries = 0

    with output_path.open("a", encoding="utf-8", newline="\n") as out_f:
        for start in range(0, len(pending), max(chunk_size, 1)):
            chunk = pending[start : start + max(chunk_size, 1)]
            active: list[tuple[dict[str, Any], str | None]] = [
                (rec, None) for rec in chunk
            ]
            chunk_passed: list[dict[str, Any]] = []
            chunk_failed: list[dict[str, str]] = []

            for attempt in range(max_retries + 1):
                if not active:
                    break
                batch_messages = [
                    build_generation_messages(rec, retry_hint=hint)
                    for rec, hint in active
                ]
                results = generate_fn(batch_messages, attempt)
                if len(results) != len(active):
                    raise RuntimeError(
                        f"Batch generator returned {len(results)} results "
                        f"for {len(active)} prompts"
                    )

                next_active: list[tuple[dict[str, Any], str | None]] = []
                for (rec, _), res in zip(active, results, strict=True):
                    errors: list[str] = []
                    coverage = 0.0
                    parsed: Any = None
                    expected_opener, _ = assign_opener_family(
                        rec["id"], rec["workflow"]
                    )

                    if res.finish_reason == "length":
                        errors.append(
                            "truncated_output(finish_reason=length): keep both "
                            "requests concise within target word limits"
                        )
                    else:
                        cleaned_text = strip_thinking_blocks(res.text)
                        try:
                            parsed = json.loads(cleaned_text)
                        except json.JSONDecodeError as exc:
                            errors.append(
                                f"invalid_json({exc.msg}): return strictly valid JSON"
                            )
                        else:
                            errors, coverage = validate_nl_pair(
                                parsed,
                                rec["workflow"],
                                expected_opener=expected_opener,
                            )

                    if not errors and isinstance(parsed, dict):
                        chunk_passed.append(
                            {
                                "id": rec["id"],
                                "cluster_id": rec.get("cluster_id", ""),
                                "structure_hash": rec.get("structure_hash", ""),
                                "concise_request": parsed["concise_request"].strip(),
                                "detailed_request": parsed["detailed_request"].strip(),
                                "structural_coverage": coverage,
                                "retries": attempt,
                                "model": model_name,
                            }
                        )
                        total_retries += attempt
                        failed_by_id.pop(rec["id"], None)
                    elif attempt < max_retries:
                        next_active.append((rec, format_retry_hint(errors)))
                    else:
                        preview = _truncate_text(res.text.replace("\n", " "), 200)
                        chunk_failed.append(
                            {
                                "id": rec["id"],
                                "cluster_id": str(rec.get("cluster_id", "")),
                                "retries": str(attempt),
                                "finish_reason": str(res.finish_reason or ""),
                                "errors": "; ".join(errors),
                                "raw_preview": preview,
                            }
                        )
                active = next_active

            for item in chunk_passed:
                out_f.write(_serialize_jsonl_line(item))
            out_f.flush()

            for frow in chunk_failed:
                failed_by_id[frow["id"]] = frow
            _write_failures_csv(failed_path, failed_by_id)

            succeeded += len(chunk_passed)
            failed += len(chunk_failed)

    stats = {
        "total_selected": len(records),
        "skipped_existing": skipped,
        "succeeded": succeeded,
        "failed": failed,
        "total_retries": total_retries,
    }
    write_generation_manifest(
        output_path=output_path,
        records=records,
        stats=stats,
        model_name=model_name,
        input_path=input_path,
        sampling_config=sampling_config,
    )
    return stats


def _build_structured_decoding_kwargs(
    sampling_params_cls: Any,
    vllm_sampling_module: Any,
) -> dict[str, Any]:
    """Probe vLLM SamplingParams via try/except (msgspec.Struct-safe for 0.34.0+)."""
    structured_cls = getattr(vllm_sampling_module, "StructuredOutputsParams", None)
    if structured_cls is not None:
        try:
            so_obj = structured_cls(json=NL_PAIR_JSON_SCHEMA)
            sampling_params_cls(structured_outputs=so_obj)
            return {"structured_outputs": so_obj}
        except TypeError:
            pass

    guided_cls = getattr(vllm_sampling_module, "GuidedDecodingParams", None)
    if guided_cls is not None:
        try:
            gd_obj = guided_cls(json=NL_PAIR_JSON_SCHEMA)
            sampling_params_cls(guided_decoding=gd_obj)
            return {"guided_decoding": gd_obj}
        except TypeError:
            pass

    raise RuntimeError(
        "Installed vLLM SamplingParams supports neither structured_outputs "
        "nor guided_decoding."
    )


def create_vllm_generator(
    *,
    model: str,
    max_model_len: int = 4096,
    max_output_tokens: int = 512,
    gpu_memory_utilization: float = 0.90,
    quantization: str | None = None,
    tensor_parallel_size: int = 1,
) -> GenerateBatchFn:
    """Lazily initialize offline vLLM with prefix caching and JSON-schema decoding."""
    import vllm.sampling_params as vllm_sp  # type: ignore[import-not-found]
    from vllm import LLM, SamplingParams  # type: ignore[import-not-found]

    llm_kwargs: dict[str, Any] = {
        "model": model,
        "enable_prefix_caching": True,
        "max_model_len": max_model_len,
        "gpu_memory_utilization": gpu_memory_utilization,
        "tensor_parallel_size": tensor_parallel_size,
    }
    if quantization:
        llm_kwargs["quantization"] = quantization

    llm = LLM(**llm_kwargs)
    tokenizer = llm.get_tokenizer()
    structured_kwargs = _build_structured_decoding_kwargs(SamplingParams, vllm_sp)

    def _apply_template(messages: list[dict[str, str]]) -> str:
        try:
            return str(
                tokenizer.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True,
                    enable_thinking=False,
                )
            )
        except TypeError:
            return str(
                tokenizer.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True,
                )
            )

    def _generate_batch(
        batch_messages: list[list[dict[str, str]]],
        attempt: int,
    ) -> list[GenerationResult]:
        prompts = [_apply_template(msgs) for msgs in batch_messages]
        temp = 0.25 if attempt == 0 else min(0.55, 0.25 + 0.15 * attempt)
        sampling_params = SamplingParams(
            temperature=temp,
            top_p=0.9,
            max_tokens=max_output_tokens,
            **structured_kwargs,
        )
        outputs = llm.generate(prompts, sampling_params)
        results: list[GenerationResult] = []
        for out in outputs:
            first = out.outputs[0]
            results.append(
                GenerationResult(
                    text=first.text,
                    finish_reason=getattr(first, "finish_reason", None),
                )
            )
        return results

    return _generate_batch


# ---------------------------------------------------------------------------
# Dry-Run Diagnostics & CLI
# ---------------------------------------------------------------------------


def _percentiles(values: list[int]) -> dict[str, float | int]:
    if not values:
        return {}
    s = sorted(values)
    n = len(s)

    def _pct(p: float) -> int:
        return s[min(n - 1, int(round(p * (n - 1))))]

    return {
        "min": s[0],
        "p25": _pct(0.25),
        "median": _pct(0.50),
        "p75": _pct(0.75),
        "p90": _pct(0.90),
        "p95": _pct(0.95),
        "p99": _pct(0.99),
        "max": s[-1],
        "mean": round(sum(s) / n, 1),
    }


def _est_token_percentiles(char_pcts: dict[str, float | int]) -> dict[str, float]:
    return {k: round(float(v) / 4.0, 1) for k, v in char_pcts.items()}


def _pick_sample_records(
    records: list[dict[str, Any]],
) -> list[tuple[str, dict[str, Any]]]:
    """Pick up to 3 illustrative records: simple, branching, and wf-00001."""
    chosen: list[tuple[str, dict[str, Any]]] = []
    used_ids: set[str] = set()
    by_id = {r["id"]: r for r in records}

    for rec in records:
        wf = rec["workflow"]
        if 3 <= len(wf["nodes"]) <= 5 and not graph_metrics(wf)["branching"]:
            chosen.append(("Simple workflow", rec))
            used_ids.add(rec["id"])
            break

    for rec in records:
        if rec["id"] in used_ids:
            continue
        wf = rec["workflow"]
        shorts = {_clean_node_type(n["type"]) for n in wf["nodes"]}
        if 8 <= len(wf["nodes"]) <= 15 and "if" in shorts and "switch" in shorts:
            chosen.append(("Branching workflow", rec))
            used_ids.add(rec["id"])
            break
    else:
        for rec in records:
            if rec["id"] in used_ids:
                continue
            if graph_metrics(rec["workflow"])["branching"]:
                chosen.append(("Branching workflow", rec))
                used_ids.add(rec["id"])
                break

    if "wf-00001" in by_id and "wf-00001" not in used_ids:
        chosen.append(("AI onboarding workflow (wf-00001)", by_id["wf-00001"]))
        used_ids.add("wf-00001")

    for rec in records:
        if len(chosen) >= 3:
            break
        if rec["id"] not in used_ids:
            chosen.append((f"Sample ({rec['id']})", rec))
            used_ids.add(rec["id"])

    return chosen[:3]


def _format_bucket_table(report: dict[str, Any]) -> str:
    lines = [
        f"Stratified Pilot Selection (n={report['selected']}, "
        f"unique_ids={report['unique_ids']}, seed={report['seed']}, "
        f"pinned={report['pinned_included']}):",
        f"{'Bucket':24s} | {'Pilot':>11s} | {'Population':>14s}",
        "-" * 56,
    ]
    for name, stats in report["buckets"].items():
        lines.append(
            f"{name:24s} | {stats['selected']:4d} ({stats['selected_pct']:4.1f}%) | "
            f"{stats['population']:5d} ({stats['population_pct']:4.1f}%)"
        )
    return "\n".join(lines)


def run_dry_run(
    records: list[dict[str, Any]],
    *,
    malformed_lines: int = 0,
    stratified_report: dict[str, Any] | None = None,
    show_ids: list[str] | None = None,
    all_records_by_id: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """CPU-only dry run: build digests and prompts, print stats and sample prompts."""
    t0 = time.perf_counter()
    digest_chars: list[int] = []
    user_chars: list[int] = []
    total_chars: list[int] = []
    expected_openers: Counter[str] = Counter()
    over_cap = 0

    for rec in records:
        digest = build_workflow_digest(rec["workflow"])
        if len(digest) > MAX_DIGEST_CHARS:
            over_cap += 1
        fam, _ = assign_opener_family(rec["id"], rec["workflow"])
        expected_openers[fam] += 1
        msgs = build_generation_messages(rec)
        u_len = len(msgs[1]["content"])
        s_len = len(msgs[0]["content"])
        digest_chars.append(len(digest))
        user_chars.append(u_len)
        total_chars.append(s_len + u_len)

    elapsed = round(time.perf_counter() - t0, 2)
    d_pct = _percentiles(digest_chars)
    u_pct = _percentiles(user_chars)
    t_pct = _percentiles(total_chars)

    summary: dict[str, Any] = {
        "records_processed": len(records),
        "unique_ids": len({r["id"] for r in records}),
        "malformed_input_lines_skipped": malformed_lines,
        "digests_over_1800_cap": over_cap,
        "runtime_seconds": elapsed,
        "system_prompt_chars": len(SYSTEM_PROMPT),
        "system_prompt_est_tokens_chars_div_4": round(len(SYSTEM_PROMPT) / 4.0, 1),
        "digest_chars": d_pct,
        "digest_est_tokens_chars_div_4": _est_token_percentiles(d_pct),
        "user_prompt_chars": u_pct,
        "user_prompt_est_tokens_chars_div_4": _est_token_percentiles(u_pct),
        "total_prompt_chars": t_pct,
        "total_prompt_est_tokens_chars_div_4": _est_token_percentiles(t_pct),
        "expected_opener_distribution": _distribution_dict(
            expected_openers, len(records)
        ),
    }

    if stratified_report is not None:
        print(_format_bucket_table(stratified_report))
        print()

    print("=== Dry-Run Summary (token counts are estimates: chars / 4) ===")
    print(json.dumps(summary, indent=2))

    if show_ids:
        lookup = all_records_by_id or {r["id"]: r for r in records}
        print("\n=== Static System Prompt (shown once) ===")
        print(SYSTEM_PROMPT)
        print(f"\n=== Detailed Inspection for {len(show_ids)} Requested IDs ===")
        for rid in show_ids:
            rec = lookup.get(rid)
            if rec is None:
                print(f"\n--- [{rid}] NOT FOUND IN INPUT ---")
                continue
            ov_ctx = _format_overview_context(rec.get("overview"))
            fam, instr = assign_opener_family(rec["id"], rec["workflow"])
            digest = build_workflow_digest(rec["workflow"])
            msgs = build_generation_messages(rec)
            print(f"\n==================== {rid} ====================")
            print(f"Assigned opener family: {fam} ({instr})")
            print(f"Digest length: {len(digest)} chars")
            print("\n[Overview Context]")
            print(ov_ctx)
            print("\n[Graph Digest]")
            print(digest)
            print("\n[Full User Prompt]")
            print(msgs[1]["content"])
    else:
        samples = _pick_sample_records(records)
        print("\n=== 3 Rendered User Prompts ===")
        for label, rec in samples:
            msgs = build_generation_messages(rec)
            print(f"\n--- {label} [{rec['id']}] ---")
            print(msgs[1]["content"])

    return summary


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build graph-grounded dual-granularity NL-workflow pairs (v2)."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/processed/phase1/clean_workflows.jsonl"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT_PATH,
    )
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--stratified", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--ids-file", type=Path, default=None)
    parser.add_argument(
        "--pin-ids",
        type=str,
        default=None,
        help="Comma-separated workflow IDs to pin in --stratified selection.",
    )
    parser.add_argument(
        "--show-ids",
        type=str,
        default=None,
        help="Comma-separated workflow IDs to inspect in detail during --dry-run.",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--chunk-size", type=int, default=250)
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--max-model-len", type=int, default=4096)
    parser.add_argument("--max-output-tokens", type=int, default=512)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.90)
    parser.add_argument("--quantization", type=str, default=None)
    parser.add_argument("--tensor-parallel-size", type=int, default=1)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    all_records, malformed = load_clean_workflows(args.input)
    all_by_id = {r["id"]: r for r in all_records}
    records = all_records

    if args.ids_file is not None:
        wanted = load_ids_file(args.ids_file)
        records = [all_by_id[rid] for rid in wanted if rid in all_by_id]
        missing = [rid for rid in wanted if rid not in all_by_id]
        if missing:
            print(
                f"[warn] {len(missing)} IDs from {args.ids_file} not found in input",
                file=sys.stderr,
            )

    pinned_ids = (
        tuple(_parse_id_list(args.pin_ids))
        if args.pin_ids is not None
        else PINNED_PILOT_IDS
    )
    show_ids = _parse_id_list(args.show_ids)

    stratified_report: dict[str, Any] | None = None
    if args.stratified:
        limit = args.limit if args.limit is not None else len(records)
        records, stratified_report = select_stratified_records(
            records,
            limit,
            seed=args.seed,
            pinned_ids=pinned_ids,
        )
    elif args.limit is not None:
        records = records[: max(args.limit, 0)]

    if args.dry_run:
        run_dry_run(
            records,
            malformed_lines=malformed,
            stratified_report=stratified_report,
            show_ids=show_ids or None,
            all_records_by_id=all_by_id,
        )
        return 0

    _guard_output_path(args.output, args.input)
    if stratified_report is not None:
        print(_format_bucket_table(stratified_report))

    sampling_cfg = {
        "max_model_len": args.max_model_len,
        "max_output_tokens": args.max_output_tokens,
        "temperature_schedule": "0.25 + 0.15 * attempt (cap 0.55)",
        "top_p": 0.9,
        "chunk_size": args.chunk_size,
        "max_retries": args.max_retries,
        "gpu_memory_utilization": args.gpu_memory_utilization,
        "quantization": args.quantization,
        "tensor_parallel_size": args.tensor_parallel_size,
    }
    generate_fn = create_vllm_generator(
        model=args.model,
        max_model_len=args.max_model_len,
        max_output_tokens=args.max_output_tokens,
        gpu_memory_utilization=args.gpu_memory_utilization,
        quantization=args.quantization,
        tensor_parallel_size=args.tensor_parallel_size,
    )
    stats = process_records(
        records,
        generate_fn,
        output_path=args.output,
        model_name=args.model,
        chunk_size=args.chunk_size,
        max_retries=args.max_retries,
        input_path=args.input,
        sampling_config=sampling_cfg,
    )
    print(json.dumps(stats, sort_keys=True))
    return 0


def is_valid_coverage(val: Any) -> bool:
    """Return True if val is a finite number in [0.0, 1.0]."""
    return (
        type(val) in (int, float)
        and math.isfinite(float(val))
        and 0.0 <= float(val) <= 1.0
    )


if __name__ == "__main__":
    raise SystemExit(main())
