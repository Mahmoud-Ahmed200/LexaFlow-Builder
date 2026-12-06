"""Step 3: Graph-grounded dual-granularity NL-workflow pair construction."""

from __future__ import annotations

import argparse
import csv
import inspect
import json
import random
import re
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

Return strictly valid JSON matching this schema with no markdown fences, extra keys, \
or commentary:
{"concise_request": "<string>", "detailed_request": "<string>"}

Target lengths:
- concise_request: 12-35 words in one natural sentence stating the trigger, primary \
tools or services, and core goal.
- detailed_request: 40-150 words giving a complete natural user request that covers \
the trigger(s), tools/services, key transformations, conditions/branches, loops, AI \
models/tools/memory, error handling if present, and final outcomes.

Writing rules:
1. Write as a real user requesting an automation (e.g., "Every Monday, pull...", \
"When a new row is added...", "Set up an automation that...", "Build a flow to..."). \
Vary openings naturally.
2. Never use documentation voice ("This workflow...", "The workflow is designed \
to...") and never include assistant chatter ("Sure!", "Here is...").
3. Treat the Graph Digest as ground truth. Use the Overview for domain context and \
business intent, but whenever the Overview contradicts the Graph Digest or omits \
triggers, services, branches, loops, AI attachments, or error handling, follow the \
Graph Digest.
4. Be conservative: do not invent hidden business rules. If a custom script or generic \
HTTP call is opaque and not explained by the Overview, describe only what is \
observable from the Graph Digest and Overview.
5. Never leak internal platform names or technical artifacts: do not mention n8n, \
raw node types (n8n-nodes-base.*, chainLlm, lmChat*, noOp, Set node, splitInBatches, \
typeVersion), __REQUIRES_CONFIGURATION__, credential IDs, or raw JSON schema fields. \
Do not mention inert placeholder or boilerplate nodes (such as noOp completion \
markers or a disconnected Start node). Refer to integrations and AI providers by \
their natural names (e.g., Google Sheets, Gmail, Slack, Gemini, OpenAI, Claude).\
"""

# ---------------------------------------------------------------------------
# Node Classification, AI Ports, and Service Synonyms
# ---------------------------------------------------------------------------

INTERACTIVE_TRIGGERS = frozenset({"chatTrigger", "formTrigger", "mcpTrigger"})
MANUAL_TRIGGERS = frozenset(
    {"manualTrigger", "start", "executeWorkflowTrigger", "evaluationTrigger"}
)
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

# Explicit short-name -> canonical service family overrides.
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

_BRANCHING_CUE_RE = re.compile(
    r"\b(?:if|when|whether|depending|based on|otherwise|else|route|routes|routing|"
    r"branch|branches|branching|classify|classifying|categorize|category|categories|"
    r"condition|conditions|conditional|only if|unless|filter|filters|filtering|"
    r"check|checks|checking|match|matches|matching|in case|different paths|"
    r"separate paths|triage)\b",
    re.I,
)

_DOC_VOICE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("documentation_voice('this workflow')", re.compile(r"\bthis workflow\b", re.I)),
    ("documentation_voice('the workflow')", re.compile(r"\bthe workflow\b", re.I)),
)

_CHATTER_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("assistant_chatter('here is')", re.compile(r"\bhere(?:\s+is|'s)\b", re.I)),
    ("assistant_chatter('sure,')", re.compile(r"(?:^|\b)sure,", re.I)),
    ("assistant_chatter('certainly,')", re.compile(r"(?:^|\b)certainly,", re.I)),
    ("assistant_chatter('of course,')", re.compile(r"(?:^|\b)of course,", re.I)),
)

_LEAKAGE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("markdown_fence", re.compile(r"```")),
    ("redaction_marker", re.compile(re.escape(REDACTED_MARKER))),
    ("n8n_node_prefix", re.compile(r"n8n-nodes-|@n8n/", re.I)),
    ("leaked_typeVersion", re.compile(r"\btypeVersion\b")),
    ("leaked_chainLlm", re.compile(r"\bchainLlm\b", re.I)),
    ("leaked_lmChat", re.compile(r"\blmChat[A-Za-z0-9_]*\b")),
    ("leaked_noOp", re.compile(r"\bnoOp\b")),
    ("leaked_splitInBatches", re.compile(r"\bsplitInBatches\b")),
    (
        "leaked_internal_node_phrase",
        re.compile(r"\b(?:set|code|if|switch|merge|noop)\s+node\b", re.I),
    ),
    (
        "leaked_internal_node_type",
        re.compile(
            r"\b(?:httpRequest|respondToWebhook|outputParserStructured|"
            r"memoryBufferWindow|scheduleTrigger|manualTrigger|errorTrigger|"
            r"googleSheetsTrigger|gmailTrigger|formTrigger|chatTrigger|"
            r"executeWorkflowTrigger)\b"
        ),
    ),
)

_UUID_OR_OPAQUE_RE = re.compile(
    r"^(?:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|"
    r"[A-Za-z0-9_-]{24,})$",
    re.I,
)
_BASE64_HINT_RE = re.compile(r"data:[^;]+;base64,|[A-Za-z0-9+/]{48,}={0,2}")
_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.I | re.S)
_DAY_NAMES = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")


# ---------------------------------------------------------------------------
# Component A: Graph-First Deterministic Digest
# ---------------------------------------------------------------------------


def _clean_node_type(node_type: str) -> str:
    """Strip n8n package prefixes to produce a clean, readable node type name."""
    for prefix in ("n8n-nodes-base.", "@n8n/n8n-nodes-langchain."):
        if node_type.startswith(prefix):
            return node_type[len(prefix) :]
    return node_type.rsplit(".", 1)[-1]


def _trigger_role(node_type: str) -> str | None:
    """Classify trigger nodes into error, interactive, manual, or event roles."""
    short = _clean_node_type(node_type)
    if short == ERROR_TRIGGER:
        return "error"
    if short in INTERACTIVE_TRIGGERS:
        return "interactive"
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
    cut = text[: max_len - 3].rstrip()
    return cut + "..."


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
        if 1 <= len(text) <= 44 and "\n" not in text:
            return text
    return None


def _extract_schedule_hint(params: dict[str, Any]) -> str | None:
    rule = params.get("rule")
    if isinstance(rule, dict):
        intervals = rule.get("interval")
        if isinstance(intervals, list) and intervals and isinstance(intervals[0], dict):
            item = intervals[0]
            field = str(item.get("field") or "").strip()
            if field == "cronExpression":
                expr = _safe_scalar(item.get("expression"), max_len=28)
                return f"cron={expr}" if expr else "cron"
            parts: list[str] = []
            if field:
                qty = item.get(f"{field}Interval")
                parts.append(f"every {qty} {field}" if qty else f"every {field}")
            days = item.get("triggerAtDay")
            if isinstance(days, list) and days:
                day_labels = [
                    _DAY_NAMES[d] for d in days if isinstance(d, int) and 0 <= d < 7
                ]
                if day_labels:
                    parts.append("/".join(day_labels[:3]))
            hour = item.get("triggerAtHour")
            minute = item.get("triggerAtMinute")
            if isinstance(hour, int):
                mins = minute if isinstance(minute, int) else 0
                parts.append(f"{hour:02d}:{mins:02d}")
            if parts:
                return " ".join(parts)
    poll = params.get("pollTimes")
    if isinstance(poll, dict):
        items = poll.get("item")
        if isinstance(items, list) and items and isinstance(items[0], dict):
            mode = _safe_scalar(items[0].get("mode"), max_len=24)
            if mode:
                return mode
    return None


def _clean_expr_lhs(val: Any) -> str:
    if not isinstance(val, str):
        return str(val)[:20]
    text = re.sub(r"\s+", " ", val).strip()
    if REDACTED_MARKER in text:
        return "value"
    # Extract readable trailing field name from expressions like ={{ $json.foo.bar }}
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
    # Strip any trailing dynamic query/path before parsing hostname.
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

    # Semantic hints
    model = _extract_model_name(params)
    if model:
        hints.append(model)
    if params.get("jsonOutput") is True:
        hints.append("jsonOutput")

    if short == "if":
        cond = _extract_condition_summary(params.get("conditions"))
        if cond:
            hints.append(cond)
    elif short in {"scheduleTrigger", "cron"} or short.lower().endswith("trigger"):
        if short == "gmailTrigger":
            filters = params.get("filters")
            if isinstance(filters, dict):
                rs = _safe_scalar(filters.get("readStatus"), max_len=16)
                if rs:
                    hints.append(rs)
        sched = _extract_schedule_hint(params)
        if sched:
            hints.append(sched)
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


def _format_node_spec(node: dict[str, Any], *, include_name: bool = True) -> str:
    short = _clean_node_type(node["type"])
    op, hints = _extract_node_op_and_hints(node)
    type_part = f"{short} [{op}]" if op else short
    inner = ", ".join([type_part, *hints])
    disabled = " (disabled)" if node.get("disabled") is True else ""
    if not include_name:
        return f"({inner}){disabled}"
    name = _truncate_text(node["name"], 56)
    return f"{name} ({inner}){disabled}"


@dataclass
class _GraphStructure:
    nodes_by_name: dict[str, dict[str, Any]]
    topo_order: list[str]
    main_out: dict[str, list[tuple[int, list[str]]]]
    main_in: dict[str, list[tuple[str, int]]]
    error_out: dict[str, list[str]]
    ai_attachments: dict[str, list[tuple[str, str]]]
    ai_only_nodes: set[str]
    disconnected_nodes: set[str]
    primary_triggers: list[str]
    error_triggers: list[str]
    other_roots: list[str]
    back_edges: set[tuple[str, str]]
    split_loop_slots: dict[str, int]
    merge_nodes: set[str]
    branch_nodes: set[str]


def _analyze_graph(workflow: dict[str, Any]) -> _GraphStructure:
    nodes = workflow.get("nodes", [])
    nodes_by_name = {n["name"]: n for n in nodes}
    topo_order = [n["name"] for n in nodes]
    conns = workflow.get("connections") or {}

    main_out: dict[str, list[tuple[int, list[str]]]] = defaultdict(list)
    main_in: dict[str, list[tuple[str, int]]] = defaultdict(list)
    error_out: dict[str, list[str]] = defaultdict(list)
    ai_attachments: dict[str, list[tuple[str, str]]] = defaultdict(list)
    ai_outgoing: set[str] = set()
    main_or_error_touch: set[str] = set()

    for src, ports in conns.items():
        if src not in nodes_by_name or not isinstance(ports, dict):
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
                            dst = edge.get("node")
                            if dst in nodes_by_name and dst not in targets:
                                targets.append(dst)
                                main_in[dst].append((src, slot_idx))
                                main_or_error_touch.add(src)
                                main_or_error_touch.add(dst)
                    slot_list.append((slot_idx, targets))
                if any(t for _, t in slot_list):
                    main_out[src] = slot_list
            elif port == "error":
                targets = []
                for bucket in outputs:
                    if isinstance(bucket, list):
                        for edge in bucket:
                            dst = edge.get("node")
                            if dst in nodes_by_name and dst not in targets:
                                targets.append(dst)
                                main_or_error_touch.add(src)
                                main_or_error_touch.add(dst)
                if targets:
                    error_out[src] = targets
            elif port.startswith("ai_"):
                role = AI_PORT_LABELS.get(port, port[3:])
                for bucket in outputs:
                    if isinstance(bucket, list):
                        for edge in bucket:
                            dst = edge.get("node")
                            if dst in nodes_by_name:
                                pair = (role, src)
                                if pair not in ai_attachments[dst]:
                                    ai_attachments[dst].append(pair)
                                ai_outgoing.add(src)

    # AI-only nodes attach only via ai_* ports and are never on main/error execution.
    ai_only_nodes = {n for n in ai_outgoing if n not in main_or_error_touch}
    connected_any = main_or_error_touch | ai_outgoing | set(ai_attachments.keys())

    disconnected_nodes: set[str] = set()
    if len(topo_order) > 1:
        for name in topo_order:
            if name not in connected_any:
                disconnected_nodes.add(name)

    primary_triggers: list[str] = []
    error_triggers: list[str] = []
    for name in topo_order:
        if name in ai_only_nodes or name in disconnected_nodes:
            continue
        role = _trigger_role(nodes_by_name[name]["type"])
        if role == "error":
            error_triggers.append(name)
        elif role is not None:
            primary_triggers.append(name)

    # Compute reachability from triggers to find non-trigger roots / cycle entries.
    def _reachable(starts: list[str]) -> set[str]:
        seen: set[str] = set()
        queue = deque(starts)
        while queue:
            cur = queue.popleft()
            if cur in seen:
                continue
            seen.add(cur)
            for _, targets in main_out.get(cur, []):
                for dst in targets:
                    if dst not in seen:
                        queue.append(dst)
            for dst in error_out.get(cur, []):
                if dst not in seen:
                    queue.append(dst)
        return seen

    covered = _reachable(primary_triggers + error_triggers)
    other_roots: list[str] = []
    active_non_ai = [
        n for n in topo_order if n not in ai_only_nodes and n not in disconnected_nodes
    ]
    for name in active_non_ai:
        if name not in covered and not main_in.get(name):
            other_roots.append(name)
            covered |= _reachable([name])
    for name in active_non_ai:
        if name not in covered:
            other_roots.append(name)
            covered |= _reachable([name])

    # Identify cycle back-edges via deterministic DFS from roots.
    back_edges: set[tuple[str, str]] = set()
    state: dict[str, int] = {}  # 1 = visiting, 2 = done

    def _dfs(u: str) -> None:
        state[u] = 1
        for _, targets in main_out.get(u, []):
            for v in targets:
                if state.get(v) == 1:
                    back_edges.add((u, v))
                elif v not in state:
                    _dfs(v)
        state[u] = 2

    for root in primary_triggers + other_roots + error_triggers:
        if root not in state:
            _dfs(root)

    # Detect which splitInBatches output slot loops back to itself.
    split_loop_slots: dict[str, int] = {}
    for name in active_non_ai:
        if _clean_node_type(nodes_by_name[name]["type"]) != "splitInBatches":
            continue
        for slot_idx, targets in main_out.get(name, []):
            if not targets:
                continue
            # Check if `name` is reachable from `targets` via main edges.
            seen: set[str] = set()
            q = deque(targets)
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
        for name in active_non_ai
        if len({src for src, _ in main_in.get(name, [])}) > 1
        or _clean_node_type(nodes_by_name[name]["type"]) == "merge"
    }
    branch_nodes: set[str] = set()
    for name in active_non_ai:
        short = _clean_node_type(nodes_by_name[name]["type"])
        slots = main_out.get(name, [])
        non_empty_slots = [t for _, t in slots if t]
        if (
            short in {"if", "switch"}
            or len(slots) > 1
            or len(non_empty_slots) > 1
            or any(len(t) > 1 for t in non_empty_slots)
        ):
            branch_nodes.add(name)

    return _GraphStructure(
        nodes_by_name=nodes_by_name,
        topo_order=topo_order,
        main_out=dict(main_out),
        main_in=dict(main_in),
        error_out=dict(error_out),
        ai_attachments=dict(ai_attachments),
        ai_only_nodes=ai_only_nodes,
        disconnected_nodes=disconnected_nodes,
        primary_triggers=primary_triggers,
        error_triggers=error_triggers,
        other_roots=other_roots,
        back_edges=back_edges,
        split_loop_slots=split_loop_slots,
        merge_nodes=merge_nodes,
        branch_nodes=branch_nodes,
    )


def _format_ai_tree(
    host: str,
    g: _GraphStructure,
    visited: set[str] | None = None,
) -> str:
    seen = set(visited or ()) | {host}
    items: list[str] = []
    for role, sub in g.ai_attachments.get(host, []):
        spec = _format_node_spec(g.nodes_by_name[sub])
        if sub in g.ai_attachments and sub not in seen:
            nested = _format_ai_tree(sub, g, seen)
            items.append(f"{role}: {spec} <- [{nested}]")
        else:
            items.append(f"{role}: {spec}")
    return ", ".join(items)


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

    def _lbl(name: str) -> str:
        return (
            _format_node_spec(g.nodes_by_name[name])
            if inline_specs
            else _truncate_text(name, 56)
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

    def _follow_linear(start: str) -> tuple[str, str]:
        """Follow a single-path chain starting at `start`; return (text, stop_node)."""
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
                    _format_chain(chain)
                    + f" -> {_truncate_text(nxt, 48)} (loop back)",
                    "",
                )
            if nxt in g.merge_nodes or nxt in expanded:
                if nxt not in expanded and nxt not in queued:
                    queue.append(nxt)
                    queued.add(nxt)
                return _format_chain(chain) + f" -> {_truncate_text(nxt, 48)}", ""
            expanded.add(cur)
            chain.append(nxt)
            cur = nxt
            if cur in expanded:
                break
        return _format_chain(chain), cur

    def _format_chain(chain: list[str]) -> str:
        if not collapse_middle or len(chain) <= 3:
            return " -> ".join(_lbl(n) for n in chain)
        out: list[str] = []
        i = 0
        while i < len(chain):
            if i > 0 and i < len(chain) - 1 and _is_collapsible(chain[i]):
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

    while queue:
        node = queue.popleft()
        if node in expanded:
            continue
        expanded.add(node)

        # Prefix merge note if this node receives multiple incoming main paths.
        in_sources = list(dict.fromkeys(src for src, _ in g.main_in.get(node, [])))
        merge_prefix = ""
        if node in g.merge_nodes and len(in_sources) > 1:
            srcs_txt = ", ".join(_truncate_text(s, 30) for s in in_sources[:4])
            if len(in_sources) > 4:
                srcs_txt += f", +{len(in_sources) - 4}"
            merge_prefix = f" (merge <- {srcs_txt})"

        slots = g.main_out.get(node, [])
        err_targets = g.error_out.get(node, [])

        # Case 1: Single output slot with single target (linear start).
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
                err_txt = ", ".join(_truncate_text(t, 44) for t in err_targets)
                lines.append(f"- {_truncate_text(node, 48)} [on error] -> {err_txt}")
                for t in err_targets:
                    if t not in expanded and t not in queued:
                        queue.append(t)
                        queued.add(t)
            continue

        # Case 2: Multi-slot branch (`If`, `Switch`, `splitInBatches`, or fan-out).
        short = _clean_node_type(g.nodes_by_name[node]["type"])
        if len(slots) > 1 or short in {"if", "switch"}:
            # Ensure If shows both true(0) and false(1) slots explicitly.
            slot_map = {idx: targets for idx, targets in slots}
            max_slot = max(slot_map, default=-1)
            if short == "if":
                max_slot = max(max_slot, 1)
            branch_parts: list[str] = []
            for slot_idx in range(max_slot + 1):
                targets = slot_map.get(slot_idx, [])
                slbl = _slot_label(node, slot_idx, g)
                if not targets:
                    if short == "if":
                        branch_parts.append(f"[{slbl}]: (none)")
                    continue
                if len(targets) == 1:
                    dst = targets[0]
                    if (node, dst) in g.back_edges:
                        branch_parts.append(
                            f"[{slbl}] -> {_truncate_text(dst, 48)} (loop back)"
                        )
                    elif dst in g.merge_nodes or dst in expanded:
                        branch_parts.append(f"[{slbl}] -> {_truncate_text(dst, 48)}")
                        if dst not in expanded and dst not in queued:
                            queue.append(dst)
                            queued.add(dst)
                    else:
                        sub_txt, stop = _follow_linear(dst)
                        branch_parts.append(f"[{slbl}] -> {sub_txt}")
                        if stop and (
                            stop in g.branch_nodes or stop in g.error_out
                        ):
                            if stop not in expanded and stop not in queued:
                                queue.append(stop)
                                queued.add(stop)
                else:
                    t_list = ", ".join(
                        (
                            f"{_truncate_text(d, 40)} (loop back)"
                            if (node, d) in g.back_edges
                            else _truncate_text(d, 40)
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
                    f"{_truncate_text(d, 40)} (loop back)"
                    if (node, d) in g.back_edges
                    else _truncate_text(d, 40)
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
            # Terminal sink or single isolated root.
            if node in roots or merge_prefix:
                lines.append(f"- {_lbl(node)}{merge_prefix}")

        if err_targets:
            err_txt = ", ".join(_truncate_text(t, 44) for t in err_targets)
            lines.append(f"- {_truncate_text(node, 48)} [on error] -> {err_txt}")
            for t in err_targets:
                if t not in expanded and t not in queued:
                    queue.append(t)
                    queued.add(t)

    return lines


def _summary_header(g: _GraphStructure) -> str:
    parts = [f"{len(g.topo_order)} nodes"]
    trig_counts: Counter[str] = Counter()
    for name in g.primary_triggers + g.error_triggers:
        role = _trigger_role(g.nodes_by_name[name]["type"])
        if role:
            trig_counts[role] += 1
    if trig_counts:
        t_txt = ", ".join(
            f"{trig_counts[r]} {r}"
            for r in ("event", "interactive", "manual", "error")
            if trig_counts[r]
        )
        parts.append(f"triggers: {t_txt}")
    if g.branch_nodes:
        parts.append(f"branches: {len(g.branch_nodes)}")
    if g.merge_nodes:
        parts.append(f"merges: {len(g.merge_nodes)}")
    if g.back_edges or g.split_loop_slots:
        loops = max(len(g.back_edges), len(g.split_loop_slots))
        parts.append(f"loops: {loops}")
    if g.ai_only_nodes:
        parts.append(f"ai-subnodes: {len(g.ai_only_nodes)}")
    disabled_cnt = sum(
        n.get("disabled") is True for n in g.nodes_by_name.values()
    )
    if disabled_cnt:
        parts.append(f"disabled: {disabled_cnt}")
    if g.disconnected_nodes:
        parts.append(f"disconnected: {len(g.disconnected_nodes)}")
    return "Summary: " + " | ".join(parts)


def _render_full_digest(g: _GraphStructure) -> str:
    sections: list[str] = [_summary_header(g)]

    # Exclude error-only nodes so the main Nodes section stays focused.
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
        n
        for n in g.topo_order
        if n not in g.ai_only_nodes
        and n not in g.disconnected_nodes
        and n not in error_only
    ]
    if main_nodes:
        sections.append("Nodes:")
        sections.extend(
            f"- {_format_node_spec(g.nodes_by_name[n])}" for n in main_nodes
        )

    main_roots = g.primary_triggers + g.other_roots
    if main_roots:
        role_tags = list(
            dict.fromkeys(
                r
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
            sections.append(
                f"- {_truncate_text(host, 48)} <- {_format_ai_tree(host, g)}"
            )

    if g.error_triggers:
        sections.append("Error Flow (error trigger):")
        sections.extend(_build_flow_lines(g.error_triggers, g, inline_specs=True))

    if g.disconnected_nodes:
        sections.append("Disconnected:")
        for name in g.topo_order:
            if name in g.disconnected_nodes:
                sections.append(f"- {_format_node_spec(g.nodes_by_name[name])}")

    return "\n".join(sections)


def _render_compressed_digest(g: _GraphStructure) -> str:
    """Tier 1: inline specs in Flow, collapse repetitive generic middle chains."""
    sections: list[str] = [_summary_header(g)]

    # Preserve first occurrence of each distinct non-generic service type.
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
                r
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
            sections.append(
                f"- {_truncate_text(host, 44)} <- {_format_ai_tree(host, g)}"
            )

    if g.error_triggers:
        sections.append("Error Flow (error trigger):")
        sections.extend(_build_flow_lines(g.error_triggers, g, inline_specs=True))

    if g.disconnected_nodes:
        disc = [n for n in g.topo_order if n in g.disconnected_nodes]
        preview = ", ".join(_format_node_spec(g.nodes_by_name[n]) for n in disc[:4])
        extra = f" (+{len(disc) - 4} more)" if len(disc) > 4 else ""
        sections.append(f"Disconnected: {preview}{extra}")

    return "\n".join(sections)


def _render_skeleton_digest(g: _GraphStructure) -> str:
    """Tier 2: high-signal structural skeleton for giant workflows (<= 1,800 chars)."""
    lines: list[str] = [_summary_header(g)]

    # 1. Triggers (event, interactive, manual, error).
    trig_lines: list[str] = []
    for name in g.primary_triggers + g.error_triggers:
        role = _trigger_role(g.nodes_by_name[name]["type"]) or "event"
        trig_lines.append(f"- [{role}] {_format_node_spec(g.nodes_by_name[name])}")
    if trig_lines:
        lines.append("Triggers:")
        lines.extend(trig_lines[:6])
        if len(trig_lines) > 6:
            lines.append(f"- (+{len(trig_lines) - 6} more triggers)")

    # 2. Deduplicated Services & Operations (non-generic services prioritized first).
    type_counts: Counter[str] = Counter()
    type_ops: dict[str, list[str]] = defaultdict(list)
    type_hosts: dict[str, list[str]] = defaultdict(list)
    for name in g.topo_order:
        if name in g.disconnected_nodes:
            continue
        node = g.nodes_by_name[name]
        short = _clean_node_type(node["type"])
        type_counts[short] += 1
        op, hints = _extract_node_op_and_hints(node)
        if op and op not in type_ops[short] and len(type_ops[short]) < 4:
            type_ops[short].append(op)
        if short in {"httpRequest", "httpRequestTool"}:
            for h in hints:
                if (
                    "." in h
                    and h not in type_hosts[short]
                    and len(type_hosts[short]) < 4
                ):
                    type_hosts[short].append(h)

    service_types = [
        t for t in type_counts if t not in GENERIC_STRUCTURAL_TYPES
    ]
    service_types.sort(key=lambda t: (-type_counts[t], t))
    plumbing_types = [
        t
        for t in type_counts
        if t in GENERIC_STRUCTURAL_TYPES
        and _trigger_role(f"n8n-nodes-base.{t}") is None
    ]
    plumbing_types.sort(key=lambda t: (-type_counts[t], t))

    def _fmt_type(t: str) -> str:
        ops = type_ops.get(t)
        hosts = type_hosts.get(t)
        detail_parts = []
        if ops:
            detail_parts.append("/".join(ops[:3]))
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

    # 3. AI Attachments (models, tools, memory, vector stores).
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
        for host in ai_hosts[:5]:
            lines.append(
                f"- {_truncate_text(host, 36)} <- "
                f"{_truncate_text(_format_ai_tree(host, g), 140)}"
            )
        if len(ai_hosts) > 5:
            lines.append(f"- (+{len(ai_hosts) - 5} more AI host nodes)")

    # 4. Topology Highlights (branches, loops, merges, error handling).
    topo_notes: list[str] = []
    if_switch = [
        n
        for n in g.topo_order
        if n in g.branch_nodes
        and _clean_node_type(g.nodes_by_name[n]["type"]) in {"if", "switch"}
    ]
    for bnode in if_switch[:4]:
        spec = _format_node_spec(g.nodes_by_name[bnode])
        slots = g.main_out.get(bnode, [])
        outs = [
            f"{_slot_label(bnode, idx, g)}->{_truncate_text(tgts[0], 22)}"
            for idx, tgts in slots
            if tgts
        ]
        topo_notes.append(f"Branch {spec}: {'; '.join(outs[:3])}")
    if len(if_switch) > 4:
        topo_notes.append(f"(+{len(if_switch) - 4} more If/Switch branches)")

    loops = [
        n
        for n in g.topo_order
        if _clean_node_type(g.nodes_by_name[n]["type"]) == "splitInBatches"
    ]
    if loops:
        loop_names = ", ".join(_truncate_text(n, 28) for n in loops[:4])
        extra = f" (+{len(loops) - 4})" if len(loops) > 4 else ""
        topo_notes.append(f"Batch loops ({len(loops)}): {loop_names}{extra}")
    elif g.back_edges:
        edges_txt = ", ".join(
            f"{_truncate_text(u, 22)}->{_truncate_text(v, 22)}"
            for u, v in sorted(g.back_edges)[:3]
        )
        topo_notes.append(f"Cycles ({len(g.back_edges)}): {edges_txt}")

    if g.merge_nodes:
        merges = [n for n in g.topo_order if n in g.merge_nodes]
        m_txt = ", ".join(_truncate_text(n, 26) for n in merges[:4])
        extra = f" (+{len(merges) - 4})" if len(merges) > 4 else ""
        topo_notes.append(f"Merges ({len(merges)}): {m_txt}{extra}")

    if g.error_triggers:
        err_flow = _build_flow_lines(g.error_triggers, g, inline_specs=True)
        if err_flow:
            topo_notes.append(f"Error flow: {err_flow[0].lstrip('- ')}")

    if topo_notes:
        lines.append("Topology Highlights:")
        lines.extend(f"- {note}" for note in topo_notes)

    # 5. Terminal Outputs (deduplicated non-noOp sinks).
    sinks = [
        n
        for n in g.topo_order
        if n not in g.ai_only_nodes
        and n not in g.disconnected_nodes
        and not g.main_out.get(n)
    ]
    real_sinks = [
        n for n in sinks if _clean_node_type(g.nodes_by_name[n]["type"]) != "noOp"
    ] or sinks
    if real_sinks:
        seen_sink_specs: list[str] = []
        for s in real_sinks:
            sp = _format_node_spec(g.nodes_by_name[s])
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
    """Build a graph-first deterministic digest strictly capped at 1,800 chars."""
    nodes = workflow.get("nodes") or []
    if not nodes:
        return "Summary: 0 nodes"

    g = _analyze_graph(workflow)
    tier0 = _render_full_digest(g)
    if len(tier0) <= MAX_DIGEST_CHARS:
        return tier0

    tier1 = _render_compressed_digest(g)
    if len(tier1) <= MAX_DIGEST_CHARS:
        return tier1

    return _render_skeleton_digest(g)


# ---------------------------------------------------------------------------
# Component B: Single-Call Structured Prompt
# ---------------------------------------------------------------------------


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

    # Allocate space cleanly so title, summary, blocks, and use cases fit <= max_chars.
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
    """Build static-system + graph-grounded user chat messages for one workflow."""
    overview_block = _format_overview_context(record.get("overview"))
    digest = build_workflow_digest(record["workflow"])
    user_content = f"{overview_block}\n\nGraph Digest:\n{digest}"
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
# Component C: Deterministic Quality Gate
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

    # Strip common role suffixes/prefixes to normalize community & standard variants.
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

    # Generic fallback for rarer third-party services (skip single/tiny tokens).
    words = _split_camel_words(stem)
    if len(words) < 3 or words in {"node", "custom", "api", "http", "data", "helper"}:
        return None
    syns_list = [words]
    compact = words.replace(" ", "")
    if compact != words:
        syns_list.append(compact)
    display = words.title()
    return f"svc:{compact}", display, tuple(syns_list)


def extract_expected_services(
    workflow: dict[str, Any],
) -> list[tuple[str, str, tuple[str, ...]]]:
    """Extract unique recognizable non-generic services from enabled nodes."""
    seen: set[str] = set()
    services: list[tuple[str, str, tuple[str, ...]]] = []
    for node in workflow.get("nodes", []):
        if node.get("disabled") is True:
            continue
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
) -> tuple[list[str], float]:
    """Deterministically validate an NL pair; return (errors, structural_coverage).

    Note: structural_coverage is a heuristic in [0.0, 1.0] measuring recognizable
    service + branching coverage in `detailed_request`, not semantic accuracy.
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

    # Word-count bounds (softly relaxed lower bound for 1-2 node workflows).
    n_nodes = len(workflow.get("nodes") or [])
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

    # Forbidden voice, assistant chatter, markdown fences, and n8n/redaction leakage.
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

    # Structural coverage heuristic evaluated primarily against detailed_request.
    expected_services = extract_expected_services(workflow)
    has_branching = any(
        _clean_node_type(n.get("type", "")) in {"if", "switch"}
        and n.get("disabled") is not True
        for n in (workflow.get("nodes") or [])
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

    # Never reject concise_request for omitting secondary branches/error handlers.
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
# Component D: Loading, Stratified Selection, vLLM Runner, and CLI
# ---------------------------------------------------------------------------


def load_clean_workflows(path: Path) -> tuple[list[dict[str, Any]], int]:
    """Load Phase 1 clean_workflows.jsonl, verifying unique non-empty IDs.

    Malformed JSON lines are skipped safely with a warning; duplicate or missing
    IDs on valid records raise ValueError to protect 1:1 workflow mapping.
    """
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

    # 1. Pin explicitly requested IDs first when present.
    for pid in pinned_ids:
        if pid in by_id and len(selected) < target:
            _add(by_id[pid])
            pinned_included.append(pid)

    # 2. Target quotas for mutually exclusive complexity tiers & overlapping floors.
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

    # 3. Greedy deficit filling: satisfy rarest unsatisfied feature floors first.
    while len(selected) < target:
        unsatisfied_feats = [
            b for b, floor in feature_floors.items() if sel_counts[b] < floor
        ]
        unsatisfied_tiers = {
            t for t, q in tier_targets.items() if sel_counts[t] < q
        }
        chosen: dict[str, Any] | None = None

        if unsatisfied_feats:
            # Pick the rarest unsatisfied feature bucket with available candidates.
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


def _load_completed_ids(output_path: Path) -> set[str]:
    completed: set[str] = set()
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
                completed.add(rec["id"])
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


def process_records(
    records: list[dict[str, Any]],
    generate_fn: GenerateBatchFn,
    *,
    output_path: Path,
    model_name: str,
    chunk_size: int = 250,
    max_retries: int = 2,
) -> dict[str, int]:
    """Run resumable chunked generation + validation + retry loop."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    failed_path = _failed_csv_path(output_path)

    completed_ids = _load_completed_ids(output_path)
    pending = [rec for rec in records if rec["id"] not in completed_ids]
    pending_ids = {rec["id"] for rec in pending}

    # Prune stale failures for IDs already in --output or about to be retried now.
    failed_by_id = _load_existing_failures(failed_path, completed_ids | pending_ids)
    _write_failures_csv(failed_path, failed_by_id)

    skipped = len(records) - len(pending)
    succeeded = 0
    failed = 0
    total_retries = 0

    with output_path.open("a", encoding="utf-8", newline="\n") as out_f:
        for start in range(0, len(pending), max(chunk_size, 1)):
            chunk = pending[start : start + max(chunk_size, 1)]
            # Track active items still needing generation: (record, retry_hint).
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
                            errors, coverage = validate_nl_pair(parsed, rec["workflow"])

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

            # Flush passing records and clean failure CSV after each chunk.
            for item in chunk_passed:
                out_f.write(_serialize_jsonl_line(item))
            out_f.flush()

            for frow in chunk_failed:
                failed_by_id[frow["id"]] = frow
            _write_failures_csv(failed_path, failed_by_id)

            succeeded += len(chunk_passed)
            failed += len(chunk_failed)

    return {
        "total_selected": len(records),
        "skipped_existing": skipped,
        "succeeded": succeeded,
        "failed": failed,
        "total_retries": total_retries,
    }


def _build_structured_decoding_kwargs(
    sampling_params_cls: Any,
    vllm_sampling_module: Any,
) -> dict[str, Any]:
    """Build vLLM version-compatible structured JSON decoding kwargs."""
    sig = inspect.signature(sampling_params_cls.__init__)
    params = sig.parameters

    structured_cls = getattr(vllm_sampling_module, "StructuredOutputsParams", None)
    if structured_cls is not None and "structured_outputs" in params:
        return {"structured_outputs": structured_cls(json=NL_PAIR_JSON_SCHEMA)}

    guided_cls = getattr(vllm_sampling_module, "GuidedDecodingParams", None)
    if guided_cls is not None and "guided_decoding" in params:
        return {"guided_decoding": guided_cls(json=NL_PAIR_JSON_SCHEMA)}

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

    # 1. Simple workflow (3-5 nodes, linear)
    for rec in records:
        wf = rec["workflow"]
        if 3 <= len(wf["nodes"]) <= 5 and not graph_metrics(wf)["branching"]:
            chosen.append(("Simple workflow", rec))
            used_ids.add(rec["id"])
            break

    # 2. Branching workflow (If + Switch preferred, readable 8-15 nodes)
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

    # 3. wf-00001 (AI onboarding agent)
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
) -> dict[str, Any]:
    """CPU-only dry run: build digests and prompts, print stats and 3 sample prompts."""
    t0 = time.perf_counter()
    digest_chars: list[int] = []
    user_chars: list[int] = []
    total_chars: list[int] = []
    over_cap = 0

    for rec in records:
        digest = build_workflow_digest(rec["workflow"])
        if len(digest) > MAX_DIGEST_CHARS:
            over_cap += 1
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
    }

    if stratified_report is not None:
        print(_format_bucket_table(stratified_report))
        print()

    print("=== Dry-Run Summary (token counts are estimates: chars / 4) ===")
    print(json.dumps(summary, indent=2))

    samples = _pick_sample_records(records)
    print("\n=== 3 Rendered User Prompts ===")
    for label, rec in samples:
        msgs = build_generation_messages(rec)
        print(f"\n--- {label} [{rec['id']}] ---")
        print(msgs[1]["content"])

    return summary


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build graph-grounded dual-granularity NL-workflow pairs."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/processed/phase1/clean_workflows.jsonl"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/phase2/nl_pairs.jsonl"),
    )
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--stratified", action="store_true")
    parser.add_argument("--seed", type=int, default=42)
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

    records, malformed = load_clean_workflows(args.input)
    stratified_report: dict[str, Any] | None = None
    if args.stratified:
        limit = args.limit if args.limit is not None else len(records)
        records, stratified_report = select_stratified_records(
            records,
            limit,
            seed=args.seed,
            pinned_ids=PINNED_PILOT_IDS,
        )
    elif args.limit is not None:
        records = records[: max(args.limit, 0)]

    if args.dry_run:
        run_dry_run(
            records,
            malformed_lines=malformed,
            stratified_report=stratified_report,
        )
        return 0

    if stratified_report is not None:
        print(_format_bucket_table(stratified_report))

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
    )
    print(json.dumps(stats, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
