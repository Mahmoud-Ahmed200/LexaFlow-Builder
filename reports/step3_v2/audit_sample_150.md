# LexaFlow Builder — Manual NL-Pair Audit Pack (150 Pairs)

- **Seed:** `42`
- **Total unique entries:** 150 (100 representative + 50 targeted)
- **Distinct `cluster_id`s covered:** 142

## Grading Summary Sheet (Representative 100)

| Complexity Tier | Sample Quota | Pop. Weight | Pass | Minor Issue | Fail | Tier Pass Rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| simple | 20 | 0.0740 | _TBD_ | _TBD_ | _TBD_ | _TBD_ |
| intermediate | 40 | 0.4881 | _TBD_ | _TBD_ | _TBD_ | _TBD_ |
| complex | 40 | 0.4379 | _TBD_ | _TBD_ | _TBD_ | _TBD_ |

- **Unweighted Pass Rate (100 rep):** `(pass_simple + pass_intermediate + pass_complex) / 100 = _TBD_`
- **Population-Weighted Pass Rate:** `0.0740 * rate_simple + 0.4881 * rate_intermediate + 0.4379 * rate_complex = _TBD_`

## Targeted Quota Coverage (50 Targeted)

| Targeted Bucket | Quota | Selected | Status |
| --- | ---: | ---: | --- |
| `regression_pinned` | 8 | 8 | OK |
| `multi_schedule` | 6 | 6 | OK |
| `loops` | 6 | 6 | OK |
| `branches` | 6 | 6 | OK |
| `error_handling` | 6 | 6 | OK |
| `large_40plus` | 6 | 6 | OK |
| `mcp_trigger` | 6 | 6 | OK |
| `low_coverage` | 6 | 6 | OK |

---

### #1 — `wf-04912` (representative / `tier:simple` | tier=`simple` | cluster=`c-00545` | cov=`0.0` | retries=`1`)

- **Nodes (filtered / raw):** 4 / 4
- **Active Triggers:** On form submission (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 4 nodes | triggers: 1 interactive
Nodes:
- On form submission (formTrigger)
- GST Insights (httpRequest [POST], gst-insights.p.rapidapi.com)
- Reformat (code)
- Google Docs (googleDocs [update])
Flow (interactive trigger):
- On form submission -> GST Insights -> Reformat -> Google Docs
```

- **concise_request:** Automatically generate GST reports by capturing GST/PAN numbers from a form, fetching data via GST Insights API, reformatting it, and updating a Google Document.
- **detailed_request:** Automatically fetch GST/PAN numbers from a user-submitted form, send them to the GST Insights API to retrieve company GST data, reformat the raw API response into a structured format using code, and update a Google Document with the reformatted GST information. The workflow should trigger on form submission and perform these steps in sequence without manual intervention.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #2 — `wf-09913` (representative / `tier:simple` | tier=`simple` | cluster=`c-09180` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 3 / 3
- **Active Triggers:** ProfitWell Tool MCP Server (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** `mcp_called_webhook`

**Filtered Graph Digest:**
```text
Summary: 3 nodes | triggers: 1 [mcp-server] | ai-subnodes: 2
Nodes:
- ProfitWell Tool MCP Server (mcpTrigger)
Flow ([mcp-server] trigger):
- ProfitWell Tool MCP Server
AI Attachments:
- ProfitWell Tool MCP Server <- tool: Get a metric (profitWellTool), tool: Get settings for your company (profitWellTool [company])
```

- **concise_request:** Create an automation that listens for MCP server requests and uses ProfitWell Tool to fetch company settings or metrics based on the request.
- **detailed_request:** Create an automation that listens for incoming MCP server requests on a dedicated webhook path and uses the ProfitWell Tool to fetch company settings or retrieve metric data based on the request. The workflow should handle two primary operations: one for fetching company settings and another for retrieving metrics with flexible parameters. When a request is received, the automation should determine which operation to perform and use the appropriate ProfitWell Tool function to get the required data. The automation should expose these operations through an MCP server for AI agents or clients to interact with ProfitWell Tool operations seamlessly.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #3 — `wf-08305` (representative / `tier:simple` | tier=`simple` | cluster=`c-07742` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** WooCommerce – New Product Created (wooCommerceTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 event
Nodes:
- WooCommerce – New Product Created (wooCommerceTrigger [product.created])
- Format Product Details (set)
- Notify Team on Slack (slack [post])
- Send Product Launch Email (gmail [send])
- Log Product in Google Sheets (googleSheets [append])
Flow (event trigger):
- WooCommerce – New Product Created -> Format Product Details -> Notify Team on Slack -> Send Product Launch Email -> Log Product in Google Sheets
```

- **concise_request:** When a new WooCommerce product is created, format its details and send notifications to Slack, Gmail, and log it in Google Sheets.
- **detailed_request:** When a new product is created in WooCommerce, extract and reshape the product's name, status, price, permalink, and images into a standardized format. Then, post a notification about the new product to a Slack channel, send a product launch email via Gmail, and append the product details to a Google Sheets document for record-keeping.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #4 — `wf-09208` (representative / `tier:simple` | tier=`simple` | cluster=`c-02504` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 4 / 4
- **Active Triggers:** Receive Data (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 4 nodes | triggers: 1 event
Nodes:
- Receive Data (webhook [POST], responseNode)
- Configure Field Mapping (set)
- Transform Records (code)
- Return Transformed Data (respondToWebhook, json)
Flow (event trigger):
- Receive Data -> Configure Field Mapping -> Transform Records -> Return Transformed Data
```

- **concise_request:** When a webhook arrives with POST data, configure field mapping, transform records into target data types, and return the structured JSON response.
- **detailed_request:** When a webhook arrives with a POST request containing either a records array or a single record, configure the field mapping according to a predefined scheme, transform the values into their target data types, validate required fields, and return the transformed records in a structured JSON response through the webhook. The workflow should process the incoming data, apply the field mapping configuration, execute the transformation logic, and send the final JSON response back to the requester without any additional steps or modifications.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #5 — `wf-08126` (representative / `tier:simple` | tier=`simple` | cluster=`c-05958` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** Daily Trigger (scheduleTrigger)
- **Raw Schedule(s):** Daily Trigger: daily
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 event | branches: 1
Nodes:
- Daily Trigger (scheduleTrigger, daily)
- RepoConfig (code)
- Fetch Github Repo Releases (httpRequest [GET], api.github.com)
- Wether Release is new (if, published_at.toDateTime after DateTime.ut...)
- Send Message (slack [post])
Flow (event trigger):
- Daily Trigger -> RepoConfig -> Fetch Github Repo Releases -> Wether Release is new
- Wether Release is new: [true] -> Send Message | [false]: (none)
```

- **concise_request:** Trigger a daily workflow to check public GitHub repositories for new releases and send Slack notifications if any are published within the last 24 hours.
- **detailed_request:** Set up an automation that runs daily to monitor a list of public GitHub repositories for new releases. The workflow should fetch the latest release information for each repository and check if it was published within the last 24 hours. If a new release is detected, send a message to a specified Slack channel. The workflow should include a daily trigger, a configuration step for repository details, an HTTP request to GitHub's API to retrieve release data, a conditional check to determine if the release is recent, and a Slack message post action for notifications.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #6 — `wf-05461` (representative / `tier:simple` | tier=`simple` | cluster=`c-00618` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 3 / 3
- **Active Triggers:** Webhook (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 3 nodes | triggers: 1 event
Nodes:
- Webhook (webhook [POST], responseNode)
- OpenAI (openAi [audio])
- Respond to Webhook (respondToWebhook, binary)
Flow (event trigger):
- Webhook -> OpenAI -> Respond to Webhook
```

- **concise_request:** Trigger a webhook POST request, use OpenAI to generate speech audio from the text input, and respond with the audio data via webhook.
- **detailed_request:** Automatically fetch text input via a webhook POST request, use OpenAI's text-to-speech API to generate speech audio from the text, and send the resulting audio file back to the requester through the webhook response. The workflow is triggered by an external POST request to the webhook endpoint, processes the text input using OpenAI's audio generation tool, and delivers the generated audio as a binary response to the original requester.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #7 — `wf-08166` (representative / `tier:simple` | tier=`simple` | cluster=`c-07606` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 4 / 4
- **Active Triggers:** Every day at 08:00 (scheduleTrigger)
- **Raw Schedule(s):** Every day at 08:00: daily at 08:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 4 nodes | triggers: 1 event
Nodes:
- Every day at 08:00 (scheduleTrigger, daily at 08:00)
- Get yesterday's invoices (holded [invoice:getAll])
- Build the report (code)
- Post report to Slack (slack [post])
Flow (event trigger):
- Every day at 08:00 -> Get yesterday's invoices -> Build the report -> Post report to Slack
```

- **concise_request:** Every day at 08:00, pull yesterday's invoices from Holded, aggregate them into a report, and post the summary to Slack.
- **detailed_request:** Set up an automation that runs every day at 08:00 to fetch yesterday's invoices from Holded, compile a summary with the number of invoices, total billed amount, and the top customer, then post this compact report to a Slack channel.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #8 — `wf-06993` (representative / `tier:simple` | tier=`simple` | cluster=`c-06524` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** On form submission (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 interactive
Nodes:
- On form submission (formTrigger)
- Validate Pattern (code)
- Edit Fields (set)
- Insert documents (mongoDb [insert])
- Form Ending (form [completion])
Flow (interactive trigger):
- On form submission -> Validate Pattern -> Edit Fields -> Insert documents -> Form Ending
```

- **concise_request:** Create a workflow that triggers on a contact form submission, validates the data, edits fields as needed, stores the data in MongoDB, and completes the form process.
- **detailed_request:** I need an automation that triggers when a contact form is submitted, validates the input data for correct formatting and security, edits specific fields if necessary, inserts the validated data into a MongoDB database, and then completes the form process. The workflow should handle the form submission, validate the Name, Last Name, Email, and Phone Number fields, ensure the phone number follows a correct format, prevent injection attacks by filtering dangerous patterns, edit any fields as required, and store the validated data in a MongoDB Atlas database. The automation should end the form process once the data is successfully stored.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #9 — `wf-01893` (representative / `tier:simple` | tier=`simple` | cluster=`c-01846` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** 1. Daily Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** 1. Daily Schedule Trigger: daily
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 event | branches: 1
Nodes:
- 1. Daily Schedule Trigger (scheduleTrigger, daily)
- 2. Read Invoice Data (Google Sheets) (googleSheets)
- 3. Filter & Prepare Reminders (function)
- 4. If Invoices to Remind? (if)
- 5. Send Invoice Reminder (Gmail) (gmail [send])
Flow (event trigger):
- 1. Daily Schedule Trigger -> 2. Read Invoice Data (Google Sheets) -> 3. Filter & Prepare Reminders -> 4. If Invoices to Remind?
- 4. If Invoices to Remind?: [true] -> 5. Send Invoice Reminder (Gmail) | [false]: (none)
```

- **concise_request:** Automate daily invoice payment reminders using Google Sheets and Gmail by reading due invoices, filtering them, and sending personalized emails.
- **detailed_request:** Automatically fetch invoice data from a Google Sheet every day, filter and prepare reminders for invoices that are due or overdue, and send personalized email reminders via Gmail if there are any invoices to remind. The workflow should run daily and use the Google Sheets and Gmail services to retrieve data and send emails. If no invoices are due, the workflow should not send any emails. The process should include a function to filter and prepare the reminder content based on the due dates in the Google Sheet.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #10 — `wf-02977` (representative / `tier:simple` | tier=`simple` | cluster=`c-02525` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 4 / 4
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 4 nodes | triggers: 1 manual
Nodes:
- Manual trigger (manualTrigger)
- Config (set)
- HTTP Request (httpRequest [POST], v2.convertapi.com)
- Read/Write Files from Disk (readWriteFile [write])
Flow (manual trigger):
- Manual trigger -> Config -> HTTP Request -> Read/Write Files from Disk
```

- **concise_request:** Create an automation that converts a DOCX file from a URL to PDF using ConvertAPI when manually triggered, then saves the PDF to the local file system.
- **detailed_request:** Create an automation that converts a DOCX file from a URL to PDF using ConvertAPI when manually triggered. The workflow should start with a manual trigger, then set the DOCX file URL using a configuration step. Next, send the URL to ConvertAPI via an HTTP POST request to the v2.convertapi.com endpoint to perform the conversion. Finally, save the resulting PDF file to the local file system using the Read/Write Files from Disk tool. Ensure the workflow follows this exact sequence of steps without any additional logic or error handling.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #11 — `wf-07855` (representative / `tier:simple` | tier=`simple` | cluster=`c-07322` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 4 / 4
- **Active Triggers:** Every Week at 10am (scheduleTrigger)
- **Raw Schedule(s):** Every Week at 10am: weekly at 10:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 4 nodes | triggers: 1 event
Nodes:
- Every Week at 10am (scheduleTrigger, weekly at 10:00)
- Set Search Queries (set)
- Run Apify Actor and Fetch Results (httpRequest [POST], api.apify.com)
- Create Record in Airtable (airtable [create], table=tblQ7A00d5iocuwfr)
Flow (event trigger):
- Every Week at 10am -> Set Search Queries -> Run Apify Actor and Fetch Results -> Create Record in Airtable
```

- **concise_request:** Trigger a weekly automation at 10am to set LinkedIn job search queries, scrape results using Apify, and save them to an Airtable table.
- **detailed_request:** Build a flow that triggers every week at 10am, sets LinkedIn job search queries, sends them via HTTP POST to an Apify actor to scrape job listings, and then creates a new record in the Airtable table 'tblQ7A00d5iocuwfr' with the results.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #12 — `wf-00240` (representative / `tier:simple` | tier=`simple` | cluster=`c-00239` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** MCP_GMAIL (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 [mcp-server] | ai-subnodes: 4
Nodes:
- MCP_GMAIL (mcpTrigger)
Flow ([mcp-server] trigger):
- MCP_GMAIL
AI Attachments:
- MCP_GMAIL <- tool: GET_EMAIL (gmailTool [get]), tool: REPLY_EMAIL (gmailTool [reply]), tool: SEND_AND_WAIT (gmailTool [sendAndWait]), tool: SEND_EMAIL (gmailTool)
```

- **concise_request:** Expose an MCP server that triggers Gmail actions like sending, replying, and fetching emails using AI-generated content from external requests.
- **detailed_request:** Expose an MCP server that accepts HTTP requests containing AI-generated content and email metadata, then uses Gmail tools to send, reply to, and fetch emails based on the received data. The workflow should trigger on incoming HTTP requests to the MCP server, use the Gmail GET_EMAIL tool to fetch emails, the REPLY_EMAIL tool to reply to threads, the SEND_AND_WAIT tool to send emails and wait for confirmation, and the SEND_EMAIL tool to send emails. The automation should handle each request by performing the specified Gmail action without manual intervention, ensuring seamless integration between the MCP server and Gmail.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #13 — `wf-08596` (representative / `tier:simple` | tier=`simple` | cluster=`c-08015` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 manual | ai-subnodes: 1
Nodes:
- Manual trigger (manualTrigger)
- Download uploaded File from Google Drive (googleDrive [download])
- Summarization Chain to summarize a file (chainSummarization)
- Send Summarized text to Gmail (gmail [send])
Flow (manual trigger):
- Manual trigger -> Download uploaded File from Google Drive -> Summarization Chain to summarize a file -> Send Summarized text to Gmail
AI Attachments:
- Summarization Chain to summarize a file <- lm: Mistral Cloud Chat Model (Mistral)
```

- **concise_request:** Trigger a manual workflow to download a Google Drive document, summarize it using Mistral AI, and send the summary via Gmail.
- **detailed_request:** Design an automation that starts with a manual trigger, downloads a specified document from Google Drive, summarizes its content using the Mistral Cloud Chat Model, and sends the formatted summary via Gmail. The workflow should handle PDF and DOCX files, apply a summarization chain through Mistral AI, and deliver the result with custom styling and a timestamp in the email. Ensure the process is seamless and does not require manual intervention after initiation.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #14 — `wf-05164` (representative / `tier:simple` | tier=`simple` | cluster=`c-04818` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** Lead Data Webhook (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 event | ai-subnodes: 1
Nodes:
- Lead Data Webhook (webhook)
- Research Company Context (agent)
- Generate Sequence with Runtime Context (octave [runSequence])
- Add Lead to Email Campaign (httpRequest [POST], api.instantly.ai)
Flow (event trigger):
- Lead Data Webhook -> Research Company Context -> Generate Sequence with Runtime Context -> Add Lead to Email Campaign
AI Attachments:
- Research Company Context <- lm: LLM Model (Anthropic, your-llm-model)
```

- **concise_request:** When a webhook arrives with lead data, use an AI model to research company context, generate a personalized email sequence with Octave, and add the lead to an email campaign via Instantly AI.
- **detailed_request:** When a webhook arrives with lead data, trigger an AI model from Anthropic to research and gather timely contextual information about the lead's company, such as recent hiring activities or funding rounds. Use this contextual data to generate a personalized email sequence dynamically with Octave, incorporating the real-time insights. Finally, add the lead to an email campaign using the Instantly AI API via an HTTP POST request. The workflow ensures that each email sequence is tailored to the lead's company context and is automatically added to the campaign for delivery.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #15 — `wf-00477` (representative / `tier:simple` | tier=`simple` | cluster=`c-00471` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 4 / 4
- **Active Triggers:** On form submission (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 4 nodes | triggers: 1 interactive
Nodes:
- On form submission (formTrigger)
- Competitor Keyword Analysis (httpRequest [POST])
- Reformat Code (code)
- Google Sheets (googleSheets [append])
Flow (interactive trigger):
- On form submission -> Competitor Keyword Analysis -> Reformat Code -> Google Sheets
```

- **concise_request:** When a form is submitted with website and country, use RapidAPI to query competitor keywords and append results to a Google Sheets document.
- **detailed_request:** When a new form submission is received containing a website and country, send a POST request to the competitor keyword analysis API via RapidAPI. Take the response data, reformat it using a custom code step to structure the information appropriately, and then append the transformed results to a specific Google Sheets document for tracking and reporting purposes. This automation ensures that SEO analysts and marketers can efficiently gather and store competitor keyword data without manual effort.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #16 — `wf-08275` (representative / `tier:simple` | tier=`simple` | cluster=`c-07713` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 4 / 4
- **Active Triggers:** Schedule Trigger for 1 minute check (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger for 1 minute check: every minute
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 4 nodes | triggers: 1 event
Nodes:
- Schedule Trigger for 1 minute check (scheduleTrigger, every minute)
- Call to check new leads (httpRequest [GET], api.leadresponder.ai)
- Prepare message for reply (code)
- Push message as a reply to a new lead. (httpRequest [POST], api.leadresponder.ai)
Flow (event trigger):
- Schedule Trigger for 1 minute check -> Call to check new leads -> Prepare message for reply -> Push message as a reply to a new lead.
```

- **concise_request:** Poll Yelp leads every minute using LeadResponder.ai API, prepare a reply message, and send it automatically.
- **detailed_request:** Set up an automation that runs every minute to check for new Yelp leads via the LeadResponder.ai API. When new leads are detected, prepare a reply message using a code step that includes the conversation ID and predefined message text. Then, use the LeadResponder.ai API again to post the prepared message as a reply to the lead conversation. The workflow should follow this exact sequence: schedule trigger, check for new leads, prepare the message, and dispatch the reply.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #17 — `wf-06037` (representative / `tier:simple` | tier=`simple` | cluster=`c-05611` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** Google Sheets Trigger (scheduleTrigger)
- **Raw Schedule(s):** Google Sheets Trigger: daily at 10:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 event
Nodes:
- Google Sheets Trigger (scheduleTrigger, daily at 10:00)
- Extract Instance Details (googleSheets)
- Launch EC2 Instance (ssh)
- Update Google Sheet (googleSheets [append])
- Send Confirmation Email (gmail [send])
Flow (event trigger):
- Google Sheets Trigger -> Extract Instance Details -> Launch EC2 Instance -> Update Google Sheet -> Send Confirmation Email
```

- **concise_request:** Trigger daily at 10 AM to read EC2 launch requests from Google Sheets, launch instances via SSH, update the sheet, and send confirmation emails.
- **detailed_request:** Build a flow that triggers daily at 10:00 AM to read EC2 instance launch requests from a Google Sheets document. Extract the instance details, use SSH to run Terraform commands on a remote server to provision the EC2 instances, append a confirmation row to the Google Sheet to indicate successful processing, and send a confirmation email via Gmail to the requester. The workflow should follow this sequence: Google Sheets trigger, extract instance details, launch EC2 instance via SSH, update the Google Sheet, and send a confirmation email.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #18 — `wf-04630` (representative / `tier:simple` | tier=`simple` | cluster=`c-04371` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** Run Daily (9 AM) (scheduleTrigger)
- **Raw Schedule(s):** Run Daily (9 AM): daily at 09:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 event
Nodes:
- Run Daily (9 AM) (scheduleTrigger, daily at 09:00)
- Set Search Criteria (set)
- Scrape Airbnb via Bright Data (httpRequest [POST], api.brightdata.com)
- Extract Price & Title (code)
- Save to Google Sheets (googleSheets [append])
Flow (event trigger):
- Run Daily (9 AM) -> Set Search Criteria -> Scrape Airbnb via Bright Data -> Extract Price & Title -> Save to Google Sheets
```

- **concise_request:** Run a daily workflow at 9 AM to set Airbnb search criteria, scrape data using Bright Data, extract prices and titles, and save results to Google Sheets.
- **detailed_request:** Build a flow that runs daily at 9 AM to set search criteria for Airbnb listings, uses Bright Data to scrape the listings, extracts the price and title from the HTML response, and appends the results to a Google Sheets document. The workflow should start with a daily schedule trigger at 9 AM, then set the search parameters, send a POST request to Bright Data's API to scrape Airbnb data, run a code step to extract the price and title from the response, and finally save the extracted data to a Google Sheets spreadsheet.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #19 — `wf-03971` (representative / `tier:simple` | tier=`simple` | cluster=`c-03764` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 4 / 4
- **Active Triggers:** When Executed by Parent (executeWorkflowTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 4 nodes | triggers: 1 manual | ai-subnodes: 1
Nodes:
- When Executed by Parent (executeWorkflowTrigger)
- Writer Agent (agent)
- Parse Writer Output (code)
Flow (manual trigger):
- When Executed by Parent -> Writer Agent -> Parse Writer Output
AI Attachments:
- Writer Agent <- lm: OpenRouter - Writer (OpenRouter)
```

- **concise_request:** Manually trigger a workflow that uses OpenRouter's Writer model to draft or revise a technical article, passing in the pipeline state, and returns the draft and word count.
- **detailed_request:** Manually trigger a workflow that uses OpenRouter's Writer model to draft or revise a technical article. The workflow receives the full pipeline state, including the brief, research, previous draft, reviewer feedback, and revision count. The Writer Agent, using the OpenRouter - Writer model, generates a 400-word draft or revises the previous draft based on the reviewer's feedback. After the draft is generated, the workflow parses the output to extract the draft and word count, then merges this information with the original trigger input to return the updated state with the current draft and word count.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #20 — `wf-09602` (representative / `tier:simple` | tier=`simple` | cluster=`c-08908` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** Click to Start (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 manual
Nodes:
- Click to Start (manualTrigger)
- Input Your Website URL (httpRequest [GET], medium.com)
- Convert to Markdown Format (markdown)
- Process the Markdown to readable Contents (openAi, gpt-4.1-mini)
- Save the Website Scraping content to Google Sheet (googleSheets [update])
Flow (manual trigger):
- Click to Start -> Input Your Website URL -> Convert to Markdown Format -> Process the Markdown to readable Contents -> Save the Website Scraping content to Google Sheet
```

- **concise_request:** Manually trigger a workflow that fetches a website URL, converts its content to Markdown, uses GPT-4.1-mini to extract summary and key data, and saves the results to Google Sheets.
- **detailed_request:** Manually trigger a workflow to analyze website content. Start by entering a URL from medium.com, fetch the website content using an HTTP request, convert the raw HTML to Markdown format, process the Markdown with GPT-4.1-mini to extract a summary and key information, and then save the processed content to a Google Sheet. This automation allows users to extract structured data and summaries from websites without API scraping costs, and it runs on demand when initiated manually.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #21 — `wf-04273` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-04043` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 8 / 8
- **Active Triggers:** Manual Trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 8 nodes | triggers: 1 manual | branches: 1 | merges: 1
Nodes:
- Manual Trigger (manualTrigger)
- Google Drive - Get Legal Document (googleDrive [download])
- PDF Vector - Extract Citations (pdfVector [document:extract])
- Analyze & Validate Citations (code)
- Has Academic DOIs? (if, doisToFetch isNotEmpty)
- PDF Vector - Fetch Papers (pdfVector [academic:fetch])
- Generate Citation Report (code)
- Save Citation Report (writeBinaryFile)
Flow (manual trigger):
- Manual Trigger -> Google Drive - Get Legal Document -> PDF Vector - Extract Citations -> Analyze & Validate Citations -> Has Academic DOIs?
- Has Academic DOIs?: [true] -> PDF Vector - Fetch Papers -> Generate Citation Report | [false] -> Generate Citation Report
- Generate Citation Report (merge <- Has Academic DOIs?, PDF Vector - Fetch Papers) -> Save Citation Report
```

- **concise_request:** Manually trigger a workflow to extract and validate legal citations from a Google Drive document using PDF Vector AI, then generate and save a citation report.
- **detailed_request:** Manually trigger a workflow to extract and validate legal citations from a Google Drive document using PDF Vector AI, then generate and save a citation report. The workflow starts by retrieving a legal document from Google Drive, then uses PDF Vector AI to extract structured citation data, including case law, statutes, regulations, and academic citations. The extracted citations are then analyzed and validated for required fields and patterns. If the analysis finds academic DOIs, the workflow uses PDF Vector AI again to fetch related papers. The workflow then generates a citation report, merging the results from both the citation analysis and any fetched papers, and saves the final report as a binary file.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #22 — `wf-01555` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-01522` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 12 / 12
- **Active Triggers:** Detect New Lead (googleSheetsTrigger), Capture Voice Input (webhook), Detect Incoming Call (webhook), Receive Call Response (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `Asia/Kolkata`
- **Triage Risk Flags:** `timezone_omitted_or_mismatched(Asia/Kolkata)`

**Filtered Graph Digest:**
```text
Summary: 12 nodes | triggers: 4 event | timezone: Asia/Kolkata
Nodes:
- Detect New Lead (googleSheetsTrigger [rowAdded], everyMinute)
- Capture Voice Input (webhook [POST], responseNode)
- Detect Incoming Call (webhook [POST], responseNode)
- Receive Call Response (webhook [POST], responseNode)
- Log User Input (googleSheets [appendOrUpdate])
- Update Booking Record (postgres [upsert], table=table_id)
- Validate Trip Details (postgres [select], table=table_id)
- Deliver Organizer Info (respondToWebhook, json)
- Relay Response to System (respondToWebhook)
- Send Booking Confirmation (respondToWebhook, json)
- Format Lead Information (set)
- Initiate Marketing Outreach (httpRequest [POST], api.vapi.ai)
Flow (event trigger):
- Detect New Lead -> Format Lead Information -> Initiate Marketing Outreach
- Capture Voice Input -> Update Booking Record -> Send Booking Confirmation
- Detect Incoming Call -> Validate Trip Details -> Deliver Organizer Info
- Receive Call Response -> Log User Input -> Relay Response to System
```

- **concise_request:** Automate travel operations by detecting new Google Sheets leads, handling incoming calls with Postgres validation, and using Voice API for marketing outreach.
- **detailed_request:** Automatically detect new leads added to Google Sheets every minute, format the lead information, and initiate marketing outreach via the Voice API at api.vapi.ai. When an incoming call is received, validate trip details using a Postgres database, deliver organizer information, and confirm the booking. Capture voice input from calls, update booking records in Postgres, and send a booking confirmation. Additionally, when a call response is received, log the user input into Google Sheets and relay the response back to the system.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #23 — `wf-05521` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-05139` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 7 / 7
- **Active Triggers:** Video idea form (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 7 nodes | triggers: 1 interactive | branches: 1 | merges: 1
Nodes:
- Video idea form (formTrigger)
- Set language and word budget (code)
- Route to the chosen model (switch)
- Generate script (Claude Haiku) (httpRequest [POST], api.anthropic.com)
- Generate script (Gemini, free tier) (httpRequest [POST], generativelanguage.googleapis.com)
- Parse the script JSON (code)
- Split into individual scenes (splitOut)
Flow (interactive trigger):
- Video idea form -> Set language and word budget -> Route to the chosen model
- Route to the chosen model [0: Gemini] -> Generate script (Gemini, free tier) -> Parse the script JSON
- Route to the chosen model [1: Claude] -> Generate script (Claude Haiku) -> Parse the script JSON
- Parse the script JSON (merge <- Generate script (Claude Haiku), Generate script (Gemini, fr...) -> Split into individual scenes
```

- **concise_request:** When a user submits a video idea form, set a word budget, route to Gemini or Claude Haiku, generate a script, parse the JSON, and split scenes for TTS and image generation.
- **detailed_request:** When a new video idea form is submitted with a topic, language, scene count, and model choice, validate the language and set a per-scene word budget to ensure the final video stays under 60 seconds. Route the request to either Gemini (free tier) or Claude Haiku based on the user's selection. Use the respective API endpoints to generate a script in strict JSON format. Parse the JSON response, remove any code fences, and validate the scenes array. Once validated, split the scenes into individual items for further processing with TTS and image generation tools.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #24 — `wf-03335` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-03175` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 19 / 19
- **Active Triggers:** When YouTube URL Received (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** `missing_response_behavior`

**Filtered Graph Digest:**
```text
Summary: 19 nodes | triggers: 1 event | branches: 2 | ai-subnodes: 3
Nodes:
- When YouTube URL Received (webhook, responseNode)
- Validate YouTube Video ID (code)
- Fetch YouTube Video Metadata (httpRequest [GET], www.googleapis.com)
- Prepare Agent Context Data (code)
- Research Structuring Agent (chainLlm)
- Analyze Research JSON (code)
- Blog Content Writer Agent (chainLlm)
- Quality Review Agent (chainLlm)
- Review and Attach Article (code)
- Check Quality Score ≥ 7 (if, quality_score >= 7)
- Publish Article to Google Docs (googleDocs [create])
- Append Article Log to Sheets (googleSheets [append])
- Respond with Success Status (respondToWebhook, json)
- Notify via Telegram - Needs Review (telegram)
- Respond with Review Needed Status (respondToWebhook, json)
- Notify via Telegram - Published (telegram)
Flow (event trigger):
- When YouTube URL Received -> Validate YouTube Video ID -> Fetch YouTube Video Metadata -> Prepare Agent Context Data -> Research Structuring Agent -> Analyze Research JSON -> Blog Content Writer Agent -> Quality Review Agent -> Review and Attach Article -> Check Quality Score ≥ 7
- Check Quality Score ≥ 7: [true] -> Publish Article to Google Docs -> Append Article Log to Sheets | [false] -> Notify via Telegram - Needs Review -> Respond with Review Needed Status
- Append Article Log to Sheets -> [Notify via Telegram - Published, Respond with Success Status]
AI Attachments:
- Research Structuring Agent <- lm: Research Assistance with Gemini (Google Gemini, gemini-1.5-flash)
- Blog Content Writer Agent <- lm: Writing Assistance with Gemini (Google Gemini, gemini-1.5-flash)
- Quality Review Agent <- lm: Editing Assistance with Gemini (Google Gemini, gemini-1.5-flash)
```

- **concise_request:** When a YouTube URL is received, validate it, fetch metadata, generate an SEO blog post using Gemini agents, and publish to Google Docs if quality score is ≥7, otherwise notify via Telegram for review.
- **detailed_request:** Build a flow that triggers when a YouTube URL is received, validates the video ID, fetches metadata from YouTube, prepares context data, and uses three Gemini agents for research, writing, and quality review. If the quality score is 7 or higher, publish the article to Google Docs and log it in Google Sheets. If the score is below 7, notify the user via Telegram that the article needs review. After processing, send a success or review-needed status back via webhook. Use the Google Gemini gemini-1.5-flash model for all AI agents.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #25 — `wf-07624` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-07112` | cov=`1.0` | retries=`1`)

- **Nodes (filtered / raw):** 6 / 6
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 6 nodes | triggers: 1 manual
Nodes:
- Manual trigger (manualTrigger)
- Get Keywords from Sheet (googleSheets)
- URL Encode Keywords (code)
- Fetch Google Search Results (httpRequest [GET])
- Extract Competitor Data from HTML (code)
- Append Results to Sheet (googleSheets [append])
Flow (manual trigger):
- Manual trigger -> Get Keywords from Sheet -> URL Encode Keywords -> Fetch Google Search Results -> Extract Competitor Data from HTML -> Append Results to Sheet
```

- **concise_request:** Manually trigger a workflow that reads keywords from a Google Sheet, encodes them, fetches Google search results via Scrape.do API, extracts competitor data from HTML, and appends the results to another Google Sheet tab.
- **detailed_request:** Manually trigger a workflow that reads keywords and target country codes from a Google Sheet, URL encodes the keywords, uses the Scrape.do API to fetch Google search results, extracts competitor data from the HTML response using custom code, and appends the extracted data back into another Google Sheet tab. The process starts with a manual trigger, reads the input data from a specific Google Sheet, encodes the keywords for safe URL use, sends a GET request to the Scrape.do API to retrieve search results, processes the HTML response to extract relevant competitor information, and then appends the results to a designated tab in a different Google Sheet. This automation helps digital marketers and SEO analysts monitor search rankings and competitor presence dynamically without manual effort.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #26 — `wf-03433` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-03264` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 17 / 17
- **Active Triggers:** When chat message received (chatTrigger), Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 17 nodes | triggers: 1 interactive, 1 manual | ai-subnodes: 7
Nodes:
- When chat message received (chatTrigger)
- Manual trigger (manualTrigger)
- Q&A Chain to Retrieve from Milvus and Answer Question (chainRetrievalQa)
- Fetch Essay List (httpRequest [GET], www.paulgraham.com)
- Extract essay names (html [extractHtmlContent])
- Split out into items (splitOut)
- Limit to first 3 (limit)
- Fetch essay texts (httpRequest [GET], www.paulgraham.com)
- Extract Text Only (html [extractHtmlContent])
- Milvus Vector Store (vectorStoreMilvus [insert])
Flow (interactive, manual trigger):
- When chat message received -> Q&A Chain to Retrieve from Milvus and Answer Question
- Manual trigger -> Fetch Essay List -> Extract essay names -> Split out into items -> Limit to first 3 -> Fetch essay texts -> Extract Text Only -> Milvus Vector Store
AI Attachments:
- Q&A Chain to Retrieve from Milvus and Answer... <- lm: OpenAI Chat Model (OpenAI, gpt-4o-mini), retriever: Milvus Vector Store Retriever (retrieverVectorStore) <- [vectorStore: Milvus Vector Store1 (vectorStoreMilvus) <- [embed: Embeddings OpenAI1 (OpenAI Embeddings)]]
- Milvus Vector Store <- embed: Embeddings OpenAI (OpenAI Embeddings), docLoader: Default Data Loader (documentDefaultDataLoader) <- [splitter: Recursive Character Text Splitter (textSplitterRecursiveCharacterTextSplitter)]
```

- **concise_request:** Create an automation that uses a chat trigger and manual trigger to fetch Paul Graham essays, process them with OpenAI embeddings, store in Milvus, and answer questions using a Q&A chain.
- **detailed_request:** Set up an automation that listens for chat messages and manual triggers to fetch and process Paul Graham's essays. When a chat message is received, use a Q&A chain with OpenAI's gpt-4o-mini model and a Milvus vector store to answer questions. When manually triggered, fetch the list of essays from www.paulgraham.com, extract essay names, limit to the first three, fetch their texts, extract the main content, split into chunks, generate OpenAI embeddings, and insert them into a Milvus vector database collection named 'mycollection'. Use the Milvus vector store for semantic search and answer questions based on the stored essay content.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #27 — `wf-05985` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-05561` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 13 / 13
- **Active Triggers:** When Executed by Another Workflow (executeWorkflowTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 13 nodes | triggers: 1 manual | branches: 1 | merges: 1 | ai-subnodes: 6
Nodes:
- When Executed by Another Workflow (executeWorkflowTrigger)
- Call 'attachmentsAnalyzer' (executeWorkflow)
- Set: empty attachments (set)
- Merge (merge)
- SetVars (set)
- AI Agent (agent)
- Send a message (slack [post])
Flow (manual trigger):
- When Executed by Another Workflow -> Call 'attachmentsAnalyzer'
- Call 'attachmentsAnalyzer' [out0] -> Merge
- Call 'attachmentsAnalyzer' [out1] -> Set: empty attachments -> Merge
- Merge (merge <- Call 'attachmentsAnalyzer', Set: empty attachments) -> SetVars -> AI Agent -> Send a message
AI Attachments:
- AI Agent <- lm: OpenAI Chat Model (OpenAI, gpt-5.5), tool: Gitlab (mcpClientTool), tool: Grafana (mcpClientTool), tool: Slack (mcpClientTool), tool: k8s (mcpClientTool), tool: probe_url (toolWorkflow)
```

- **concise_request:** Run a manual workflow that triggers an AI agent to investigate CI/CD failures in Slack using GPT-5.5, Gitlab, Grafana, Slack, and k8s tools.
- **detailed_request:** Design an automation that runs manually when executed by another workflow. It should call an 'attachmentsAnalyzer' workflow, process its outputs, set variables, and then run an AI agent using the OpenAI GPT-5.5 model. The AI agent should use tools from Gitlab, Grafana, Slack, and k8s to investigate CI/CD failures reported in Slack. After the AI agent completes its analysis, the workflow should send a message back to Slack with the results. The automation should handle both successful and empty attachment outputs from the 'attachmentsAnalyzer' workflow and merge them before proceeding to the AI agent.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #28 — `wf-00055` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-00055` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 12 / 12
- **Active Triggers:** Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: daily at 08:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 12 nodes | triggers: 1 event | branches: 2 | merges: 1 | ai-subnodes: 2
Nodes:
- Schedule Trigger (scheduleTrigger, daily at 08:00)
- Get Emails with Receipts (gmail [getAll])
- Download Attachment (gmail [get])
- Extract Data from Invoice (extractFromFile [pdf])
- Upload File (googleDrive)
- Get Required Fields (set)
- Merge Data (merge, combine)
- AI Agent (agent)
- Mark Email as Read (gmail [markAsRead])
- Append to Google Sheet (googleSheets [append])
Flow (event trigger):
- Schedule Trigger -> Get Emails with Receipts -> Download Attachment
- Download Attachment -> [Upload File, Get Required Fields, Extract Data from Invoice]
- Upload File -> Merge Data
- Get Required Fields -> Merge Data
- Extract Data from Invoice -> Merge Data
- Merge Data (merge <- Extract Data from Invoice, Upload File, Get Required Fields) -> AI Agent
- AI Agent -> [Append to Google Sheet, Mark Email as Read]
AI Attachments:
- AI Agent <- lm: OpenAI Chat Model (OpenAI, gpt-4), parser: Structured Output Parser (outputParserStructured)
```

- **concise_request:** Set up a daily automation at 08:00 to extract receipt data from unread Gmail emails with attachments, save the files to Google Drive, and append structured data to a Google Sheet using an AI agent.
- **detailed_request:** Set up an automation that triggers daily at 08:00 to scan Gmail for unread emails labeled as receipts with attachments. For each email, download the attachment, upload it to Google Drive, extract structured receipt data using an AI agent powered by the OpenAI Chat Model (gpt-4) with a structured output parser, and merge the extracted data with the uploaded file information. Then, append the merged data to a Google Sheet and mark the email as read. The workflow should handle multiple emails in parallel, ensuring both the raw receipt files and structured data are saved for tax tracking and expense management.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #29 — `wf-03800` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-03603` | cov=`0.6667` | retries=`0`)

- **Nodes (filtered / raw):** 19 / 19
- **Active Triggers:** When Form Submitted (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 19 nodes | triggers: 1 interactive | branches: 1
Nodes:
- When Form Submitted (formTrigger)
- Fetch VPS List (hostingerApi [listVms])
- Generate VPS Options (code)
- Display VPS Selection (form)
- Set VPS Details (set)
- Create Deployment Items (code)
- Initiate Docker Deployment (hostingerApi [vpsDocker:createProject])
- Extract Deployment Action (code)
- Wait 90 Seconds (wait)
- Fetch Deployment Status (hostingerApi [vpsActions])
- Parse Deployment Status (code)
- Check Deployment Success (if, finalState=="success")
- Fetch Docker Logs (hostingerApi [vpsDocker:getLogs])
- Build Failure Report (set)
- Retrieve Container List (hostingerApi [vpsDocker:listContainers])
- Format Success Output (code)
- Combine Results (aggregate)
- Prepare Summary Email (code)
- Dispatch Summary Email (emailSend)
Flow (interactive trigger):
- When Form Submitted -> Fetch VPS List -> Generate VPS Options -> Display VPS Selection -> Set VPS Details -> Create Deployment Items -> Initiate Docker Deployment -> Extract Deployment Action -> Wait 90 Seconds -> Fetch Deployment Status -> Parse Deployment Status -> Check Deployment Success
- Check Deployment Success: [true] -> Retrieve Container List -> Format Success Output -> Combine Results -> Prepare Summary Email -> Dispatch Summary Email | [false] -> Fetch Docker Logs -> Build Failure Report
```

- **concise_request:** When a form is submitted, fetch Hostinger VPS list, deploy Docker stack, check status, and email success or failure summary.
- **detailed_request:** When a new form is submitted, fetch the list of available Hostinger VPS instances, generate options for selection, display a form for the user to choose a target VPS and provide deployment metadata, set the selected VPS details, create deployment items, initiate the Docker deployment on Hostinger, extract the deployment action, wait 90 seconds, fetch the deployment status, parse the status, and check if the deployment was successful. If successful, retrieve the list of containers, format a success output, combine results, prepare a summary email, and dispatch it. If the deployment fails, fetch Docker logs and build a failure report to include in the summary email.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #30 — `wf-09000` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-08375` | cov=`0.75` | retries=`0`)

- **Nodes (filtered / raw):** 19 / 19
- **Active Triggers:** Every Day (scheduleTrigger), Every Week (scheduleTrigger)
- **Raw Schedule(s):** Every Day: daily; Every Week: weekly
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 19 nodes | triggers: 2 event | branches: 2 | merges: 1
Nodes:
- Every Day (scheduleTrigger, daily)
- Every Week (scheduleTrigger, weekly)
- Read Review History (googleSheets [read])
- Aggregate Review History (aggregate)
- Read Review Log (googleSheets [read])
- Filter Last 7 Days (filter)
- Aggregate Weekly Reviews (aggregate)
- Build Weekly Summary (set)
- Set Businesses to Track (set)
- Combine Businesses with History (merge, combine)
- Send Weekly Review Digest to Slack (slack [post])
- Split Out Businesses (splitOut)
- Fetch Trustpilot Reviews (scrapio [trustpilot:reviews])
- Find New Reviews (code)
- Append Review to Sheets (googleSheets [append])
- Route by Rating (switch)
- Log Review to Slack (slack [post])
- Post Great Review to Slack (slack [post])
- Send Low Rating Alert to Slack (slack [post])
Flow (event trigger):
- Every Day -> [Set Businesses to Track, Read Review History]
- Every Week -> Read Review Log -> Filter Last 7 Days -> Aggregate Weekly Reviews -> Build Weekly Summary -> Send Weekly Review Digest to Slack
- Set Businesses to Track -> Combine Businesses with History
- Read Review History -> Aggregate Review History -> Combine Businesses with History
- Combine Businesses with History (merge <- Aggregate Review History, Set Businesses to Track) -> Split Out Businesses -> Fetch Trustpilot Reviews -> Find New Reviews -> Append Review to Sheets -> Route by Rating
- Route by Rating [0: lowRating] -> Send Low Rating Alert to Slack
- Route by Rating [1: greatReview] -> Post Great Review to Slack
- Route by Rating [2] -> Log Review to Slack
```

- **concise_request:** Trigger daily and weekly workflows to collect Trustpilot reviews, filter duplicates with Google Sheets, and send Slack alerts based on star ratings and weekly summaries.
- **detailed_request:** Build a flow that triggers daily and weekly to collect Trustpilot reviews for a list of businesses, filter out duplicates using Google Sheets, append new reviews to the sheet, and send Slack alerts based on star ratings. The daily trigger reads the list of businesses to track, combines it with historical review data from Google Sheets, fetches new Trustpilot reviews, filters out duplicates, appends new entries to the sheet, and routes Slack alerts based on star ratings. The weekly trigger reads historical review data, filters the last 7 days, aggregates performance metrics, builds a summary, and sends a structured weekly digest to Slack. Use Google Sheets to store and compare review data, and use Slack to post alerts and summaries based on review ratings.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #31 — `wf-01837` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-01794` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 15 / 15
- **Active Triggers:** Faield Login Trigger (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 15 nodes | triggers: 1 event | branches: 2 | merges: 1
Nodes:
- Faield Login Trigger (webhook [POST])
- Normalize Login Event (function)
- Check Username & IP present (if, username check true)
- Detect Multiple Attempts (function)
- IF - Multiple Attempts (if, multiple check true)
- Build Multi-Attempt Summary (function)
- Create Ticket - Single Attempt (jira)
- Create Ticket- Multiple Attempts (jira)
- Format Fields For Single Attempt (set)
- Format Fields for Multiple-attempt (set)
- Slack Alert - Missing Username/IP (slack [post])
- Slack Alert - Single Attempt (slack [post])
- Slack Alert- Multiple Attempts (slack [post])
- Format Login Attempt (code)
- Login Attempts Data Store in DB (notion [databasePage])
Flow (event trigger):
- Faield Login Trigger -> Normalize Login Event -> Check Username & IP present
- Check Username & IP present: [true] -> Detect Multiple Attempts -> IF - Multiple Attempts | [false] -> Slack Alert - Missing Username/IP
- IF - Multiple Attempts: [true] -> Build Multi-Attempt Summary -> Create Ticket- Multiple Attempts -> Format Fields for Multiple-attempt -> Slack Alert- Multiple Attempts -> Format Login Attempt | [false] -> Create Ticket - Single Attempt -> Format Fields For Single Attempt -> Slack Alert - Single Attempt -> Format Login Attempt
- Format Login Attempt (merge <- Slack Alert - Single Attempt, Slack Alert- Multiple Attempts) -> Login Attempts Data Store in DB
```

- **concise_request:** Trigger on failed login webhook, check username and IP, create Jira tickets, send Slack alerts, and log in Notion.
- **detailed_request:** Create an automation that triggers on a failed login webhook, normalizes the login event, checks if the username and IP are present, and sends a Slack alert if they are missing. If the username and IP are present, detect if there are multiple failed attempts within a short timeframe. If there are multiple attempts, build a summary, create a Jira ticket, format fields for multiple attempts, send a Slack alert, and format the login attempt. If there is a single attempt, create a Jira ticket, format fields for a single attempt, send a Slack alert, and format the login attempt. Merge the formatted login attempt data and store it in a Notion database for record-keeping.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #32 — `wf-03437` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-03268` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 17 / 17
- **Active Triggers:** When chat message received (chatTrigger), File Created (googleDriveTrigger), File Updated (googleDriveTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 17 nodes | triggers: 2 event, 1 interactive | merges: 1 | ai-subnodes: 9
Nodes:
- When chat message received (chatTrigger)
- File Created (googleDriveTrigger [fileCreated], everyMinute)
- File Updated (googleDriveTrigger [fileUpdated], everyMinute)
- AI Agent (agent)
- Set File ID (set)
- Download File (googleDrive [download])
- Extract Document Text (extractFromFile [text])
- Qdrant Vector Store Insert (vectorStoreQdrant [insert])
Flow (interactive, event trigger):
- When chat message received -> AI Agent
- File Created -> Set File ID
- File Updated -> Set File ID
- Set File ID (merge <- File Created, File Updated) -> Download File -> Extract Document Text -> Qdrant Vector Store Insert
AI Attachments:
- AI Agent <- lm: Ollama Chat Model (Ollama, llama3.2:latest), memory: Postgres Chat Memory (memoryPostgresChat), tool: Answer questions with a vector store (toolVectorStore) <- [lm: Ollama Model (Ollama), vectorStore: Qdrant Vector Store (vectorStoreQdrant) <- [embed: Embeddings Ollama (Ollama Embeddings)]]
- Qdrant Vector Store Insert <- embed: Embeddings Ollama1 (Ollama Embeddings, llama3.2:latest), docLoader: Default Data Loader (documentDefaultDataLoader) <- [splitter: Recursive Character Text Splitter (textSplitterRecursiveCharacterTextSplitter)]
```

- **concise_request:** Create an automation that triggers on Google Drive file changes, uses Llama3 to extract and vectorize document text, and inserts vectors into Qdrant for a private Q&A system with chat memory in Postgres.
- **detailed_request:** Build a flow that triggers when a file is created or updated in Google Drive, downloads the file, extracts its text, splits it into chunks, generates embeddings using Ollama’s Llama3.2 model, and inserts the vectors into Qdrant. Also, set up an AI agent using Ollama’s Llama3.2 chat model with Postgres chat memory to answer questions based on the vector store. The automation should run every minute and handle both file creation and update events, merging them before processing. Ensure the chat agent uses the Qdrant vector store for answering questions and maintains chat memory in Postgres.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #33 — `wf-08564` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-07984` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 6 / 6
- **Active Triggers:** Daily Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Daily Schedule Trigger: cron '0 2 * * *'
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 6 nodes | triggers: 1 event
Nodes:
- Daily Schedule Trigger (scheduleTrigger, cron '0 2 * * *')
- Fetch All Stripe Customers (stripe [customer:getAll])
- Analyze Customer Duplicates (function)
- Log to Airtable Database (airtable [append])
- Format Notification Message (function)
- Send Slack Notification (slack [post])
Flow (event trigger):
- Daily Schedule Trigger -> Fetch All Stripe Customers -> Analyze Customer Duplicates -> Log to Airtable Database -> Format Notification Message -> Send Slack Notification
```

- **concise_request:** Automate daily detection of duplicate Stripe customers using fuzzy logic, log duplicates to Airtable, and send Slack notifications.
- **detailed_request:** Automatically fetch all Stripe customers every day at 2:00 AM using a daily schedule trigger, analyze them for duplicates based on email and name similarity with a function node, log the detected duplicates to an Airtable database, format a notification message with a function node, and send the message to a Slack channel using the Slack post tool. This workflow runs on a cron schedule '0 2 * * *' and ensures duplicate customer records are identified and logged for review, with relevant alerts sent to the team via Slack.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #34 — `wf-04555` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-04301` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 8 / 8
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 8 nodes | triggers: 1 manual | ai-subnodes: 2
Nodes:
- Manual trigger (manualTrigger)
- Run an Actor and get dataset (apify)
- AI Agent (agent)
- AI Agent1 (agent)
- Append or update row in sheet (googleSheets [appendOrUpdate])
- Send a message (slack [post])
Flow (manual trigger):
- Manual trigger -> Run an Actor and get dataset -> AI Agent -> AI Agent1 -> Append or update row in sheet -> Send a message
AI Attachments:
- AI Agent <- lm: OpenRouter Chat Model (OpenRouter)
- AI Agent1 <- lm: OpenRouter Chat Model1 (OpenRouter)
```

- **concise_request:** Trigger manually, scrape TikTok real estate videos with Apify, filter with AI agents, store results in Google Sheets, and send a summary to Slack.
- **detailed_request:** Build a flow that starts with a manual trigger, uses Apify to scrape TikTok videos tagged with real estate content, passes the data to an AI agent using the OpenRouter Chat Model to filter videos for couples in their 20s, then feeds the filtered URLs to a second AI agent using the OpenRouter Chat Model to generate property recommendations. Append the results to a Google Sheets document and send a summary message to a Slack channel.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #35 — `wf-01507` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-01476` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 9 / 9
- **Active Triggers:** Package Inquiry Form (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 9 nodes | triggers: 1 interactive | branches: 1 | merges: 1
Nodes:
- Package Inquiry Form (formTrigger)
- Log Inquiry to Pipeline (googleSheets [append])
- Route by Budget (switch)
- Set Basic Package Details (set)
- Set Premium Package Details (set)
- Set Standard Package Details (set)
- Send Package Recommendation (gmail [send])
- Update Pipeline Status (googleSheets [update])
- Schedule Follow-Up Reminder (googleCalendar)
Flow (interactive trigger):
- Package Inquiry Form -> Log Inquiry to Pipeline -> Route by Budget
- Route by Budget [0: Basic Package] -> Set Basic Package Details -> Send Package Recommendation
- Route by Budget [1: Standard Package] -> Set Standard Package Details -> Send Package Recommendation
- Route by Budget [2: Premium Package] -> Set Premium Package Details -> Send Package Recommendation
- Send Package Recommendation (merge <- Set Basic Package Details, Set Premium Package Details, Set Standard Package Details) -> Update Pipeline Status -> Schedule Follow-Up Reminder
```

- **concise_request:** When a new client inquiry form is submitted, log it to Google Sheets, route by budget, set package details, send a recommendation via Gmail, update the pipeline status, and schedule a follow-up reminder in Google Calendar.
- **detailed_request:** When a new client inquiry is submitted through the Package Inquiry Form, log the details into a Google Sheets sales pipeline tracker. Then, route the lead based on their budget into either the Basic, Standard, or Premium package branch. For each branch, set the corresponding package details and send a personalized recommendation email via Gmail. After all package recommendations are sent, update the pipeline status in Google Sheets and schedule a follow-up reminder in Google Calendar. This automation ensures that all client inquiries are logged, segmented, and followed up with the appropriate service package without manual intervention.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #36 — `wf-02687` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-02596` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 9 / 9
- **Active Triggers:** Chat Message Received (chatTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 9 nodes | triggers: 1 interactive | branches: 1 | ai-subnodes: 5
Nodes:
- Chat Message Received (chatTrigger)
- Tag Question Topic (chainLlm)
- Research Assistant Agent (agent)
- Log Question (googleSheets [append])
Flow (interactive trigger):
- Chat Message Received -> [Research Assistant Agent, Tag Question Topic]
- Tag Question Topic -> Log Question
AI Attachments:
- Tag Question Topic <- lm: Topic Tagger Model (Google Gemini, gemini-3.1-flash-lite)
- Research Assistant Agent <- lm: Agent Model (Google Gemini, gemini-3.1-flash-lite), memory: Conversation Memory (memoryBufferWindow), tool: Calculator (toolCalculator), tool: Wikipedia (toolWikipedia)
```

- **concise_request:** When a user sends a chat message, use Google Gemini to run an AI agent that decides whether to use Wikipedia or a calculator, remembers the conversation, and simultaneously tags the question with a topic and logs it to Google Sheets.
- **detailed_request:** When a user sends a chat message, start an AI agent powered by Google Gemini that decides on its own whether to look up the topic in Wikipedia or use a calculator, then answers in plain language while remembering the conversation through a memory buffer. At the same time, use a separate process to tag the question with a short topic using the Google Gemini gemini-3.1-flash-lite model and log it to a Google Sheets spreadsheet. The agent streams its reply directly to the chat widget, and the logging happens on a parallel branch without affecting the chat response. The AI agent uses a memory buffer window to retain conversation history for follow-up questions, and the topic tagging process runs independently before appending the tagged question to the Google Sheets document.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #37 — `wf-09911` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-09178` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 7 / 7
- **Active Triggers:** PostBin Tool MCP Server (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `America/New_York`
- **Triage Risk Flags:** `mcp_called_webhook`

**Filtered Graph Digest:**
```text
Summary: 7 nodes | triggers: 1 [mcp-server] | timezone: America/New_York | ai-subnodes: 6
Nodes:
- PostBin Tool MCP Server (mcpTrigger)
Flow ([mcp-server] trigger):
- PostBin Tool MCP Server
AI Attachments:
- PostBin Tool MCP Server <- tool: Create a bin (postBinTool), tool: Delete a bin (postBinTool), tool: Get a bin (postBinTool), tool: Get a request (postBinTool), tool: Remove First a request (postBinTool), tool: Send a request (postBinTool)
```

- **concise_request:** Create an automation that uses an MCP server trigger to handle six PostBin operations like creating, deleting, and retrieving bins and requests.
- **detailed_request:** Create an automation that uses an MCP server trigger to expose six PostBin operations through a single entry point webhook. When the MCP server receives an API request, it should route the request to one of six PostBin tools: Create a bin, Delete a bin, Get a bin, Get a request, Remove First a request, or Send a request. The workflow should be set up to run in the America/New_York timezone and should not include any additional error handling, logging, or notifications beyond what is explicitly described. The automation should handle each operation based on the incoming request and execute the corresponding PostBin tool without any manual intervention.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #38 — `wf-05745` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-05340` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 8 / 8
- **Active Triggers:** Gmail Trigger (gmailTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 8 nodes | triggers: 1 event | branches: 1 | ai-subnodes: 3
Nodes:
- Gmail Trigger (gmailTrigger, everyMinute)
- Assess if message needs a reply (chainLlm)
- If Needs Reply (if, needsReply true)
- Generate email reply (chainLlm)
- Gmail - Create Draft (gmail [draft])
Flow (event trigger):
- Gmail Trigger -> Assess if message needs a reply -> If Needs Reply
- If Needs Reply: [true] -> Generate email reply -> Gmail - Create Draft | [false]: (none)
AI Attachments:
- Assess if message needs a reply <- lm: OpenAI Chat (OpenAI, gpt-4o), parser: JSON Parser (outputParserStructured)
- Generate email reply <- lm: OpenAI Chat Model (OpenAI, gpt-4-turbo)
```

- **concise_request:** Create a workflow that triggers every minute, checks incoming Gmail emails with OpenAI GPT-4o, generates a reply with GPT-4 Turbo if needed, and creates a draft in Gmail.
- **detailed_request:** Build a flow that triggers every minute to monitor incoming Gmail emails, excluding those sent by the user. Use OpenAI GPT-4o to assess whether a reply is needed, parsing the response as structured JSON. If a reply is required, generate a draft email using OpenAI GPT-4 Turbo with a detailed prompt, then convert the generated text to HTML and create a draft reply in the corresponding Gmail thread. The workflow should only process emails that require a reply, as determined by the assessment step, and should not take any action on emails that do not need a response.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #39 — `wf-06054` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-05628` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 6 / 15
- **Active Triggers:** On form submission1 (formTrigger), Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 6 nodes | triggers: 1 interactive, 1 manual
Nodes:
- On form submission1 (formTrigger)
- Manual trigger (manualTrigger)
- Edit Fields1 (set)
- Edit Image (editImage [information])
- Edit Fields2 (set)
- Convert to File2 (convertToFile [toBinary])
Flow (interactive, manual trigger):
- On form submission1 -> Edit Fields1 -> Edit Image
- Manual trigger -> Edit Fields2 -> Convert to File2
```

- **concise_request:** Manually trigger a workflow that edits binary data fields and converts files, using form submissions and manual triggers to manipulate and process binary data.
- **detailed_request:** Manually trigger a workflow that edits binary data fields and converts files, using form submissions and manual triggers to manipulate and process binary data. When triggered manually, the workflow should first edit specific fields of the binary data using the 'Edit Fields2' step, then convert the edited data into a binary file using the 'Convert to File2' step. Additionally, when a form submission is received, the workflow should process the binary data by first editing its fields using the 'Edit Fields1' step, then applying image editing operations using the 'Edit Image' step. The workflow should be designed to handle binary data input, manipulate its properties, and convert it into a usable file format as needed.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #40 — `wf-06878` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-06415` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 7 / 7
- **Active Triggers:** Google Sheets Trigger (googleSheetsTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 7 nodes | triggers: 1 event | branches: 1 | merges: 1
Nodes:
- Google Sheets Trigger (googleSheetsTrigger [rowAdded], everyMinute)
- Commitment ≥ 8? (if, 1-10 how commited are yo >= 8)
- crafting colder email (openAi, gpt-4.1, jsonOutput)
- crafting warmer email (openAi, gpt-4.1, jsonOutput)
- Send colder email (gmail [send])
- Send warmer email (gmail [send])
- Append row in sheet (googleSheets [append])
Flow (event trigger):
- Google Sheets Trigger -> Commitment ≥ 8?
- Commitment ≥ 8?: [true] -> crafting warmer email -> Send warmer email -> Append row in sheet | [false] -> crafting colder email -> Send colder email -> Append row in sheet
- Append row in sheet (merge <- Send colder email, Send warmer email)
```

- **concise_request:** When a new row is added to a Google Sheet, check if the commitment score is 8 or higher, then use GPT-4.1 to craft and send a warmer or colder email via Gmail, and append a row to the sheet.
- **detailed_request:** When a new row is added to a Google Sheet, check if the commitment score is 8 or higher. If it is, use GPT-4.1 to craft a warmer email and send it via Gmail. If the score is below 8, use GPT-4.1 to craft a colder email and send it via Gmail. After sending the email, append a new row to the Google Sheet to log the action. The workflow runs every minute to capture real-time updates from the Google Sheet and processes each new row immediately.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #41 — `wf-03575` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-03397` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 10
- **Active Triggers:** When New Shopify Product Created (shopifyTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 event | branches: 2
Nodes:
- When New Shopify Product Created (shopifyTrigger)
- Verify Image Presence (if, images notEmpty)
- Create On-Model Image (dreem)
- Wait for Model Render (wait, webhook)
- Check If Render Complete (if, body=="completed")
Flow (event trigger):
- When New Shopify Product Created -> Verify Image Presence
- Verify Image Presence: [true] -> Create On-Model Image -> Wait for Model Render -> Check If Render Complete | [false]: (none)
- Check If Render Complete: [true]: (none) | [false]: (none)
```

- **concise_request:** Trigger when a new Shopify product is created, use Dreem AI to generate on-model images, and send the results to Slack for approval before publishing to Shopify.
- **detailed_request:** Set up an automation that triggers when a new Shopify product is created, checks if an input image is available, uses Dreem AI to generate an on-model image, waits for the render to complete via a webhook, and sends the completed image to Slack for human approval. If the render is complete, the image is published back to Shopify. If the render does not complete, a Slack alert is triggered.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #42 — `wf-02546` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-02459` | cov=`1.0` | retries=`1`)

- **Nodes (filtered / raw):** 10 / 10
- **Active Triggers:** When Executed by Another Workflow (executeWorkflowTrigger), FileSystem MCP Server (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 10 nodes | triggers: 1 [mcp-server], 1 manual | branches: 1 | ai-subnodes: 5
Nodes:
- When Executed by Another Workflow (executeWorkflowTrigger)
- FileSystem MCP Server (mcpTrigger)
- Operation (switch)
- readOneOrMultipleFiles (executeCommand)
- writeOneOrMultipleFiles (executeCommand)
Flow (manual, [mcp-server] trigger):
- When Executed by Another Workflow -> Operation
- FileSystem MCP Server
- Operation [0: writeOneOrMultipleFiles] -> writeOneOrMultipleFiles
- Operation [1: readOneOrMultipleFiles] -> readOneOrMultipleFiles
AI Attachments:
- FileSystem MCP Server <- tool: ReadFiles (toolWorkflow), tool: WriteFiles (toolWorkflow), tool: CreateDirectory (executeCommandTool), tool: ListDirectory (executeCommandTool), tool: SearchDirectory (executeCommandTool)
```

- **concise_request:** Create an automation that triggers via an MCP server to handle file system operations like reading, writing, and creating directories based on client requests.
- **detailed_request:** Create an automation that triggers via an MCP server to handle file system operations like reading, writing, and creating directories based on client requests. When executed by another workflow, it routes the request to the appropriate tool. The MCP server listens for incoming requests and directs them to either read or write files, or perform directory operations. The automation uses execute command tools to securely interact with the file system, ensuring no arbitrary command execution is allowed. It supports both manual execution and incoming MCP client requests, with branching logic to determine whether to read, write, or perform directory operations based on the received command.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #43 — `wf-01834` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-01791` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 12 / 12
- **Active Triggers:** On form submission (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 12 nodes | triggers: 1 interactive | branches: 1
Nodes:
- On form submission (formTrigger)
- Edit Fields1 (set)
- Run an Actor (apify)
- Get dataset items (apify [Datasets])
- Add A Post (supabase, table=posts)
- ScrapeComments (apify)
- Get dataset items1 (apify [Datasets])
- Add A Comment (supabase, table=comments)
- If1 (if, $('Get dataset items1... > 0)
- Edit Fields (set)
- Split Out (splitOut)
- Create a row (supabase, table=replies)
Flow (interactive trigger):
- On form submission -> Edit Fields1 -> Run an Actor -> Get dataset items -> Add A Post -> ScrapeComments -> Get dataset items1 -> Add A Comment -> If1
- If1: [true] -> Edit Fields -> Split Out -> Create a row | [false]: (none)
```

- **concise_request:** Create an automation that triggers on a form submission, scrapes Facebook group posts and comments using Apify, and stores the data in Supabase tables for posts, comments, and replies.
- **detailed_request:** Create an automation that triggers when a form is submitted, capturing a Facebook group URL and the number of posts to scrape. Use the Apify Facebook Group Posts actor to scrape the posts, then store them in the Supabase 'posts' table. Next, scrape comments and sub-comments from the posts using Apify, store the comments in the 'comments' table, and check if there are any sub-comments. If there are, split them out and store each reply in the 'replies' table in Supabase. Ensure the workflow handles the scraping and storage process in sequence without manual intervention.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #44 — `wf-05890` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-05479` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 10 / 10
- **Active Triggers:** Daily scheduler (scheduleTrigger)
- **Raw Schedule(s):** Daily scheduler: daily
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 10 nodes | triggers: 1 event | branches: 1
Nodes:
- Daily scheduler (scheduleTrigger, daily)
- Get many users (awsIam)
- Get IAM User MFA Devices (httpRequest [GET], iam.amazonaws.com)
- Filter out IAM user with MFA device (filter)
- Get User Access Key(s) (httpRequest [GET], iam.amazonaws.com)
- Parse the list of user access key(s) (code)
- Filter out inactive keys (filter)
- Send message and wait for response (slack [sendAndWait])
- Deactivate Access Key(s) (httpRequest [GET], iam.amazonaws.com)
- Send warning message(s) (slack [post])
Flow (event trigger):
- Daily scheduler -> Get many users -> Get IAM User MFA Devices -> Filter out IAM user with MFA device
- Filter out IAM user with MFA device -> [Send warning message(s), Get User Access Key(s)]
- Get User Access Key(s) -> Parse the list of user access key(s) -> Filter out inactive keys -> Send message and wait for response -> Deactivate Access Key(s)
```

- **concise_request:** Create a daily automation that checks AWS IAM users for MFA compliance, identifies non-compliant users, retrieves their access keys, and deactivates them while sending Slack warnings.
- **detailed_request:** I need an automation that runs daily to ensure AWS IAM compliance by checking all users for MFA devices. If a user lacks MFA, the workflow should retrieve their access keys, filter out inactive ones, and deactivate them. It should also send a warning message via Slack for each non-compliant user. The automation should start with a daily schedule trigger, fetch all IAM users, check each user's MFA status via an HTTP request to iam.amazonaws.com, filter out users with MFA devices, and then retrieve their access keys using another HTTP request. After parsing and filtering inactive keys, it should send a message through Slack and wait for a response before deactivating the access keys. The workflow should handle each user individually and ensure that all non-compliant users are notified and remediated automatically.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #45 — `wf-06473` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-06029` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 11 / 11
- **Active Triggers:** Hourly SLA Trigger (scheduleTrigger), Global Error Trigger (errorTrigger)
- **Raw Schedule(s):** Hourly SLA Trigger: hourly
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 11 nodes | triggers: 1 event, 1 error | branches: 1
Nodes:
- Hourly SLA Trigger (scheduleTrigger, hourly)
- Set SLA Config (set)
- Fetch Unfulfilled Orders (shopify [getAll])
- Read Previous Sheet Logs (googleSheets)
- Process & Deduplicate (code)
- Log Breach to Sheets (googleSheets [append])
- Generate Email HTML (code)
- Email SLA Breach Alert (gmail [send])
- Slack - Post Alert (slack [post])
Flow (event trigger):
- Hourly SLA Trigger -> Set SLA Config -> Fetch Unfulfilled Orders -> Read Previous Sheet Logs -> Process & Deduplicate -> Log Breach to Sheets
- Log Breach to Sheets -> [Generate Email HTML, Slack - Post Alert]
- Generate Email HTML -> Email SLA Breach Alert
Error Flow (error trigger):
- Global Error Trigger (errorTrigger) -> Slack - Error Alert (slack [post])
```

- **concise_request:** Create an automation that runs hourly to monitor Shopify orders older than an SLA window, deduplicate alerts using Google Sheets, and send Slack and Gmail notifications for breached orders.
- **detailed_request:** Create an automation that runs hourly using a schedule trigger to monitor Shopify orders older than a configured SLA window. The workflow should fetch up to 250 open, unfulfilled orders from Shopify, check a Google Sheets document to avoid duplicate alerts, process the orders to identify breaches, and log each breach to the same Google Sheets. For each breach, generate an HTML email body and send a Gmail notification, while also posting a real-time Slack alert. If any step in the workflow fails, immediately trigger a global error handler that sends a Slack error alert.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #46 — `wf-08262` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-07701` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 15 / 15
- **Active Triggers:** Earthquake Check Schedule (scheduleTrigger), Receive LINE Event (webhook)
- **Raw Schedule(s):** Earthquake Check Schedule: every 30 minutes
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 15 nodes | triggers: 2 event | branches: 3
Nodes:
- Earthquake Check Schedule (scheduleTrigger, every 30 minutes)
- Receive LINE Event (webhook [POST])
- Fetch Earthquake Information (httpRequest [GET], api.p2pquake.net)
- Get Latest Earthquake (limit)
- Get Last Earthquake ID (googleSheets)
- Is New Earthquake? (if, $('Get Latest Earthqu...!="Last Earthquak...)
- Get Employees (googleSheets)
- Is Employee in Affected Area? (if, Home Prefecture true)
- Send Safety Check to LINE (httpRequest [POST], api.line.me)
- Update Last Earthquake ID (googleSheets [update])
- Route LINE Message (switch)
- Register Employee (googleSheets [append])
- Update Status - Needs Help (googleSheets [update])
- Update Status - Other (googleSheets [update])
- Update Status - Safe (googleSheets [update])
Flow (event trigger):
- Earthquake Check Schedule -> Fetch Earthquake Information -> Get Latest Earthquake -> Get Last Earthquake ID -> Is New Earthquake?
- Receive LINE Event -> Route LINE Message
- Is New Earthquake?: [true] -> Get Employees -> Is Employee in Affected Area? | [false]: (none)
- Route LINE Message [0: $('Receive LINE Event... == 1] -> Update Status - Safe
- Route LINE Message [1: $('Receive LINE Event... == 2] -> Update Status - Needs Help
- Route LINE Message [2: $('Receive LINE Event... == 3] -> Update Status - Other
- Route LINE Message [3: fallback] -> Register Employee
- Is Employee in Affected Area?: [true] -> Send Safety Check to LINE -> Update Last Earthquake ID | [false]: (none)
```

- **concise_request:** Every 30 minutes, check P2PQuake for new earthquakes, send LINE safety checks to employees in affected areas, and track responses in Google Sheets.
- **detailed_request:** Every 30 minutes, check the P2PQuake API for new seismic events, compare against the last recorded earthquake ID in Google Sheets to avoid duplicates, retrieve employee data from Google Sheets, and send LINE safety check messages to employees in affected prefectures with seismic intensity 4 or higher. When a LINE message is received, route it to update the employee's status in Google Sheets as 'Safe', 'Needs Help', or 'Other', and register new employees if needed. Use Google Sheets to store and update earthquake IDs, employee responses, and status changes.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #47 — `wf-00947` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-00932` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 18 / 18
- **Active Triggers:** Pixril Dispatcher (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `Asia/Karachi`
- **Triage Risk Flags:** `timezone_omitted_or_mismatched(Asia/Karachi)`, `missing_provider_or_model(gpt)`

**Filtered Graph Digest:**
```text
Summary: 18 nodes | triggers: 1 interactive | timezone: Asia/Karachi | branches: 4 | merges: 1
Nodes:
- Pixril Dispatcher (formTrigger)
- Manual Dispatcher (code)
- Product vs Pitch Router (if, isCustomPitchSlot=="true")
- Generate Custom Pitch (code)
- Fetch All Agents (googleSheets)
- Smart Product Selector (code)
- Image URL Converter (code)
- AI Copywriter (openAi, gpt-4o)
- Approval Gate (wait, form)
- Check Approval (if, Decision=="Approve")
- Build Payloads (code)
- Is this a Pitch? (if, isPitch true)
- FB - Post Pitch (facebookGraphApi)
- Post to Facebook (facebookGraphApi)
- IG - Create Container (facebookGraphApi)
- IG - Publish Post (facebookGraphApi)
- Is this a Product? (if, $node["Build Payloads... false)
- Increment Post Count (googleSheets [update])
Flow (interactive trigger):
- Pixril Dispatcher -> Manual Dispatcher -> Product vs Pitch Router
- Product vs Pitch Router: [true] -> Generate Custom Pitch -> Image URL Converter | [false] -> Fetch All Agents -> Smart Product Selector -> Image URL Converter
- Image URL Converter (merge <- Generate Custom Pitch, Smart Product Selector) -> AI Copywriter -> Approval Gate -> Check Approval
- Check Approval: [true] -> Build Payloads -> Is this a Pitch? | [false]: (none)
- Is this a Pitch?: [true] -> FB - Post Pitch | [false] -> Post to Facebook -> IG - Create Container -> IG - Publish Post -> Is this a Product?
- Is this a Product?: [true] -> Increment Post Count | [false]: (none)
```

- **concise_request:** Trigger a form to generate and review social media posts for Facebook and Instagram using OpenAI, Google Sheets, and manual approval.
- **detailed_request:** Build a flow that triggers via a web form to generate and review social media posts for Facebook and Instagram using OpenAI, Google Sheets, and manual approval. When the form is submitted, the workflow checks if a custom pitch is selected. If so, it generates a pitch using OpenAI, otherwise, it selects the least-promoted product from Google Sheets. The workflow then converts image URLs and uses OpenAI to draft platform-specific copy. It pauses to send an approval form for review. If approved, it posts pitches to Facebook and products to Facebook and Instagram, updating the tracking sheet in Google Sheets with the post count. The workflow includes conditional branches for pitch vs. product, payload building, and platform-specific posting.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #48 — `wf-09267` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-08610` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 16 / 16
- **Active Triggers:** When Issue Opened in GitHub (githubTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 16 nodes | triggers: 1 event | branches: 2
Nodes:
- When Issue Opened in GitHub (githubTrigger [issues])
- Filter Opened Issues (code)
- Fetch Open GitHub Issues (github [repository:getIssues])
- Prepare Issue Data for AI (code)
- Post to Claude Duplicate Check (httpRequest [POST], api.anthropic.com)
- Extract Data from Claude JSON (code)
- Check If Duplicate Issue (if, duplicateOf true)
- Assign AI Labels to Issue (github [issue:edit])
- Tag Issue as Duplicate (github [issue:edit])
- Notify Duplicate in Comments (github [issue:createComment])
- Retrieve Original GitHub Issue (github [issue:get])
- Update Original Issue Summary (code)
- Revise Original Issue (github [issue:edit])
- Add Merge Info to Comments (github [issue:createComment])
- Determine Need for Repro Info (if, $('Extract Data from...=="true")
- Request Repro Steps in Comments (github [issue:createComment])
Flow (event trigger):
- When Issue Opened in GitHub -> Filter Opened Issues -> Fetch Open GitHub Issues -> Prepare Issue Data for AI -> Post to Claude Duplicate Check -> Extract Data from Claude JSON -> Check If Duplicate Issue
- Check If Duplicate Issue: [true] -> Tag Issue as Duplicate -> Notify Duplicate in Comments -> Retrieve Original GitHub Issue -> Update Original Issue Summary -> Revise Original Issue -> Add Merge Info to Comments | [false] -> Assign AI Labels to Issue -> Determine Need for Repro Info
- Determine Need for Repro Info: [true] -> Request Repro Steps in Comments | [false]: (none)
```

- **concise_request:** Trigger on new GitHub issues, use Claude Sonnet 4.5 to classify and deduplicate them, then apply labels or mark duplicates and notify users.
- **detailed_request:** Create an automation that triggers when a new GitHub issue is opened, filters for newly opened issues, fetches all open issues, prepares the new issue data for analysis, and sends it to Claude Sonnet 4.5 via an HTTP request to check for duplicates. Based on Claude’s JSON response, if the issue is a duplicate, mark it as such, link it to the original issue, and add a comment to notify the user. If not a duplicate, apply AI-selected labels. If the response indicates the need for reproduction steps, request them in a comment. The workflow should handle the original issue by updating its summary and adding merge information in comments.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #49 — `wf-07806` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-00469` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 9 / 9
- **Active Triggers:** 🚦 Start Workflow (Manual Trigger) (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 9 nodes | triggers: 1 manual | ai-subnodes: 5
Nodes:
- 🚦 Start Workflow (Manual Trigger) (manualTrigger)
- 🔗 Enter Reuters News URL (set)
- 🤖 Agent: Scrape Reuters News (agent)
- ✉️ Send Insights to Trends Team (Gmail) (gmail [send])
Flow (manual trigger):
- 🚦 Start Workflow (Manual Trigger) -> 🔗 Enter Reuters News URL -> 🤖 Agent: Scrape Reuters News -> ✉️ Send Insights to Trends Team (Gmail)
AI Attachments:
- 🤖 Agent: Scrape Reuters News <- lm: OpenAI Chat Model (OpenAI, gpt-4.1-mini), parser: Auto-fixing Output Parser (outputParserAutofixing) <- [lm: OpenAI Chat Model1 (OpenAI, gpt-4.1-mini), parser: 📦 Format Article as Structured Output (outputParserStructured)], tool: 🌐 MCP Client Tool (mcpClientTool [executeTool])
```

- **concise_request:** Manually trigger a workflow that uses an AI agent with OpenAI and Bright Data to scrape and summarize Reuters news articles about Hezbollah, then send the insights to the Trends Team via Gmail.
- **detailed_request:** Build a flow that starts with a manual trigger, where a user inputs a Reuters news article URL. The workflow then uses an AI agent to scrape the article using the MCP Client Tool, with the AI processing powered by the OpenAI gpt-4.1-mini model. The agent extracts structured data and summarizes key trends from the article. Once the summary is generated, the workflow sends the insights to the Trends Team via a Gmail email. The AI agent uses an auto-fixing output parser and a structured output parser to ensure the data is properly formatted. The entire process is automated and requires no additional steps beyond the initial URL input and final email delivery.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #50 — `wf-04450` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-04211` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 9 / 9
- **Active Triggers:** New Email with Attachment (gmailTrigger), Extraction Complete (docuPipeTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 9 nodes | triggers: 2 event
Nodes:
- New Email with Attachment (gmailTrigger, everyMinute)
- Extraction Complete (docuPipeTrigger)
- Label as Processing (gmail [message:addLabels])
- Get Extracted Data (docuPipe [extraction:getResult])
- Process Extraction Result (code)
- Add Metadata (set)
- Append Row to Spreadsheet (googleSheets)
- Upload Attachment & Extract Data (docuPipe [extraction:uploadAndExtract])
- Save Attachment to Drive (googleDrive [upload])
Flow (event trigger):
- New Email with Attachment -> Label as Processing -> Upload Attachment & Extract Data -> Save Attachment to Drive
- Extraction Complete -> Get Extracted Data -> Process Extraction Result -> Add Metadata -> Append Row to Spreadsheet
```

- **concise_request:** Trigger on new Gmail emails with attachments, upload them to DocuPipe for extraction, save the files to Google Drive, and append extracted data to a Google Sheet.
- **detailed_request:** Set up an automation that triggers whenever a new email with an attachment arrives in Gmail. Label the email as 'Processing' and upload the attachment to DocuPipe for extraction. Save the uploaded file to Google Drive, then wait for the DocuPipe extraction to complete. Once complete, retrieve the extracted data, process it with a custom code step, add metadata, and append the resulting row to a Google Sheet.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #51 — `wf-02173` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-01914` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 6 / 6
- **Active Triggers:** Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: every 10 minutes
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 6 nodes | triggers: 1 event | ai-subnodes: 1
Nodes:
- Schedule Trigger (scheduleTrigger, every 10 minutes)
- Pull News (httpRequest [GET], newsapi.org)
- AI Agent (agent)
- Email list (googleSheets)
- Send Mail (gmail [send])
Flow (event trigger):
- Schedule Trigger -> Pull News -> AI Agent -> Email list -> Send Mail
AI Attachments:
- AI Agent <- lm: OpenAI Chat Model (OpenAI, gpt-4o-mini)
```

- **concise_request:** Create an automation that triggers every 10 minutes to fetch news headlines from NewsAPI, summarize them using GPT-4, and send personalized email digests to a Gmail list via Google Sheets.
- **detailed_request:** Create an automation that triggers every 10 minutes to fetch the latest news headlines from NewsAPI, summarize them using the OpenAI Chat Model (GPT-4o-mini) via an AI Agent, retrieve subscriber details from a Google Sheets list, and send personalized email digests to each subscriber using Gmail. The workflow should run on a schedule, pull news data via an HTTP request to newsapi.org, process the data through an AI Agent to generate concise summaries, access the email list from Google Sheets, and send individual emails to each subscriber using the Gmail API. Ensure the summaries are generated using the specified AI model and that the email list is accessed and used correctly to send the digests.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #52 — `wf-05266` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-04911` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 11 / 11
- **Active Triggers:** Webhook Trigger (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 11 nodes | triggers: 1 event
Nodes:
- Webhook Trigger (webhook [POST], responseNode)
- Set Configuration (set)
- Get Current User (httpRequest [GET], api.calendly.com)
- Extract User (set)
- Get Event Types (httpRequest [GET], api.calendly.com)
- Select Event Type (set)
- Create Single-Use Link (httpRequest [POST], api.calendly.com)
- Build Personalized Link (set)
- Log to Google Sheets (googleSheets [append])
- Notify via Slack (slack [post])
- Respond to Webhook (respondToWebhook, json)
Flow (event trigger):
- Webhook Trigger -> Set Configuration -> Get Current User -> Extract User -> Get Event Types -> Select Event Type -> Create Single-Use Link -> Build Personalized Link -> Log to Google Sheets -> Notify via Slack -> Respond to Webhook
```

- **concise_request:** Create a workflow that generates personalized single-use Calendly links via HTTP webhook, logs data to Google Sheets, and sends Slack alerts.
- **detailed_request:** I need an automation that generates personalized single-use Calendly booking links when an HTTP POST request is received. The workflow should extract recipient and event data from the webhook, authenticate with Calendly, fetch the current user and active event types, select the requested or default event type, and create a single-use booking link. It should then build a personalized link, log the details to a Google Sheets spreadsheet, send a notification to a Slack channel, and respond to the webhook with a JSON confirmation. The workflow should not require any manual intervention and should handle all steps automatically.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #53 — `wf-02832` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-02734` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 9 / 9
- **Active Triggers:** New Channel Added (googleSheetsTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 9 nodes | triggers: 1 event
Nodes:
- New Channel Added (googleSheetsTrigger [rowAdded], everyMinute)
- Get info about channel (httpRequest [GET], www.googleapis.com)
- Get Channel Stats (httpRequest [GET], www.googleapis.com)
- Get Recent Video Views (httpRequest [GET], www.googleapis.com)
- Prepare views to sum (set)
- Sum Video Views (code)
- Get Channel Email (SerpAPI) (httpRequest [GET])
- Prepare Sheet Data (set)
- Update Channel Insights (googleSheets [update])
Flow (event trigger):
- New Channel Added -> Get info about channel -> Get Channel Stats -> Get Recent Video Views -> Prepare views to sum -> Sum Video Views -> Get Channel Email (SerpAPI) -> Prepare Sheet Data -> Update Channel Insights
```

- **concise_request:** Trigger on new YouTube channel entries in Google Sheets, fetch channel stats, recent video views, and email using HTTP requests, then update the sheet with the collected data.
- **detailed_request:** Build a flow that triggers whenever a new row is added to a Google Sheet, identifies the YouTube channel, fetches channel information and statistics from Google's API, retrieves recent video views, sums them using a code step, gets the channel email via SerpAPI, prepares the data, and updates the Google Sheet with the collected insights. The flow runs every minute and uses HTTP requests to interact with Google and SerpAPI services.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #54 — `wf-02317` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-02246` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 6 / 6
- **Active Triggers:** On form submission (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 6 nodes | triggers: 1 interactive
Nodes:
- On form submission (formTrigger)
- Get a Workflow (n8n [get])
- JSON to File (code)
- Upload Workflow (googleDrive)
- Delete a Workflow (n8n [delete])
- Send a text message (telegram)
Flow (interactive trigger):
- On form submission -> Get a Workflow -> JSON to File -> Upload Workflow -> Delete a Workflow -> Send a text message
```

- **concise_request:** I need an automation that triggers on a form submission, retrieves an n8n workflow, converts it to a JSON file, uploads it to Google Drive, deletes the workflow from n8n, and sends a confirmation message via Telegram.
- **detailed_request:** I need an automation that triggers when a user submits a form containing a workflow URL. The automation should extract the workflow ID from the URL, retrieve the full workflow JSON from n8n, convert that JSON into a UTF-8 encoded file, upload the file to Google Drive, delete the workflow from the n8n instance, and send a confirmation text message via Telegram. The workflow should follow this exact sequence: form submission trigger, retrieving the workflow, converting JSON to a file, uploading to Google Drive, deleting the workflow, and sending a message. The automation should not include any additional steps, error handling, or notifications beyond what is described.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #55 — `wf-00728` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-00716` | cov=`0.75` | retries=`0`)

- **Nodes (filtered / raw):** 12 / 12
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 12 nodes | triggers: 1 manual | branches: 3 | ai-subnodes: 1
Nodes:
- Manual trigger (manualTrigger)
- Fetch Raw Feedback Data (googleSheets)
- Analyze Feedback Quality (chainLlm)
- Validate AI Response (if, text!="undefined")
- Parse AI JSON Output (code)
- Calculate Weighted Quality Score (code)
- Log AI Errors (googleSheets [append])
- Save Scores to Spreadsheet (googleSheets [update])
- Check if Training Needed (if, Score < 50)
- Send Feedback Summary to Interviewer (slack [post])
- Send Training Recommendations (slack [post])
Flow (manual trigger):
- Manual trigger -> Fetch Raw Feedback Data -> Analyze Feedback Quality -> Validate AI Response
- Validate AI Response: [true] -> Parse AI JSON Output -> Calculate Weighted Quality Score | [false] -> Log AI Errors
- Calculate Weighted Quality Score -> [Send Feedback Summary to Interviewer, Save Scores to Spreadsheet, Check if Training Needed]
- Check if Training Needed: [true] -> Send Training Recommendations | [false]: (none)
AI Attachments:
- Analyze Feedback Quality <- lm: AI Quality Evaluator (GPT-4o1 (Azure OpenAI, gpt-4o-mini)
```

- **concise_request:** Trigger a manual workflow to fetch interview feedback from Google Sheets, analyze it with GPT-4o-mini, validate the response, calculate a quality score, log errors, save results, and send summaries and training alerts via Slack.
- **detailed_request:** Build a flow that starts with a manual trigger to fetch raw interview feedback data from a Google Sheet. Use GPT-4o-mini via Azure to analyze the feedback quality and return structured results. Validate the AI response to ensure it's not undefined, then parse the JSON output and calculate a weighted quality score. If the AI response is invalid, log the error to a Google Sheet. Save the calculated scores back to the spreadsheet, send a feedback summary to the interviewer via Slack, and check if the score is below 50 to determine if training is needed. If training is needed, send training recommendations to the interviewer via Slack.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #56 — `wf-08638` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-08050` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 10 / 10
- **Active Triggers:** Trigger workflow daily on set time (scheduleTrigger)
- **Raw Schedule(s):** Trigger workflow daily on set time: daily at 09:05
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 10 nodes | triggers: 1 event | ai-subnodes: 1
Nodes:
- Trigger workflow daily on set time (scheduleTrigger, daily at 09:05)
- Retrieve Google Sheet data (googleSheets)
- Perform HTTP Request to Jenkins Server for build numbers (httpRequest [GET])
- Extract the build number (html [extractHtmlContent])
- Perform HTTP Request with depth 2 to Jenkins Server (httpRequest [GET])
- Set the fields correctly for AI (set)
- Aggregate the data for AI processing (aggregate)
- Jenkins Report Analyzer (agent)
- Send the test results based on the MailingList (gmail [send])
Flow (event trigger):
- Trigger workflow daily on set time -> Retrieve Google Sheet data -> Perform HTTP Request to Jenkins Server for build numbers -> Extract the build number -> Perform HTTP Request with depth 2 to Jenkins Server -> Set the fields correctly for AI -> Aggregate the data for AI processing -> Jenkins Report Analyzer -> Send the test results based on the MailingList
AI Attachments:
- Jenkins Report Analyzer <- lm: Google Gemini Chat Model (Google Gemini)
```

- **concise_request:** Trigger daily at 09:05 to retrieve Google Sheets data, fetch Jenkins test reports, aggregate results, use Gemini AI to generate an HTML email summary, and send it via Gmail.
- **detailed_request:** Set up an automation that triggers daily at 09:05 to retrieve configuration data from a Google Sheet, which includes Jenkins base URL, environment, and feature class. Use this data to perform HTTP requests to the Jenkins server to fetch build numbers and detailed test reports. Extract the build number from the HTML response and make a second HTTP request with depth 2 to retrieve full test results. Set the fields correctly for processing, aggregate the data, and pass it to the Google Gemini Chat Model to generate a polished HTML email summary. Finally, send the generated email to the recipients listed in the Google Sheet using Gmail.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #57 — `wf-08998` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-08373` | cov=`0.5` | retries=`0`)

- **Nodes (filtered / raw):** 11 / 11
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 11 nodes | triggers: 1 manual | branches: 1 | merges: 1 | ai-subnodes: 1
Nodes:
- Manual trigger (manualTrigger)
- Set Config (set)
- Get Twitter Trends (httpRequest [POST])
- Reddit API (httpRequest [GET], oauth.reddit.com)
- Merge Data (merge)
- Aggregate Content (code)
- AI Agent (agent)
- Prepare Excel (code)
- Create Excel (spreadsheetFile [toFile])
- Microsoft SharePoint (microsoftSharePoint [upload])
Flow (manual trigger):
- Manual trigger -> Set Config
- Set Config -> [Reddit API, Get Twitter Trends]
- Reddit API -> Merge Data
- Get Twitter Trends -> Merge Data
- Merge Data (merge <- Get Twitter Trends, Reddit API) -> Aggregate Content -> AI Agent -> Prepare Excel -> Create Excel -> Microsoft SharePoint
AI Attachments:
- AI Agent <- lm: OpenAI Chat Model (OpenAI, gpt-4o)
```

- **concise_request:** Create a workflow that manually triggers, gathers Twitter and Reddit trends, merges them, analyzes with GPT-4o, prepares an Excel file, and uploads it to Microsoft SharePoint.
- **detailed_request:** Design an automation that manually triggers, collects trending data from Twitter via an HTTP request and from Reddit using its API, merges the data, aggregates and analyzes it using the OpenAI Chat Model (GPT-4o), prepares the results into an Excel file, and uploads the file to Microsoft SharePoint. The workflow should use a manual trigger to start the process, fetch Twitter trends with a POST request and Reddit trends with a GET request, merge the results, process the merged data with a custom script, analyze the content using the GPT-4o model, format the output into an Excel file, and finally upload the file to Microsoft SharePoint for storage and access.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #58 — `wf-02547` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-02460` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 15 / 15
- **Active Triggers:** When Executed by Another Workflow (executeWorkflowTrigger), Github MCP Server (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 15 nodes | triggers: 1 [mcp-server], 1 manual | branches: 1 | ai-subnodes: 3
Nodes:
- When Executed by Another Workflow (executeWorkflowTrigger)
- Github MCP Server (mcpTrigger)
- Operation (switch)
- Create Comment (github [createComment])
- Get Many Issues (github [repository])
- Get Single Issue (github [get])
- Get Comments (httpRequest [GET])
- Get Response (set)
- Simplify Comments (set)
- Aggregate Comments (aggregate)
- Simplify Issues (set)
- Aggregate Results (aggregate)
Flow (manual, [mcp-server] trigger):
- When Executed by Another Workflow -> Operation
- Github MCP Server
- Operation [0: getLatestIssues] -> Get Many Issues -> Simplify Issues -> Aggregate Results
- Operation [1: getIssueComments] -> Get Single Issue -> Get Comments -> Simplify Comments -> Aggregate Comments
- Operation [2: addIssueComment] -> Create Comment -> Get Response
AI Attachments:
- Github MCP Server <- tool: Add Issue Comment (toolWorkflow), tool: Get Issue Comments (toolWorkflow), tool: Get Latest Issues (toolWorkflow)
```

- **concise_request:** Create an automation that listens for MCP server requests to interact with GitHub, routing operations like getting latest issues, getting issue comments, and adding issue comments using GitHub and HTTP tools.
- **detailed_request:** Create an automation that listens for incoming requests via an MCP server trigger and routes them based on the requested operation. When the 'getLatestIssues' operation is requested, retrieve many issues from a GitHub repository, simplify the results, and aggregate them into a single response. When the 'getIssueComments' operation is requested, fetch a single issue, retrieve its comments via an HTTP request, simplify the comments, and aggregate them. When the 'addIssueComment' operation is requested, create a comment on a GitHub issue and return the response. Use the GitHub API for repository and issue-related actions, and HTTP requests for fetching comments. Ensure the workflow handles each operation branch separately and returns structured results.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #59 — `wf-06298` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-05863` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 14 / 14
- **Active Triggers:** Webhook (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 14 nodes | triggers: 1 event | ai-subnodes: 5
Nodes:
- Webhook (webhook [POST])
- Menu Agent (agent)
- Append row in sheet (googleSheets [append])
- Leftovers Agent (agent)
- Append row in sheet2 (googleSheets [append])
- Nutritionist Agent (agent)
- Append row in sheet1 (googleSheets [append])
- Post Agent (agent)
- Create Direct Message (twitter [directMessage])
Flow (event trigger):
- Webhook -> Menu Agent -> Append row in sheet -> Leftovers Agent -> Append row in sheet2 -> Nutritionist Agent -> Append row in sheet1 -> Post Agent -> Create Direct Message
AI Attachments:
- Menu Agent <- lm: OpenRouter Chat Model (OpenRouter), parser: Structured Output Parser (outputParserStructured)
- Leftovers Agent <- lm: OpenRouter Chat Model3 (OpenRouter)
- Nutritionist Agent <- lm: OpenRouter Chat Model2 (OpenRouter)
- Post Agent <- lm: OpenRouter Chat Model1 (OpenRouter)
```

- **concise_request:** Trigger a webhook to receive meal data, use AI agents to analyze menus, track costs, manage leftovers, log nutrition, and post social media updates directly to Twitter via Google Sheets.
- **detailed_request:** Set up an automation that triggers when a webhook receives new meal data. Use an AI agent called the Menu Agent, powered by the OpenRouter Chat Model, to parse the meal input and extract ingredient and cost details, then append this information to a Google Sheet. Next, use the Leftovers Agent, powered by the OpenRouter Chat Model3, to analyze leftovers and append the results to a second Google Sheet. Then, use the Nutritionist Agent, powered by the OpenRouter Chat Model2, to generate nutritional information and append it to a third Google Sheet. Finally, use the Post Agent, powered by the OpenRouter Chat Model1, to create a social media post about the nutrition insights and send it as a direct message to Twitter.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #60 — `wf-08559` (representative / `tier:intermediate` | tier=`intermediate` | cluster=`c-07979` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 7 / 7
- **Active Triggers:** n8n Form Trigger (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 7 nodes | triggers: 1 interactive | branches: 1
Nodes:
- n8n Form Trigger (formTrigger)
- Extracting Date and Time Fields from 'submittedAt' Field (code)
- Format the Fields (set)
- Airtable (airtable [create], table=tblZvKuOMmtHnv5TH)
- Gmail (gmail [send])
- Google Sheets (googleSheets [append])
- Gmail1 (gmail [send])
Flow (interactive trigger):
- n8n Form Trigger -> Extracting Date and Time Fields from 'submittedAt' Field -> Format the Fields
- Format the Fields -> [Google Sheets, Airtable]
- Google Sheets -> Gmail1
- Airtable -> Gmail
```

- **concise_request:** When a form is submitted, extract and format the data, then append it to Google Sheets and Airtable, and send personalized emails to the submitter.
- **detailed_request:** Automatically fetch form submissions from an n8n form, extract and format the date and time from the 'submittedAt' field, and standardize the data fields. Then append the formatted data to a Google Sheet and create a new record in an Airtable table. After successfully storing the data, send a personalized email to the form submitter using Gmail. If there are any issues during the process, such as failed email delivery or data storage errors, the workflow should stop and not proceed further.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #61 — `wf-09362` (representative / `tier:complex` | tier=`complex` | cluster=`c-08699` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 9 / 9
- **Active Triggers:** Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: weekly
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 9 nodes | triggers: 1 event | branches: 1 | merges: 1 | loops: 1
Nodes:
- Schedule Trigger (scheduleTrigger, weekly)
- HubSpot Get Companies (hubspot [company:getAll])
- Filter Best (function)
- Extract Domain (function)
- Loop Over Items (splitInBatches)
- HTTP Request (httpRequest [POST], api.companyenrich.com)
- Split Out (splitOut)
- Edit Fields1 (set)
- Append or update row in sheet (googleSheets [appendOrUpdate])
Flow (event trigger):
- Schedule Trigger -> HubSpot Get Companies -> Filter Best -> Extract Domain -> Loop Over Items
- Loop Over Items (merge <- Extract Domain, Append or update row in sheet) [loop] -> HTTP Request -> Split Out -> Edit Fields1 -> Append or update row in sheet -> Loop Over Items (loop back)
```

- **concise_request:** Every week, fetch HubSpot companies, select top revenue ones, extract domains, use CompanyEnrich to find lookalike companies, and append results to a Google Sheet.
- **detailed_request:** Every week at the scheduled time, fetch all companies from HubSpot, filter to keep only the top percentage by annual revenue, extract the domain from each selected company, and loop through each domain individually. For each domain, send it to the CompanyEnrich API at api.companyenrich.com to retrieve a list of similar companies. Split the results, edit the fields as needed, and append or update the resulting rows in a Google Sheet. Continue looping until all domains have been processed and their lookalike companies have been recorded in the sheet.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #62 — `wf-06448` (representative / `tier:complex` | tier=`complex` | cluster=`c-06005` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 20 / 20
- **Active Triggers:** Daily Schedule (scheduleTrigger), Webhook Trigger (webhook)
- **Raw Schedule(s):** Daily Schedule: daily at 09:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 20 nodes | triggers: 2 event | branches: 3 | merges: 2 | loops: 1
Nodes:
- Daily Schedule (scheduleTrigger, daily at 09:00)
- Webhook Trigger (webhook [POST], responseNode)
- Merge Triggers (merge)
- Get NASA Asteroid Data (nasa [asteroidNeoFeed])
- Analyze Asteroid Threats (code)
- Check for Hazardous Objects (if, hazardous_count > 0)
- Configure Regional Search (code)
- Create All-Clear Status (code)
- Loop Over Regions (splitInBatches)
- Search Regional News (apify)
- Aggregate All News (aggregate)
- AI Fact-Check Analysis (openAi, gpt-4o-mini)
- Parse AI Response (code)
- Generate Visualization Charts (code)
- Format Multi-Channel Messages (code)
- Send Discord Alert (discord)
- Send Email Alert (emailSend)
- Log to Google Sheets (googleSheets [append])
- Webhook Response (respondToWebhook, json)
- Send Slack Alert (slack [post])
Flow (event trigger):
- Daily Schedule -> Merge Triggers
- Webhook Trigger -> Merge Triggers
- Merge Triggers (merge <- Daily Schedule, Webhook Trigger) -> Get NASA Asteroid Data -> Analyze Asteroid Threats -> Check for Hazardous Objects
- Check for Hazardous Objects: [true] -> Configure Regional Search -> Loop Over Regions | [false] -> Create All-Clear Status
- Loop Over Regions (merge <- Configure Regional Search, Search Regional News) [done] -> Aggregate All News -> AI Fact-Check Analysis -> Parse AI Response -> Generate Visualization Charts -> Format Multi-Channel Messages
- Loop Over Regions [loop] -> Search Regional News -> Loop Over Regions (loop back)
- Format Multi-Channel Messages -> [Send Slack Alert, Send Discord Alert, Send Email Alert, Webhook Response, Log to Google Sheets]
```

- **concise_request:** Every day at 09:00, fetch NASA asteroid data, check for threats, analyze news from US, Japan, and EU/UK regions using AI fact-checking, and send alerts via Slack, Discord, Email, and log to Google Sheets.
- **detailed_request:** Every day at 09:00, fetch NASA asteroid data, check for threats, analyze news from US, Japan, and EU/UK regions using AI fact-checking, and send alerts via Slack, Discord, Email, and log to Google Sheets. The workflow starts with a daily schedule trigger at 09:00 and a webhook trigger. It merges both triggers and fetches asteroid data from NASA. It then analyzes the data to check if any hazardous objects are present. If hazardous objects are found, it configures a regional search for news in the US, Japan, and EU/UK, looping over each region to search for news using Apify. The news is aggregated, and AI fact-checking is performed using OpenAI's GPT-4o-mini model to compare media reports against NASA data. The AI response is parsed, charts are generated, and messages are formatted for multi-channel distribution. Alerts are sent via Slack, Discord, and Email, and results are logged to Google Sheets. If no hazardous objects are found, it creates an all-clear status and ends the workflow.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #63 — `wf-04146` (representative / `tier:complex` | tier=`complex` | cluster=`c-03930` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 12 / 12
- **Active Triggers:** People Finder Form (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 12 nodes | triggers: 1 interactive | branches: 1 | merges: 1 | loops: 1
Nodes:
- People Finder Form (formTrigger)
- Configure Search Defaults (set)
- Submit People Finder Job (httpRequest [POST], app.scrapercity.com)
- Store Run ID (set)
- Loop Controller (splitInBatches)
- Wait 60 Seconds Before Poll (wait)
- Check Scrape Job Status (httpRequest [GET], app.scrapercity.com)
- Is Scrape Complete? (if, status=="SUCCEEDED")
- Download Enriched Results (httpRequest [GET], app.scrapercity.com)
- Parse and Format Records (code)
- Remove Duplicate People (removeDuplicates)
- Save Person Record to Notion (notion [databasePage:create])
Flow (interactive trigger):
- People Finder Form -> Configure Search Defaults -> Submit People Finder Job -> Store Run ID -> Loop Controller
- Loop Controller (merge <- Store Run ID, Is Scrape Complete?) -> Wait 60 Seconds Before Poll -> Check Scrape Job Status -> Is Scrape Complete?
- Is Scrape Complete?: [true] -> Download Enriched Results -> Parse and Format Records -> Remove Duplicate People -> Save Person Record to Notion | [false] -> Loop Controller (loop back)
```

- **concise_request:** When a new form submission arrives, use ScraperCity's People Finder API to enrich the data, wait for the job to complete, deduplicate the results, and save them to a Notion database.
- **detailed_request:** When a new form submission arrives, use ScraperCity's People Finder API to enrich the data, wait for the job to complete, deduplicate the results, and save them to a Notion database. The workflow starts by receiving a person search request through an n8n form, which includes a full name and email. The form data is then configured with default search parameters and submitted to ScraperCity's People Finder API via an HTTP POST request. The response includes a run ID, which is stored for tracking. The workflow enters a loop where it waits 60 seconds before polling the ScraperCity API to check the job status. If the job status is 'SUCCEEDED', the enriched results are downloaded, parsed, and formatted into records. Duplicate entries are removed, and the final records are saved to a Notion database. If the job is not yet complete, the loop continues until the job finishes.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #64 — `wf-04385` (representative / `tier:complex` | tier=`complex` | cluster=`c-04150` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 13 / 13
- **Active Triggers:** On TikTok URL Submission (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 13 nodes | triggers: 1 interactive | branches: 2 | merges: 2 | loops: 2
Nodes:
- On TikTok URL Submission (formTrigger)
- Download & Detect Scenes (renderio [downloadAndProcessMedia])
- Wait 5 Seconds for Detection (wait)
- Verify Scene Detection Status (renderio [get])
- If Scenes Detected (if, status!="PROCESSING" and status!="QUEUED"...)
- Extract Initial Scene Cut (code)
- Execute Visual Hook Split (httpRequest [POST], renderio.dev)
- Wait 10 Seconds for Detect Retry (wait)
- Wait 5 Seconds for Split (wait)
- Verify Split Execution Status (renderio [get])
- If Split Successful (if, status!="PROCESSING" and status!="QUEUED"...)
- Show Hook Download Link (form [completion])
- Wait 10 Seconds for Split Retry (wait)
Flow (interactive trigger):
- On TikTok URL Submission -> Download & Detect Scenes -> Wait 5 Seconds for Detection -> Verify Scene Detection Status
- Verify Scene Detection Status (merge <- Wait 5 Seconds for Detection, Wait 10 Seconds for Detect...) -> If Scenes Detected
- If Scenes Detected: [true] -> Extract Initial Scene Cut -> Execute Visual Hook Split -> Wait 5 Seconds for Split -> Verify Split Execution Status | [false] -> Wait 10 Seconds for Detect Retry -> Verify Scene Detection Status (loop back)
- Verify Split Execution Status (merge <- Wait 5 Seconds for Split, Wait 10 Seconds for Split R...) -> If Split Successful
- If Split Successful: [true] -> Show Hook Download Link | [false] -> Wait 10 Seconds for Split Retry -> Verify Split Execution Status (loop back)
```

- **concise_request:** Trigger on TikTok URL submission, use Renderio to detect scenes, split video, and show download link when completed.
- **detailed_request:** I need an automation that triggers when a user submits a TikTok URL. The workflow should download the video and use Renderio to detect scenes. After waiting 5 seconds, it should check the detection status and retry if needed. Once scenes are detected, it should extract the initial scene cut and send a POST request to renderio.dev to split the video. The workflow should wait 5 seconds, check the split status, and retry if necessary. When the split is successful, it should display the download link for the hook. The automation should include loops for retrying detection and splitting processes and ensure the final download link is shown upon completion.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #65 — `wf-08285` (representative / `tier:complex` | tier=`complex` | cluster=`c-07723` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 13 / 17
- **Active Triggers:** When 7am Daily (scheduleTrigger)
- **Raw Schedule(s):** When 7am Daily: cron '0 7 * * *'
- **Timezone:** `none`
- **Triage Risk Flags:** `incomplete_schedule(cron '0 7 * * *')`

**Filtered Graph Digest:**
```text
Summary: 13 nodes | triggers: 1 event | branches: 2 | merges: 2 | loops: 1 | ai-subnodes: 1
Nodes:
- When 7am Daily (scheduleTrigger, cron '0 7 * * *')
- Workflow Config (set)
- Query Snowflake DB (snowflake [executeQuery])
- If Low Stock Exists (if, $input.all().length > 0)
- Group Items by Supplier (code)
- Build Email Draft (chainLlm)
- Convert Markdown to HTML (markdown)
- Check Configured Doc ID (if, $('Set Supplier Detai... notEmpty)
- Log to Google Docs (googleDocs [update])
- Send Reorder Email (microsoftOutlook)
- Loop Over Suppliers (splitInBatches)
- Set Supplier Details (set)
Flow (event trigger):
- When 7am Daily -> Workflow Config -> Query Snowflake DB -> If Low Stock Exists
- If Low Stock Exists: [true] -> Group Items by Supplier -> Loop Over Suppliers | [false]: (none)
- Loop Over Suppliers (merge <- Group Items by Supplier, Send Reorder Email) -> Set Supplier Details -> Build Email Draft -> Convert Markdown to HTML -> Check Configured Doc ID
- Check Configured Doc ID: [true] -> Log to Google Docs -> Send Reorder Email | [false] -> Send Reorder Email
- Send Reorder Email (merge <- Check Configured Doc ID, Log to Google Docs) -> Loop Over Suppliers (loop back)
AI Attachments:
- Build Email Draft <- lm: Claude Email Generation (Anthropic, claude-sonnet-4-6)
```

- **concise_request:** Every day at 07:00 Helsinki time, query Snowflake for low-stock items, group by supplier, generate reorder emails with Claude, convert to HTML, log to Google Docs if configured, and send via Outlook.
- **detailed_request:** Every day at 07:00 Helsinki time, query Snowflake for inventory items below reorder thresholds. If low-stock items exist, group them by supplier and loop through each vendor. For each supplier, generate a professional reorder email using Claude, convert the email content to HTML, and check if a Google Docs audit trail is configured. If configured, log the activity to Google Docs. Then, send the reorder email via Microsoft Outlook. Continue this process for each supplier until all have been handled. If no low-stock items are found, the workflow exits cleanly without further action.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #66 — `wf-06963` (representative / `tier:complex` | tier=`complex` | cluster=`c-06495` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 10 / 10
- **Active Triggers:** Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: Mon
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 10 nodes | triggers: 1 event | branches: 1 | merges: 2 | loops: 1
Nodes:
- Schedule Trigger (scheduleTrigger, Mon)
- Read Competitors (googleSheets)
- Loop Over Competitors (splitInBatches)
- Search Facebook Ads (adyntel)
- Search Google Ads (adyntel [googleAds])
- Search LinkedIn Ads (adyntel [linkedInAds])
- Merge All Platform Results (merge, combine)
- Extract Timeline (code)
- Parse & Build Rows (code)
- Append to Launch Calendar (googleSheets [append])
Flow (event trigger):
- Schedule Trigger -> Read Competitors -> Loop Over Competitors
- Loop Over Competitors (merge <- Read Competitors, Append to Launch Calendar) [loop] -> [Search Facebook Ads, Search Google Ads, Search LinkedIn Ads]
- Search Facebook Ads -> Merge All Platform Results
- Search Google Ads -> Merge All Platform Results
- Search LinkedIn Ads -> Merge All Platform Results
- Merge All Platform Results (merge <- Search Facebook Ads, Search Google Ads, Search LinkedIn Ads) -> Extract Timeline -> Parse & Build Rows -> Append to Launch Calendar -> Loop Over Competitors (loop back)
```

- **concise_request:** I need an automation that runs weekly on Monday, reads competitor data from Google Sheets, searches ads on Facebook, Google, and LinkedIn using Adyntel, builds a timeline with AI, and appends predictions to a launch calendar in Google Sheets.
- **detailed_request:** I need an automation that runs every Monday, reads a list of competitors from a Google Sheets document, loops through each competitor, and uses Adyntel to search for their ads on Facebook, Google, and LinkedIn. The results from all platforms are merged, and then a code step extracts a timeline of ad activity. Another code step parses this timeline and builds formatted rows, which are then appended to a launch calendar in the same Google Sheets document. This process loops back to continue with the next competitor in the list until all competitors are processed.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #67 — `wf-01334` (representative / `tier:complex` | tier=`complex` | cluster=`c-01312` | cov=`0.6667` | retries=`1`)

- **Nodes (filtered / raw):** 16 / 16
- **Active Triggers:** Manual trigger (manualTrigger), Webhook (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 16 nodes | triggers: 1 event, 1 manual | branches: 2 | merges: 1 | loops: 1
Nodes:
- Manual trigger (manualTrigger)
- Webhook (webhook [POST])
- Search Company (airtable [search], table=tblZvVs5HurZQdK2u)
- Edit Fields1 (set)
- Search Interaction (airtable [search], table=tblgenUgOs4nZEiZY)
- Switch (switch)
- Search Company2 (airtable [search], table=tblZvVs5HurZQdK2u)
- Update Clicked (airtable [update], table=tblx5NMTFT6XeRgZJ)
- Update Company (airtable [update], table=tblZvVs5HurZQdK2u)
- Update Delivred (airtable [update], table=tblx5NMTFT6XeRgZJ)
- Update Opened (airtable [update], table=tblx5NMTFT6XeRgZJ)
- Loop Over Items (splitInBatches)
- Send an email with an existing Template (sendInBlue [sendTemplate])
- Edit Fields (set)
- Create Interaction (airtable [create], table=tblgenUgOs4nZEiZY)
- Wait (wait)
Flow (manual, event trigger):
- Manual trigger -> Search Company -> Loop Over Items
- Webhook -> Edit Fields1 -> Search Interaction -> Switch
- Loop Over Items (merge <- Search Company, Wait) [loop] -> Send an email with an existing Template -> Edit Fields -> Create Interaction -> Wait -> Loop Over Items (loop back)
- Switch [0: Delivred Email] -> Update Delivred
- Switch [1: Opened Email] -> Update Opened
- Switch [2: Clicked Email] -> Update Clicked
- Switch [3: fallback] -> Search Company2 -> Update Company
```

- **concise_request:** Trigger a manual workflow to send marketing emails via Brevo using Airtable CRM data, track events like delivery, open, and click, and update Airtable records accordingly.
- **detailed_request:** Build a flow that starts with a manual trigger to retrieve eligible contacts from an Airtable company table, then sends personalized marketing emails using Brevo templates. The flow should batch and schedule email sends, log interactions in Airtable, and update CRM records with event tracking data like delivery, open, and click events. Additionally, the flow should listen for webhook events from Brevo, process them through conditional branches, and update relevant Airtable records. If an event doesn't match delivery, open, or click categories, it should search for the company in Airtable and update its information. Ensure the flow includes a loop for handling batches of items and waits for specific intervals as needed.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #68 — `wf-00311` (representative / `tier:complex` | tier=`complex` | cluster=`c-00309` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 12 / 14
- **Active Triggers:** When chat message received (chatTrigger), Triggered on Restaurant Chat workflow (executeWorkflowTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** `potential_invented_side_effect(noOp/dead-error)`

**Filtered Graph Digest:**
```text
Summary: 12 nodes | triggers: 1 interactive, 1 manual | branches: 1 | ai-subnodes: 4
Nodes:
- When chat message received (chatTrigger)
- Triggered on Restaurant Chat workflow (executeWorkflowTrigger)
- Information Extractor (informationExtractor)
- AI Agent (agent)
- If (if, parameters.extract empty)
- Code (code, python)
- Loop Over Items (splitInBatches)
- Google Sheets (googleSheets [append])
Flow (interactive, manual trigger):
- When chat message received -> AI Agent
- Triggered on Restaurant Chat workflow -> Information Extractor -> If
- If: [true]: (none) | [false] -> Code -> Loop Over Items -> Google Sheets
AI Attachments:
- Information Extractor <- lm: OpenAI Chat Model1 (OpenAI, gpt-4o-mini)
- AI Agent <- lm: OpenAI Chat Model (OpenAI, gpt-4o-mini), memory: Last 5 conversations Memory (memoryBufferWindow), tool: Call n8n Workflow Tool (toolWorkflow)
```

- **concise_request:** When a user sends a chat message or a workflow is manually triggered, use GPT-4o to extract and verify restaurant orders, then log them to Google Sheets.
- **detailed_request:** When a user sends a chat message, use the AI Agent powered by GPT-4o to manage the conversation and extract order details. If the information is not extracted properly, run a Python script to refine the data. Then, split the order into individual items and append them to a Google Sheets document as a sales log. Additionally, when the Restaurant Chat workflow is manually triggered, use the Information Extractor with GPT-4o to extract structured order information. If the extraction fails, run a Python script to handle the error, split the order items, and log them to Google Sheets. The AI Agent uses memory of the last 5 conversations and can call other workflows as needed.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #69 — `wf-09681` (representative / `tier:complex` | tier=`complex` | cluster=`c-08979` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 9 / 9
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 9 nodes | triggers: 1 manual | branches: 1 | merges: 1 | loops: 1
Nodes:
- Manual trigger (manualTrigger)
- Get Instagram accounts (googleSheets)
- Loop Over Items (splitInBatches)
- Fetch Instagram Account Data (apify [Actor tasks:Run task])
- Get Instagram Account Data (apify [Datasets:Get items])
- Fetch Image of latest post (httpRequest [GET])
- Analyze image (openAi [image:analyze], gpt-4o)
- Generate Personalized DM (openAi, gpt-5, jsonOutput)
- Add message to Account (googleSheets [appendOrUpdate])
Flow (manual trigger):
- Manual trigger -> Get Instagram accounts -> Loop Over Items
- Loop Over Items (merge <- Get Instagram accounts, Add message to Account) [loop] -> Fetch Instagram Account Data -> Get Instagram Account Data -> Fetch Image of latest post -> Analyze image -> Generate Personalized DM -> Add message to Account -> Loop Over Items (loop back)
```

- **concise_request:** Manually trigger a workflow that reads Instagram account data from Google Sheets, loops through batches, scrapes Instagram data, analyzes images with OpenAI, generates personalized DMs with GPT-5, and updates the Google Sheet with the messages.
- **detailed_request:** Set up an automation that manually triggers when I start it, reads Instagram account data from a Google Sheet, splits the data into batches, and processes each batch sequentially. For each account, fetch Instagram account data using an Apify task, retrieve the image of the latest post via HTTP request, analyze the image using OpenAI's GPT-4o model, generate a personalized Instagram Direct Message using OpenAI's GPT-5 model, and append the generated message back to the original Google Sheet. The workflow should loop through all batches until all accounts are processed.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #70 — `wf-03369` (representative / `tier:complex` | tier=`complex` | cluster=`c-03207` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 33 / 33
- **Active Triggers:** Manual trigger (manualTrigger), Daily Schedule (scheduleTrigger)
- **Raw Schedule(s):** Daily Schedule: every 24 hours
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 33 nodes | triggers: 1 event, 1 manual | branches: 1 | merges: 2 | ai-subnodes: 3
Flow (manual, event trigger, compressed):
- Manual trigger (manualTrigger) -> Set Config
- Daily Schedule (scheduleTrigger, every 24 hours) -> Set Config
- Set Config (set) (merge <- Manual trigger, Daily Schedule) -> Read Performance Log (googleSheets) -> Filter Posts for Stats (code) -> Get Post Analytics (httpRequest [GET], api.upload-post.com) -> Extract Stats (code) -> Update Stats (googleSheets [update]) -> Aggregate (aggregate) -> Get Profile Analytics (httpRequest [GET], api.upload-post.com) -> Read Agent Skill (googleSheets) -> Read Fresh Data (googleSheets) -> Prepare Context (code) -> Strategy Agent (agent) -> Set Vars (set)
- Set Vars (set) -> [Generate Image 1, Generate Image 2, Generate Image 3, Generate Image 4]
- Generate Image 1 (httpRequest [POST], fal.run) -> Extract URL 1 (splitOut) -> Merge Images
- Generate Image 2 (httpRequest [POST], fal.run) -> Extract URL 2 (splitOut) -> Merge Images
- Generate Image 3 (httpRequest [POST], fal.run) -> Extract URL 3 (splitOut) -> Merge Images
- Generate Image 4 (httpRequest [POST], fal.run) -> Extract URL 4 (splitOut) -> Merge Images
- Merge Images (merge) (merge <- Extract URL 1, Extract URL 2, Extract URL 3, Extract URL 4) -> Aggregate Images (aggregate) -> Generate Description (openAi, gpt-4.1) -> Upload to TikTok (uploadPost) -> Log to Sheets (googleSheets [append]) -> Update Skill (openAi, gpt-4.1) -> Write Skill (googleSheets [appendOrUpdate])
AI Providers & Models:
- Google Gemini: gemini-3.1-pro-preview
AI Attachments:
- Strategy Agent <- lm: Gemini 2.5 Pro (Google Gemini, gemini-3.1-pro-preview), parser: Output Parser (outputParserStructured), tool: Think Tool (toolThink)
```

- **concise_request:** Create an automation that triggers manually or daily to read TikTok posts from Google Sheets, fetch analytics, generate images with Gemini and fal.ai, write TikTok descriptions with GPT-4.1, and publish to TikTok while updating the sheet and skill file.
- **detailed_request:** Create an automation that triggers manually or runs every 24 hours to read TikTok posts from a Google Sheet, fetch fresh analytics via the Upload Post API, update the sheet with views and likes, read accumulated agent skills from the sheet, use Gemini 2.5 Pro to create an optimized carousel strategy based on all past data and skills, generate four 9:16 images with text via fal.ai, use GPT-4.1 to write TikTok descriptions, publish the carousel to TikTok via Upload Post, log the new post to the sheet, and use GPT-4.1 to analyze all data and update the skill file in the sheet.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #71 — `wf-05959` (representative / `tier:complex` | tier=`complex` | cluster=`c-05539` | cov=`0.6667` | retries=`0`)

- **Nodes (filtered / raw):** 39 / 39
- **Active Triggers:** MCP Gmail Trigger (mcpTrigger), MCP Calendar Trigger (mcpTrigger), MCP Docs Trigger (mcpTrigger), MCP Drive Trigger (mcpTrigger), MCP Sheet Trigger (mcpTrigger), MCP Slides Trigger (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 39 nodes | triggers: 6 [mcp-server] | ai-subnodes: 33
Triggers:
- [mcp-server] MCP Gmail Trigger (mcpTrigger)
- [mcp-server] MCP Calendar Trigger (mcpTrigger)
- [mcp-server] MCP Docs Trigger (mcpTrigger)
- [mcp-server] MCP Drive Trigger (mcpTrigger)
- [mcp-server] MCP Sheet Trigger (mcpTrigger)
- [mcp-server] MCP Slides Trigger (mcpTrigger)
Services: gmailTool [addLabels/draft/draft:delete] x10; googleSheetsTool [appendOrUpdate/clear/create] x6; googleCalendarTool [delete/get/calendar] x5; googleDriveTool [createFromText/download/drive:list] x5; googleSlidesTool [get/getSlides/replaceText] x4; googleDocsTool [get/update] x3
AI Attachments:
- MCP Gmail Trigger <- tool: Add label to message in Gmail (gmailTool [addLabels]), tool: Create a draft in Gmail (gmailTool [draft]), tool: Delete a...
- MCP Calendar Trigger <- tool: Create an event in Google Calendar (googleCalendarTool), tool: Delete an event in Google Calendar (googleCalendarTool [de...
- MCP Docs Trigger <- tool: Create a document in Google Docs (googleDocsTool), tool: Get a document in Google Docs (googleDocsTool [get]), tool: Upda...
- MCP Drive Trigger <- tool: Create file from text in Google Drive (googleDriveTool [createFromText]), tool: Download file in Google Drive (googleDriv...
- MCP Sheet Trigger <- tool: Append or update row in sheet in Google Sheets (googleSheetsTool [appendOrUpdate]), tool: Clear sheet in Google Sheets (g...
- MCP Slides Trigger <- tool: Create a presentation in Google Slides (googleSlidesTool), tool: Get a presentation in Google Slides (googleSlidesTool [g...
Terminal Outputs:
- MCP Gmail Trigger (mcpTrigger)
- MCP Calendar Trigger (mcpTrigger)
- MCP Docs Trigger (mcpTrigger)
- MCP Drive Trigger (mcpTrigger)
- MCP Sheet Trigger (mcpTrigger)
... [truncated]
```

- **concise_request:** Create an automation with MCP server triggers for Gmail, Calendar, Docs, Drive, Sheets, and Slides that use Google Workspace tools to handle email, events, documents, files, and presentations based on AI agent requests.
- **detailed_request:** Build a flow that exposes an MCP server with six triggers for Gmail, Calendar, Docs, Drive, Sheets, and Slides. Each trigger should listen for AI agent requests and use corresponding Google Workspace tools to perform actions like adding labels to emails, creating calendar events, generating documents, creating files in Drive, updating sheets, and managing presentations. The Gmail trigger should handle actions like adding labels, creating drafts, and deleting messages. The Calendar trigger should create or delete events. The Docs trigger should create, retrieve, or update documents. The Drive trigger should create files from text or download files. The Sheets trigger should append or update rows and clear sheets. The Slides trigger should create, retrieve, or replace text in presentations. Ensure all actions are performed securely and programmatically through the MCP bridge.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #72 — `wf-03016` (representative / `tier:complex` | tier=`complex` | cluster=`c-02892` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 16 / 16
- **Active Triggers:** Get Newsletter (gmailTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 16 nodes | triggers: 1 event | branches: 2 | merges: 1 | loops: 2
Nodes:
- Get Newsletter (gmailTrigger, everyMinute)
- Generate Dialogue Script (openAi, gpt-4o-mini)
- Split script (code)
- Loop Over Items (splitInBatches)
- Function Node – Clean Segment (code)
- If (if, cleanedText contains voice1:)
- Function Node – Prepare Text for TTS (code)
- Function Node – Prepare Text for TTS1 (code)
- Function Node – Prepare Text for TTS - Voice 1 (httpRequest [POST], api.elevenlabs.io)
- Function Node – Prepare Text for TTS - Voice 2 (httpRequest [POST], api.elevenlabs.io)
- Save Audio Chucks (readWriteFile [write])
- Generate `concat_list.txt` (code)
- Save concat_list (readWriteFile [write])
- Join audio chucks and delete all files (executeCommand)
- read final_merged (readWriteFile)
- Send audio (gmail [send])
Flow (event trigger):
- Get Newsletter -> Generate Dialogue Script -> Split script -> Loop Over Items
- Loop Over Items (merge <- Split script, Function Node – Prepare Tex..., Function Node – Prepare Tex...) [done] -> Save Audio Chucks -> Generate `concat_list.txt` -> Save concat_list -> Join audio chucks and delete all files -> read final_merged -> Send audio
- Loop Over Items [loop] -> Function Node – Clean Segment -> If
- If: [true] -> Function Node – Prepare Text for TTS -> Function Node – Prepare Text for TTS - Voice 1 -> Loop Over Items (loop back) | [false] -> Function Node – Prepare Text for TTS1 -> Function Node – Prepare Text for TTS - Voice 2 -> Loop Over Items (loop back)
```

- **concise_request:** When a new newsletter email arrives, use GPT-4o Mini to generate a dialogue script, split it into segments, convert each segment to speech with ElevenLabs, and send the final merged audio file via email.
- **detailed_request:** When a new unread newsletter email is received via Gmail, automatically generate a conversational dialogue script between two AI voices using GPT-4o Mini. Split the script into segments, process each segment to determine which AI voice should speak, convert each segment to speech using ElevenLabs API, merge the audio files, and send the final podcast via email. The workflow runs every minute and processes each newsletter individually. It splits the script into segments, cleans each segment, determines which voice to use, prepares the text for TTS, converts it to audio, saves the audio chunks, generates a list of audio files, merges them into a single file, and deletes the temporary files before sending the final merged audio file via Gmail.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #73 — `wf-06188` (representative / `tier:complex` | tier=`complex` | cluster=`c-05755` | cov=`0.8` | retries=`0`)

- **Nodes (filtered / raw):** 19 / 20
- **Active Triggers:** WhatsApp Trigger (whatsAppTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** `missing_provider_or_model(gpt)`

**Filtered Graph Digest:**
```text
Summary: 19 nodes | triggers: 1 event | branches: 3 | merges: 1 | ai-subnodes: 4
Nodes:
- WhatsApp Trigger (whatsAppTrigger)
- Split Out (splitOut)
- Switch (switch)
- Edit Fields (set)
- WhatsApp Business Cloud (whatsApp [media:mediaUrlGet])
- HTTP Request (httpRequest [GET])
- OpenAI (openAi [audio:transcribe])
- Edit Fields1 (set)
- Email Agent (agent)
- If (if, $('WhatsApp Trigger')...=="audio")
- OpenAI1 (openAi [audio])
- Code (code)
- WhatsApp Business Cloud1 (whatsApp [send])
- WhatsApp Business Cloud2 (whatsApp [media])
- WhatsApp Business Cloud3 (whatsApp [send])
Flow (event trigger):
- WhatsApp Trigger -> Split Out -> Switch
- Switch [0: voice] -> WhatsApp Business Cloud -> HTTP Request -> OpenAI -> Edit Fields1
- Switch [1: text] -> Edit Fields -> Edit Fields1
- Edit Fields1 (merge <- Edit Fields, OpenAI) -> Email Agent
- Email Agent [out0] -> If
- Email Agent [out1] -> If
- If: [true] -> OpenAI1 -> Code -> WhatsApp Business Cloud2 -> WhatsApp Business Cloud3 | [false] -> WhatsApp Business Cloud1
AI Attachments:
- Email Agent <- lm: OpenAI Chat Model (OpenAI, gpt-4-turbo-preview), tool: Get Email (airtableTool [search]), tool: Create Draft (gmailTool [draft]), tool: Send Email (gmailTool)
```

- **concise_request:** Trigger on WhatsApp messages, use AI to analyze intent, manage emails via Gmail, and respond with voice or text via WhatsApp.
- **detailed_request:** Build a flow that triggers on incoming WhatsApp messages, splits the flow based on message type, uses OpenAI to transcribe audio messages, analyzes intent with an AI email agent, manages emails via Gmail tools, and sends confirmation or summary messages back via WhatsApp. When a message is received, split the flow into voice or text branches. For voice messages, transcribe them using OpenAI, then use the AI email agent to interpret the message, access contact data, and manage emails by creating drafts or sending emails via Gmail. For text messages, process them directly through the AI email agent. After processing, if the AI agent requires a response, generate it using OpenAI, format it, and send it back via WhatsApp. If no response is needed, send a confirmation message. Ensure all actions are performed using the specified tools and models.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #74 — `wf-06118` (representative / `tier:complex` | tier=`complex` | cluster=`c-05689` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 15 / 15
- **Active Triggers:** Receive LINE Webhook (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 15 nodes | triggers: 1 event | branches: 3 | ai-subnodes: 1
Nodes:
- Receive LINE Webhook (webhook [POST], responseNode)
- Return 200 OK to LINE (respondToWebhook, json)
- Variables (API Key Management) (set)
- Check Image Message (if, $('Receive LINE Webho...=="image")
- Fetch Image from LINE (httpRequest [GET], api-data.line.me)
- Convert Image to Base64 (code)
- LINE Reply - Not an Image (httpRequest [POST], api.line.me)
- OCR - Extract Text from Image (httpRequest [POST], api.ocr.space)
- AI Agent - Parse Invoice with Gemini (agent)
- Parse & Format JSON (code)
- Error Check (if, error=="false")
- Append to Google Sheets (googleSheets [append])
- LINE Reply - Error (httpRequest [POST], api.line.me)
- LINE Reply - Success (httpRequest [POST], api.line.me)
Flow (event trigger):
- Receive LINE Webhook -> [Return 200 OK to LINE, Variables (API Key Management)]
- Variables (API Key Management) -> Check Image Message
- Check Image Message: [true] -> Fetch Image from LINE -> Convert Image to Base64 -> OCR - Extract Text from Image -> AI Agent - Parse Invoice with Gemini -> Parse & Format JSON -> Error Check | [false] -> LINE Reply - Not an Image
- Error Check: [true] -> Append to Google Sheets -> LINE Reply - Success | [false] -> LINE Reply - Error
AI Attachments:
- AI Agent - Parse Invoice with Gemini <- lm: Google Gemini Chat Model (Google Gemini)
```

- **concise_request:** When a LINE webhook arrives with an image, extract text using OCR.space, parse the invoice with Gemini AI, log to Google Sheets, and reply to the user with success or error.
- **detailed_request:** When a webhook arrives from the LINE Messaging API with an image message, extract the image content, convert it to base64, and use OCR.space to extract text from the image. Then, use the Google Gemini Chat Model to parse the OCR text into structured invoice data. If parsing is successful, append the structured data to a Google Sheets document and reply to the user in LINE with a success message. If parsing fails, reply with an error message. The workflow also includes a step to filter out non-image messages and send an appropriate response to the user in those cases.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #75 — `wf-06170` (representative / `tier:complex` | tier=`complex` | cluster=`c-05738` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 11 / 11
- **Active Triggers:** New lead (googleSheetsTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 11 nodes | triggers: 1 event | branches: 2 | merges: 2 | loops: 2
Nodes:
- New lead (googleSheetsTrigger [rowAdded], everyMinute)
- Cleanse phone numbers (code)
- Filter numbers we've already called (filter)
- Get lead's timezone (code)
- Is it between 8am-5pm for them? (if, localHour >= 8 and localHour <= 17)
- Make phone call (httpRequest [POST], api.retellai.com)
- Wait (wait)
- Wait 1 minute (wait)
- Get Call Status (httpRequest [GET])
- Call has finished (if, body.call_status=="ended")
- Update Google Sheets with call information (googleSheets [update])
Flow (event trigger):
- New lead -> Cleanse phone numbers -> Filter numbers we've already called -> Get lead's timezone
- Get lead's timezone (merge <- Filter numbers we've alread..., Wait) -> Is it between 8am-5pm for them?
- Is it between 8am-5pm for them?: [true] -> Make phone call -> Wait 1 minute | [false] -> Wait -> Get lead's timezone (loop back)
- Wait 1 minute (merge <- Make phone call, Call has finished) -> Get Call Status -> Call has finished
- Call has finished: [true] -> Update Google Sheets with call information | [false] -> Wait 1 minute (loop back)
```

- **concise_request:** Automatically make outbound sales calls from new Google Sheets leads using Retell AI, filtering already called numbers and respecting business hours.
- **detailed_request:** Automatically fetch new leads from Google Sheets every minute, clean and sanitize phone numbers, filter out numbers that have already been called, infer the lead's timezone, and check if it's between 8am and 5pm in their local time. If it is, make a phone call via Retell AI, wait one minute, check the call status, and update Google Sheets with the call information once the call has ended. If it's not within business hours, wait and recheck the timezone. If the call hasn't finished, wait one minute and check the status again until it ends.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #76 — `wf-00069` (representative / `tier:complex` | tier=`complex` | cluster=`c-00069` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 33 / 33
- **Active Triggers:** Test Trigger (chatTrigger), Flow Trigger (executeWorkflowTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `Etc/UTC`
- **Triage Risk Flags:** `timezone_omitted_or_mismatched(Etc/UTC)`

**Filtered Graph Digest:**
```text
Summary: 33 nodes | triggers: 1 interactive, 1 manual | timezone: Etc/UTC | branches: 6 | merges: 3 | ai-subnodes: 7
Flow (interactive, manual trigger, compressed):
- Test Trigger (chatTrigger) -> Test Fields (set) -> Input
- Flow Trigger (executeWorkflowTrigger) -> Input
- Input (set) (merge <- Flow Trigger, Test Fields) -> Service Cache (redis) -> If Service Cache (if)
- If Service Cache (if): [true] -> Parse Service (code) -> Service | [false] -> Load Service Data (postgres) -> If Active (if)
- Service (set) (merge <- Parse Service, Save Service Cache) -> Reset Session (redis) -> Delete Route Data (redis) -> AI Agent (agent)
- If Active (if): [true] -> Save Service Cache (redis) -> Service | [false] -> Inactive Output (set) -> Call Back
- AI Agent (agent) [out0] -> Route Data (redis) -> If Route Data (if)
- AI Agent (agent) [out1] -> Error Output (set) -> Call Back
- Call Back (executeWorkflow) (merge <- Inactive Output, Error Output, Output, Chinese, +2)
- If Route Data (if): [true] -> Parse Route (code) | [false] -> Output (set) -> Call Back
- Parse Route (code) -> [Taxi Service Provider, Switch]
- Switch (switch) [0] -> Chinese (set) -> Call Back
- Switch (switch) [1] -> Chinese (set) -> Call Back
- Switch (switch) [2] -> Chinese (set) -> Call Back
- Switch (switch) [3] -> Japanese (set) -> Call Back
- Switch (switch) [4] -> English (set) -> Call Back
AI Providers & Models:
- xAI Grok: xAI @grok-2-1212
AI Attachments:
- AI Agent <- lm: xAI @grok-2-1212 (xAI Grok), memory: Postgres Chat Memory (memoryPostgresChat), tool: Find Route Distance (httpRequestTool), tool: Load User Memory (postgresTool), tool: Save User Memory (postgresTool), tool: Create Route Data (redisTool), tool: Update User Session (redisTool)
```

- **concise_request:** Create an automation that triggers on chat messages or manual execution, validates taxi service availability using Redis and PostgreSQL, caches session and route data, uses xAI Grok for fare estimation, and routes responses in multiple languages.
- **detailed_request:** Set up an automation that triggers on incoming chat messages from a call center or manual execution. Validate taxi service availability by checking a Redis cache, and if not found, query a PostgreSQL database. Cache session data and delete previous route data from Redis. Use the xAI Grok model (xAI @grok-2-1212) as an AI agent to estimate fares, with memory stored in Postgres Chat Memory. Fetch route distances using the Google Maps API via HTTP request tools, and cache route data in Redis. If route data exists, parse it; otherwise, generate an output. Route the final response to Chinese, Japanese, or English based on the service provider, and send the result back to the call center or user.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #77 — `wf-06509` (representative / `tier:complex` | tier=`complex` | cluster=`c-06064` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 21 / 21
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 21 nodes | triggers: 1 manual | branches: 4 | merges: 3 | loops: 3
Flow (manual trigger, compressed):
- Manual trigger (manualTrigger) -> Run an Actor and get dataset (apify) -> Filter High-Signal Pages (>5k Likes) (filter) -> Detect Ad Creative Type (switch)
- Detect Ad Creative Type (switch) [0: Video] -> Loop Over Video Ads
- Detect Ad Creative Type (switch) [1: Image] -> Loop Over Image Ads
- Detect Ad Creative Type (switch) [2: Text] -> Loop Over Text Ads
- Loop Over Video Ads (splitInBatches) (merge <- Detect Ad Creative Type, Rate Limit Guard (Video)) [loop] -> Download Video (httpRequest [GET]) -> Upload a file (dropbox) -> Download a file (dropbox [download]) -> Analyze video (googleGemini [video:analyze], gemini-2.5-flash) -> Add as Type = Video (googleSheets [appendOrUpdate]) -> Rate Limit Guard (Video) (wait) -> Loop Over Video Ads (loop back)
- Loop Over Image Ads (splitInBatches) (merge <- Detect Ad Creative Type, Rate Limit Guard (Image)) [loop] -> Scrape Facebook Ad Library (Apify) (httpRequest [GET]) -> Analyze Image (openAi [image:analyze], gpt-4o) -> Output Image Summary (openAi, gpt-4.1, jsonOutput) -> Add as Type = Image (googleSheets [append]) -> Rate Limit Guard (Image) (wait) -> Loop Over Image Ads (loop back)
- Loop Over Text Ads (splitInBatches) (merge <- Detect Ad Creative Type, Rate Limit Guard (Text)) [loop] -> Output Text Summary (openAi, gpt-4.1, jsonOutput) -> Add as Type = Text (googleSheets [append]) -> Rate Limit Guard (Text) (wait) -> Loop Over Text Ads (loop back)
```

- **concise_request:** Create a workflow that manually triggers scraping Facebook ads via Apify, routes ads by type (video, image, text), analyzes them with GPT-4o and Gemini, and logs results in Google Sheets.
- **detailed_request:** Design an automation that manually triggers scraping of active Facebook ads using Apify, filters ads from pages with more than 5,000 likes, and routes ads into separate processing pipelines based on their creative type—video, image, or text. For video ads, loop through each ad, download the video, upload it to Dropbox, analyze it using Gemini (gemini-2.5-flash), and append the results to Google Sheets with the type marked as 'Video'. For image ads, loop through each ad, scrape the ad data, analyze the image using GPT-4o, generate a summary, and append the results to Google Sheets with the type marked as 'Image'. For text ads, loop through each ad, generate a summary using GPT-4.1, and append the results to Google Sheets with the type marked as 'Text'. Each loop includes a rate limit guard to ensure compliance with API usage limits.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #78 — `wf-05344` (representative / `tier:complex` | tier=`complex` | cluster=`c-04971` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 25 / 27
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 25 nodes | triggers: 1 manual | branches: 7 | merges: 5 | ai-subnodes: 1
Triggers:
- [manual] Manual trigger (manualTrigger)
Services: gmail [getAll/get/send] x3; telegram x2; Google Gemini [gemini-2.5-flash-preview-04-17]
Core Steps: if x5; httpRequest [POST; infranodus.com] x4; aggregate x2; filter x2; code; set; switch; textClassifier; wait
AI Providers & Models:
- Google Gemini: gemini-2.5-flash-preview-04-17
AI Attachments:
- Classify Emails <- lm: Google Gemini Chat Model (Google Gemini, gemini-2.5-flash-preview-04-17)
Topology Highlights:
- Branch Was label provided? (if, $('Assign Processing... notEmpty): true->Filter emails by label; false->Should analyze snip...
- Branch Should analyze snippets from filtered emails? (if, $('Assign Processing... empty): true->Should use AI to fi...; false->Get Full Message Co...
- Branch Should analyze snippets? (if, $('Assign Processing... empty): true->Should use AI to fi...; false->Get Full Message Co...
- Branch Should use AI to filter emails further? (if, $('Assign Processing... notEmpty): true->Message text or sni...; false->Text field present?
- (+2 more If/Switch branches)
- Merges (5): Get Full Message Content, Should use AI to filter..., Text field present?, Clean text and organize... (+1)
- Parallel fanout (1): InfraNodus Question G...->3 parallel
Terminal Outputs:
- Gmail (gmail [send])
- Send an insight question via Telegram (telegram)
- Send the graph link and summary via Telegram (telegram)
```

- **concise_request:** Create a workflow that manually triggers, filters Gmail emails using criteria, processes content with Google Gemini, generates visual summaries and knowledge graphs, and sends insights via Telegram.
- **detailed_request:** Set up an automation that manually triggers, filters Gmail emails based on user-specified search criteria and labels, processes the content using Google Gemini's gemini-2.5-flash-preview-04-17 model to generate summaries and knowledge graphs, and sends the insights and graph links via Telegram. The workflow should include conditional branches to decide whether to analyze email snippets or full messages, use AI to filter emails further, and clean text for processing. It should also handle parallel processing for question generation and organize the final output for sending via Telegram.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #79 — `wf-00064` (representative / `tier:complex` | tier=`complex` | cluster=`c-00064` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 29 / 29
- **Active Triggers:** Test Trigger (chatTrigger), Flow Trigger (executeWorkflowTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `Asia/Hong_Kong`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 29 nodes | triggers: 1 interactive, 1 manual | timezone: Asia/Hong_Kong | branches: 10 | merges: 6
Triggers:
- [interactive] Test Trigger (chatTrigger)
- [manual] Flow Trigger (executeWorkflowTrigger)
Services: postgres x3; telegram x3; redis x2
Core Steps: set x8; if x5; switch x3; httpRequest x2; code
Topology Highlights:
- Branch If Provider No (if): true->Provider Cache; false->Media Switch1
- Branch If Provider Cache (if): true->Parse Cache; false->Load Provider Data
- Branch If Input (if): true->Create Chat Log Input; false->Create Chat Log Output
- Branch Media Switch (switch): 0->If Provider Voice; 2->Output
- (+4 more If/Switch branches)
- Merges (6): Input, Provider, Create Chat Log Output, Minimax TTS (+2)
- Parallel fanout (1): Provider->2 parallel
Terminal Outputs:
- Create Chat Log Output (postgres)
- Output (set)
```

- **concise_request:** Create an automation that triggers via interactive or manual input, uses Telegram, PostgreSQL, and Redis services, and delivers chatbot responses with optional AI voice messages based on conditions and cached data.
- **detailed_request:** Create an automation that triggers via an interactive chat trigger and a manual flow trigger, processes messages using Telegram, PostgreSQL, and Redis services, and delivers chatbot responses to Telegram users. The workflow should support text and optional AI-generated voice messages via the MiniMax API, with multi-language capabilities. It should include conditional branches to check for provider data caching, load provider data if needed, and create chat logs for input and output. The workflow should also include a media switch to handle voice message generation and playback, with parallel processing for provider data. The automation should log chat interactions to a PostgreSQL database and use Redis for caching provider data to optimize performance. The workflow should be set to run in the Asia/Hong_Kong timezone and include multiple conditional and switch branches to manage different response paths.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #80 — `wf-06320` (representative / `tier:complex` | tier=`complex` | cluster=`c-05885` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 35 / 36
- **Active Triggers:** Manual Trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 35 nodes | triggers: 1 manual | branches: 2 | merges: 1
Flow (manual trigger, compressed):
- Manual Trigger (manualTrigger) -> [... 2 steps (set, code) ...] -> Deck - Validate Board (httpRequest [GET]) -> IF - Task Root Mode (if, source_mode=="task_root")
- IF - Task Root Mode (if, source_mode=="task_root"): [true] -> Build Page Numbers (code) -> ClickUp - Get View Tasks Page (httpRequest [GET]) -> [... 2 steps (code x2) ...] -> ClickUp - Get List Tasks Page (httpRequest [GET]) -> Normalize ClickUp Parent Tasks - View (code) -> Normalize ClickUp Parent Tasks | [false] -> ClickUp - Get Root Task (httpRequest [GET]) -> [... 2 steps (code x2) ...] -> ClickUp - Get Root Task List Tasks Page (httpRequest [GET]) -> Filter Root Task Tree (code) -> Normalize ClickUp Task Tree (code) -> Normalize ClickUp Parent Tasks
- Normalize ClickUp Parent Tasks (code) (merge <- Normalize ClickUp Task Tree, Normalize ClickUp Parent Ta...) -> Build Stack Items (code) -> Deck - Create Stack (httpRequest [POST]) -> [... 2 steps (code x2) ...] -> Deck - Create Label (httpRequest [POST]) -> After Label Creation - Emit Once (code) -> Deck - Get Board After Labels (httpRequest [GET]) -> Deck - Get Stacks (httpRequest [GET]) -> Prepare Task Work Items (code) -> ClickUp - Get Task Comments (httpRequest [GET]) -> Append Comments To Task (code) -> Deck - Create Card (httpRequest [POST])
- Deck - Create Card (httpRequest [POST]) -> [Prepare Label Assignments, Prepare Completed Card Updates]
- Prepare Label Assignments (code) -> Deck - Assign Label (httpRequest [PUT]) -> Result Summary (code)
- Prepare Completed Card Updates (code) -> Deck - Mark Card Done (httpRequest [PUT])
```

- **concise_request:** Manually trigger a workflow to migrate ClickUp tasks to Nextcloud Deck using either a view ID or task root ID, validating the Deck board and creating stacks, labels, and cards with comments and status updates.
- **detailed_request:** Manually trigger a workflow to migrate ClickUp tasks to Nextcloud Deck using either a view ID or a task root ID. First, validate the Nextcloud Deck board exists. If using the task root mode, build page numbers and fetch the root task and its list tasks, then filter and normalize the task tree. If using the view mode, fetch the view tasks and normalize the parent tasks. Merge the normalized tasks, build stack items, and create stacks and labels in Deck. Fetch task comments from ClickUp and append them to the Deck cards. Create Deck cards, assign labels, and mark cards as done based on task status. The workflow runs on demand and does not use any schedules.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #81 — `wf-05435` (representative / `tier:complex` | tier=`complex` | cluster=`c-05056` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 14 / 14
- **Active Triggers:** Mannual Trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 14 nodes | triggers: 1 manual | branches: 1 | merges: 1 | loops: 1 | ai-subnodes: 2
Nodes:
- Mannual Trigger (manualTrigger)
- Get Products (googleSheets)
- Filter (filter)
- Limit (limit)
- Get Product ID (code)
- Data (set)
- AI Agent (agent)
- Arrange Data (set)
- Update Product (httpRequest [PATCH], farmaenvia.com)
- Log In Sheet (googleSheets [update])
- Wait 8 Sec (wait)
- Loop Over Items (splitInBatches)
Flow (manual trigger):
- Mannual Trigger -> Get Products -> Filter -> Limit -> Get Product ID -> Data -> Loop Over Items
- Loop Over Items (merge <- Data, Wait 8 Sec) [loop] -> AI Agent -> Arrange Data -> Update Product -> Log In Sheet -> Wait 8 Sec -> Loop Over Items (loop back)
AI Attachments:
- AI Agent <- lm: Google Gemini Chat Model (Google Gemini), parser: Structured Output Parser (outputParserStructured)
```

- **concise_request:** Manually trigger a workflow that reads up to 50 unmarked products from Google Sheets, generates SEO content in Spanish using Google Gemini, and updates each product in PrestaShop with an 8-second delay between updates.
- **detailed_request:** I need an automation that manually starts by reading products from Google Sheets, filtering out those marked as 'Updated', and limiting the run to 50 products. For each product, it should extract the Product ID from the PrestaShop URL and loop through them one at a time. Using Google Gemini, an AI agent should generate SEO content in Spanish, and a structured output parser should ensure the data is clean and in JSON format. The workflow should then update the product in PrestaShop via a PATCH API call to farmaenvia.com and log the result back into the Google Sheets document. After each product update, the workflow should wait 8 seconds before proceeding to the next one.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #82 — `wf-06951` (representative / `tier:complex` | tier=`complex` | cluster=`c-06483` | cov=`0.8571` | retries=`0`)

- **Nodes (filtered / raw):** 14 / 14
- **Active Triggers:** Daily Risk Analysis (cron)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 14 nodes | triggers: 1 event | branches: 6 | merges: 3
Nodes:
- Daily Risk Analysis (cron)
- Fetch Product Usage Data (httpRequest [GET])
- Fetch Billing Data (stripe [customer:list])
- Fetch Support Tickets (zendesk [getAll])
- Merge All Data Sources (merge)
- AI Risk Prediction (aiTransform)
- Route by Risk Level (if, risk_score >= 90)
- Generate Critical Intervention (aiTransform)
- Check High Risk (if, risk_score >= 70)
- Generate High Risk Intervention (aiTransform)
- Generate Medium Risk Check-in (aiTransform)
- Send Personalized Email (emailSend)
- Update CRM with Risk Data (hubspot [update])
- Critical Risk Slack Alert (slack [post])
Flow (event trigger):
- Daily Risk Analysis -> [Fetch Product Usage Data, Fetch Support Tickets, Fetch Billing Data]
- Fetch Product Usage Data -> Merge All Data Sources
- Fetch Support Tickets -> Merge All Data Sources
- Merge All Data Sources (merge <- Fetch Product Usage Data, Fetch Support Tickets) -> AI Risk Prediction -> Route by Risk Level
- Route by Risk Level: [true] -> [Generate Critical Intervention, Critical Risk Slack Alert] | [false] -> Check High Risk
- Generate Critical Intervention -> [Send Personalized Email, Update CRM with Risk Data]
- Check High Risk: [true] -> Generate High Risk Intervention | [false] -> Generate Medium Risk Check-in
- Send Personalized Email (merge <- Generate Critical Intervention, Generate High Risk Interven..., Generate Medium Risk Check-in)
- Update CRM with Risk Data (merge <- Generate Critical Intervention, Generate High Risk Interven..., Generate Medium Risk Check-in)
- Generate High Risk Intervention -> [Send Personalized Email, Update CRM with Risk Data]
- Generate Medium Risk Check-in -> [Send Personalized Email, Update CRM with Risk Data]
```

- **concise_request:** Create a daily automation that fetches product usage, billing, and support data, merges them, predicts churn risk with AI, and sends personalized emails and CRM updates based on risk levels.
- **detailed_request:** I need an automation that runs daily to fetch product usage data via HTTP request, billing data using Stripe, and support tickets from Zendesk, then merges all these data sources. Next, it should use AI to predict churn risk scores and route actions based on the risk level. If the risk score is 90 or higher, it should generate a critical intervention, send a personalized email, update HubSpot with risk data, and post a Slack alert. If the risk score is 70 or higher, it should generate a high-risk intervention and send a personalized email with CRM updates. For medium risk, it should generate a check-in and send an email with CRM updates. All emails should be personalized, and HubSpot should be updated with the risk data for each customer.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #83 — `wf-03057` (representative / `tier:complex` | tier=`complex` | cluster=`c-02930` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 20 / 20
- **Active Triggers:** When Called by Main Workflow (executeWorkflowTrigger), When WhatsApp Message Received (whatsAppTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 20 nodes | triggers: 1 event, 1 manual | branches: 3 | merges: 1 | loops: 1
Flow (manual, event trigger, compressed):
- When Called by Main Workflow (executeWorkflowTrigger) -> Generate Speech with FishAudio (fishaudio, s2.1-pro-free) -> Upload media (whatsApp [media]) -> Send Voice Note Confirmation (whatsApp [send])
- When WhatsApp Message Received (whatsAppTrigger) -> Set Message Fields (set) -> If Message Type Video (if, type contains video)
- If Message Type Video (if, type contains video): [true] -> Fetch Incoming Video (httpRequest [GET]) -> Post Conversion Job (httpRequest [POST], api.freeconvert.com) -> Prepare File Upload (code) -> Upload File for Conversion (httpRequest [POST]) -> Wait for Conversion Status | [false] -> If Text Conversion Requested (if, text_body contains /tts)
- Wait for Conversion Status (wait) (merge <- Upload File for Conversion, If Conversion Complete) -> Fetch Conversion Job Status (httpRequest [GET], api.freeconvert.com) -> If Conversion Complete (if, status=="completed")
- If Text Conversion Requested (if, text_body contains /tts): [true] -> Execute Voice Note Workflow (executeWorkflow) | [false]: (none)
- If Conversion Complete (if, status=="completed"): [true] -> Fetch Converted MP3 (httpRequest [GET]) -> Process Audio Metadata (code) -> Transcribe Audio with Gemini (googleGemini [audio], gemini-3.1-flash-lite) -> Send Transcription to WhatsApp (whatsApp [send]) | [false] -> Wait for Conversion Status (loop back)
```

- **concise_request:** Create a workflow that triggers on WhatsApp messages and manual calls, using FishAudio for /tts commands and Google Gemini via FreeConvert to transcribe incoming videos, sending results back via WhatsApp.
- **detailed_request:** I need an automation that triggers when a WhatsApp message is received or when called manually. When a WhatsApp message is received, it should normalize the message payload and check if it's a video or contains a /tts command. If it's a video, the workflow should fetch the video, use FreeConvert to convert it to audio, wait for the conversion to complete, then use Google Gemini to transcribe the audio and send the transcription back via WhatsApp. If the message contains a /tts command, it should generate speech using FishAudio and send the voice note back via WhatsApp. The workflow should handle loops to wait for conversion status and ensure all steps are completed before sending results.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #84 — `wf-00637` (representative / `tier:complex` | tier=`complex` | cluster=`c-00625` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 20 / 20
- **Active Triggers:** Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: daily at 17:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 20 nodes | triggers: 1 event | branches: 1 | merges: 1 | loops: 1 | ai-subnodes: 1
Nodes:
- Schedule Trigger (scheduleTrigger, daily at 17:00)
- Download file (googleDrive [download])
- Extract from File (extractFromFile [pdf])
- Get row(s) in sheet (googleSheets)
- Create search URL (code)
- Fetch Jobs from Linkedin (httpRequest [GET])
- Extract Job Links (html [extractHtmlContent])
- Split Out (splitOut)
- Limit (limit)
- AI Agent (agent)
- Parse AI Output (set)
- Send a text message (telegram)
- Loop Over Items (splitInBatches)
- Aggregate Jobs (itemLists [summarize])
- Wait (wait)
- Fetch Job Page (httpRequest [GET])
- Parse Job Attributes (html [extractHtmlContent])
- Modify Job Attributes (set)
- Update Logs (googleSheets [append])
Flow (event trigger):
- Schedule Trigger -> Download file -> Extract from File -> Get row(s) in sheet -> Create search URL -> Fetch Jobs from Linkedin -> Extract Job Links -> Split Out -> Limit -> Loop Over Items
- Loop Over Items (merge <- Limit, Update Logs) [done] -> Aggregate Jobs -> AI Agent -> Parse AI Output -> Send a text message
- Loop Over Items [loop] -> Wait -> Fetch Job Page -> Parse Job Attributes -> Modify Job Attributes -> Update Logs -> Loop Over Items (loop back)
AI Attachments:
- AI Agent <- lm: OpenAI Chat Model (OpenAI, gpt-4o-mini)
```

- **concise_request:** Automate daily at 17:00 to analyze resume against LinkedIn jobs using Google Sheets, OpenAI, and Telegram for training plans.
- **detailed_request:** Automatically fetch your resume from Google Drive, extract its content, and pull your job preferences from a Google Sheet. Create a search URL to fetch matching LinkedIn job postings, extract job links, and limit the results. Loop over each job, wait, fetch the job page, parse and modify its attributes, then update logs in Google Sheets. Aggregate all job data and use the OpenAI gpt-4o-mini model to analyze your resume against the market demand, identifying missing skills. Generate a structured 30-day training plan and send it directly to your Telegram for upskilling.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #85 — `wf-05932` (representative / `tier:complex` | tier=`complex` | cluster=`c-05516` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 16 / 16
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 16 nodes | triggers: 1 manual | branches: 3 | merges: 1 | loops: 1 | ai-subnodes: 4
Nodes:
- Manual trigger (manualTrigger)
- Set Bright Data Zone (set)
- Airtable (airtable [search], table=tblS1f5XWVMfdyjOz)
- Indeed Expert AI Agent (agent)
- Loop Over Items (splitInBatches)
- Wait (wait)
- If Link field is not empty (if, Link notEmpty)
- Perform Indeed Web Request (httpRequest [POST], api.brightdata.com)
- Markdown to Textual Data Extractor (chainLlm)
- Indeed Summarizer (chainSummarization)
- Convert Markdown to HTML (markdown)
- Initiate a Webhook Notification for Markdown to HTML... (httpRequest [GET], webhook.site)
Flow (manual trigger):
- Manual trigger -> Set Bright Data Zone -> Airtable -> Loop Over Items
- Loop Over Items (merge <- Airtable, Indeed Expert AI Agent) [loop] -> Wait -> If Link field is not empty
- If Link field is not empty: [true] -> Perform Indeed Web Request | [false]: (none)
- Perform Indeed Web Request -> [Markdown to Textual Data Extractor, Convert Markdown to HTML]
- Markdown to Textual Data Extractor -> Indeed Summarizer -> Indeed Expert AI Agent -> Loop Over Items (loop back)
- Convert Markdown to HTML -> Initiate a Webhook Notification for Markdown to HTML...
AI Attachments:
- Indeed Expert AI Agent <- lm: Google Gemini Chat Model for AI Agent (Google Gemini, gemini-2.0-flash-exp), tool: Webhook HTTP Request (toolHttpRequest)
- Markdown to Textual Data Extractor <- lm: Google Gemini Chat Model (Google Gemini, gemini-2.0-flash-exp)
- Indeed Summarizer <- lm: Google Gemini Chat Model For Summarization (Google Gemini, gemini-2.0-flash-exp)
```

- **concise_request:** Manually trigger a workflow using Airtable, Bright Data, and Google Gemini to extract, summarize, and forward company profile data from Indeed.com.
- **detailed_request:** Manually trigger a workflow to extract company profile data from Indeed.com by first setting up the Bright Data Web Unlocker zone, then fetching company URLs from an Airtable base. Loop over each item, wait, and check if the link field is not empty. If valid, perform a web request using Bright Data to retrieve the data. Use Google Gemini to extract textual data from markdown, summarize the content, and convert markdown to HTML. Send the HTML result via a webhook notification. The workflow uses Google Gemini models for AI agent, markdown extraction, and summarization, and includes a loop to process each item iteratively.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #86 — `wf-03503` (representative / `tier:complex` | tier=`complex` | cluster=`c-03327` | cov=`0.5` | retries=`0`)

- **Nodes (filtered / raw):** 29 / 29
- **Active Triggers:** Telegram Trigger (telegramTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 29 nodes | triggers: 1 event | branches: 6
Triggers:
- [event] Telegram Trigger (telegramTrigger)
Services: telegram [sendAndWait] x14; oneShot [wallets:create/wallets] x2; oneShotSynch x2; telegramTrigger
Core Steps: dataTable [get] x5; if x2; switch x2; code
Topology Highlights:
- Branch Callback or Message (switch): 0: $('Telegram Trigger')... exists->Lookup User Wallet; 1: $('Telegram Trigger')... exists->Only respond to /st...
- Branch Only respond to /start Messages (if, $('Telegram Trigger')...=="/start"): true->Check for Existing...
- Branch Does the User Have A Wallet (if, wallet exists): true->Get User Wallet Bal...; false->Create a User Wallet
- Branch Switch on User Button Choice (switch): 0: $('Telegram Trigger')...=="cr...->Get the name of the...; 1: $('Telegram Trigger')...=="se...->Which Token?; 2: $('Telegram Trigger')...=="li...->Get User's Tokens
Terminal Outputs:
- Reply with Token Address (telegram)
- Send Action Keyboard Options (telegram)
- Send Token List (telegram)
- Send User Wallet Address (telegram)
- Try Again (telegram)
- Failure to Send Tokens (telegram)
- (+1 more terminal outputs)
```

- **concise_request:** Create a Telegram bot workflow that triggers on user messages, uses the 1Shot API to manage wallets and tokens, and responds with wallet addresses, token lists, and action options based on user commands.
- **detailed_request:** Set up an automation that triggers when a user sends a message or callback query via Telegram. The workflow should check if the message is a /start command and determine if the user already has a wallet. If not, create a new wallet using the 1Shot API. Based on user button choices, the bot should retrieve token names, deploy tokens, list user tokens, or send tokens using the 1Shot API. The workflow should reply with wallet addresses, token lists, action options, and handle failures by sending appropriate messages back to the user via Telegram.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #87 — `wf-08970` (representative / `tier:complex` | tier=`complex` | cluster=`c-08350` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 7 / 7
- **Active Triggers:** RSS Feed Trigger (rssFeedReadTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 7 nodes | triggers: 1 event | branches: 1 | merges: 1 | loops: 1 | ai-subnodes: 1
Nodes:
- RSS Feed Trigger (rssFeedReadTrigger, everyMinute)
- AI Agent (agent)
- Code in JavaScript (code)
- Append row in sheet (googleSheets [append])
- Send a message (microsoftOutlook)
- Loop Over Items (splitInBatches)
Flow (event trigger):
- RSS Feed Trigger -> Loop Over Items
- Loop Over Items (merge <- RSS Feed Trigger, Send a message) [loop] -> AI Agent -> Code in JavaScript -> Append row in sheet -> Send a message -> Loop Over Items (loop back)
AI Attachments:
- AI Agent <- lm: OpenAI Chat Model (OpenAI, gpt-4.1-mini)
```

- **concise_request:** When a new RSS feed item is received, process each item one by one using OpenAI GPT-4.1-mini to extract data points, sanitize the output in JavaScript, append the results to a Google Sheet, and send a message via Outlook.
- **detailed_request:** When a new RSS feed item is received, process each item one by one using OpenAI GPT-4.1-mini to extract structured data points like title, date, URL, and description. Use JavaScript to sanitize the AI output by stripping markdown blocks and parsing the JSON object. Append the sanitized data to a Google Sheet and send a message via Microsoft Outlook. The workflow runs every minute, looping over each item individually to prevent data overlap. The AI agent uses the OpenAI Chat Model (gpt-4.1-mini) to process the raw text from the RSS feed. The JavaScript code ensures the output is clean and formatted correctly before being added to the Google Sheet and sent as a message through Outlook.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #88 — `wf-02889` (representative / `tier:complex` | tier=`complex` | cluster=`c-02787` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 27 / 27
- **Active Triggers:** Booking Timeslot webhook (webhook), Booking Webhook (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `Asia/Singapore`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 27 nodes | triggers: 2 event | timezone: Asia/Singapore | branches: 3
Flow (event trigger, compressed):
- Booking Timeslot webhook (webhook [POST], responseNode) -> [... 3 steps (wait, set, code) ...] -> Check Public Holiday Calendar (googleCalendar [getAll]) -> Check Calendar Availability (googleCalendar [getAll]) -> Process Holiday Check Calendar (code) -> Holiday Response Calendar (respondToWebhook, json)
- Booking Webhook (webhook [POST], responseNode) -> [... 2 steps (wait, code) ...] -> Validation Check (if, success=="true" or success true)
- Validation Check (if, success=="true" or success true): [true] -> Business Hours Check (code) -> Time Validation Check (if, isValidTime=="true" or isValidTime true (+1)) | [false] -> Prepare Validation Error (code) -> Error Response (respondToWebhook, json)
- Time Validation Check (if, isValidTime=="true" or isValidTime true (+1)): [true] -> Check Calendar Availability - Main (googleCalendar [getAll]) -> Check Calendar Availability - public holiday (googleCalendar [getAll]) -> Check Availability (code) -> Availability Check (if, isAvailable=="true" or isAvailable==""tru...) | [false] -> Prepare Time Error (code) -> Time Error Response (respondToWebhook, json)
- Availability Check (if, isAvailable=="true" or isAvailable==""tru...): [true] -> Create Calendar Event (googleCalendar) -> Prepare Success Response (code) -> Success Response (respondToWebhook, json) | [false] -> Prepare Availability Error (code) -> Availability Error Response (respondToWebhook, json)
```

- **concise_request:** Create an automation that uses webhooks, Google Calendar, and code steps to handle booking requests, validate business hours, check public holidays, and create calendar events if available.
- **detailed_request:** Set up an automation that receives booking requests via a webhook, validates inputs, checks business hours, verifies availability against Google Calendar and public holidays, and creates calendar events if slots are available. The automation should handle two main endpoints: one for making a booking and another for retrieving available timeslots. When a booking request is received, validate the input data, check if the requested time falls within business hours, and ensure the date is not a public holiday. If valid, check calendar availability and create a calendar event if a slot is available. If any step fails, return an appropriate error response via the webhook. The automation should run in the Asia/Singapore timezone and use code steps for validation and availability checks.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #89 — `wf-05091` (representative / `tier:complex` | tier=`complex` | cluster=`c-04748` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 28 / 28
- **Active Triggers:** Schedule Daily Content Generation (scheduleTrigger), Weekly Performance Report Trigger (scheduleTrigger), Webhook - Approval Dashboard (webhook)
- **Raw Schedule(s):** Schedule Daily Content Generation: cron '0 9 * * 1-5'; Weekly Performance Report Trigger: cron '0 10 * * 1'
- **Timezone:** `none`
- **Triage Risk Flags:** `incomplete_schedule(cron '0 9 * * 1-5')`, `incomplete_schedule(cron '0 10 * * 1')`

**Filtered Graph Digest:**
```text
Summary: 28 nodes | triggers: 3 event | branches: 4 | merges: 1 | loops: 1
Triggers:
- [event] Schedule Daily Content Generation (scheduleTrigger, cron '0 9 * * 1-5')
- [event] Weekly Performance Report Trigger (scheduleTrigger, cron '0 10 * * 1')
- [event] Webhook - Approval Dashboard (webhook)
Services: notion [getAll/update] x6; emailSend x2
Core Steps: httpRequest [GET; api.openai.com,api.twitter.com] x8; code x6; if x3
Topology Highlights:
- Branch Check Approval Action (if, action=="approve"): true->Update Notion - App...; false->Update Notion - Rej...
- Branch Check if Improvement Needed (if, needsImprovement=="true" and improvementA...): true->Auto-Improve Content; false->Sentiment & Risk An...
- Branch Decision Routing (if, finalRiskAssessment=="auto_approve"): true->Save to Notion (Aut...; false->Save to Notion (Pen...
- Cycles (1): Parse Improved Content->AI Quality Scoring
- Merges (1): AI Quality Scoring
- Parallel fanout (1): Schedule Daily Conten...->3 parallel
Terminal Outputs:
- Get Japanese Cultural Context (httpRequest [GET], api.openai.com)
- Create Brand Voice Profile (httpRequest [GET], api.openai.com)
- Send Weekly Report Email (emailSend)
- Update Notion - Approved (notion [update])
- Update Notion - Rejected (notion [update])
- Post to Twitter (Auto-Approved) (httpRequest [GET], api.twitter.com)
- (+1 more terminal outputs)
```

- **concise_request:** Generate 3 Japanese Twitter posts daily using GPT-4, score quality, and update Notion with approval status, triggered Monday-Friday at 9:00 AM.
- **detailed_request:** Set up an automation that triggers daily at 9:00 AM Monday through Friday to generate 3 Japanese Twitter posts using GPT-4. Use the OpenAI API to create brand voice profiles and get cultural context, then generate content options. Parse each option and run a quality scoring process with GPT-4. If a post is approved, update Notion with the approved status and post it to Twitter. If rejected, update Notion with the rejection. If improvement is needed, automatically refine the content and re-score. Also, generate a weekly performance report on Sunday at 10:00 AM and send it via email. Use Notion to track all approved, rejected, and improved posts, and handle any branching decisions based on risk assessment and approval status.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #90 — `wf-06286` (representative / `tier:complex` | tier=`complex` | cluster=`c-05852` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 13 / 13
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 13 nodes | triggers: 1 manual | branches: 2 | merges: 2 | loops: 2 | ai-subnodes: 3
Nodes:
- Manual trigger (manualTrigger)
- AI Agent (agent)
- Code in JavaScript (code)
- Send a text message (telegram)
- HTTP Request (httpRequest [POST], api.browseract.com)
- If (if, error notExists and id!="null")
- Wait1 (wait)
- HTTP Request1 (httpRequest [GET], api.browseract.com)
- If1 (if, error notExists and status=="finished")
- Wait (wait)
Flow (manual trigger):
- Manual trigger -> HTTP Request
- HTTP Request (merge <- Manual trigger, Wait1) -> If
- If: [true] -> HTTP Request1 | [false] -> Wait1 -> HTTP Request (loop back)
- HTTP Request1 (merge <- If, Wait) -> If1
- If1: [true] -> AI Agent -> Code in JavaScript -> Send a text message | [false] -> Wait -> HTTP Request1 (loop back)
AI Attachments:
- AI Agent <- lm: Gemini (Google Gemini), lm: Gemini Backup (Google Gemini, gemini-2.0-flash), parser: Structured Output Parser (outputParserStructured)
```

- **concise_request:** Trigger a manual workflow to scrape job listings via BrowserAct API, use Google Gemini AI to match them with my resume, and send Telegram alerts for relevant opportunities.
- **detailed_request:** I need an automation that starts with a manual trigger to initiate scraping job listings from the web using the BrowserAct API. After the initial HTTP request, the workflow should periodically check the status of the scraping task until it's complete. Once the job data is successfully retrieved, the workflow should use Google Gemini AI to analyze and match the job listings against my resume. If the AI identifies relevant matches, the workflow should process the results with a JavaScript code step and then send a text message via Telegram with the job details. If any step fails or the scraping task isn't complete, the workflow should wait and retry the relevant HTTP request until it succeeds. The AI should use both the Gemini and Gemini Backup models for redundancy, and the structured output parser should ensure the results are formatted correctly for the final Telegram message.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #91 — `wf-06166` (representative / `tier:complex` | tier=`complex` | cluster=`c-05734` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 27 / 27
- **Active Triggers:** Daily RAG Maintenance Schedule (scheduleTrigger), Source Change Webhook (webhook)
- **Raw Schedule(s):** Daily RAG Maintenance Schedule: daily at 02:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 27 nodes | triggers: 2 event | branches: 4 | merges: 4 | ai-subnodes: 6
Triggers:
- [event] Daily RAG Maintenance Schedule (scheduleTrigger, daily at 02:00)
- [event] Source Change Webhook (webhook [POST])
Services: postgres [executeQuery] x6; OpenAI [gpt-4.1-mini]; OpenAI Embeddings
Core Steps: code x4; vectorStoreInMemory [retrieve-as-tool/insert] x3; agent x2; httpRequest [GET/POST] x2; set x2; compareDatasets; documentDefaultDataLoader; if; textSplitterRecursiveCharacterTextSplitter
AI Providers & Models:
- OpenAI Embeddings: OpenAI Embeddings
- OpenAI: gpt-4.1-mini
AI Attachments:
- New Vector Store (Candidate) <- embed: OpenAI Embeddings (OpenAI Embeddings), docLoader: Document Loader (documentDefaultDataLoader) <- [splitter: Recursive Te...
- Generate Answers (New) <- lm: OpenAI Chat Model (OpenAI, gpt-4.1-mini), tool: Query New Vector Store (Tool) (vectorStoreInMemory [retrieve-as-tool]) <- [...
- Generate Answers (Old) <- lm: OpenAI Chat Model (OpenAI, gpt-4.1-mini), tool: Query Old Vector Store (Tool) (vectorStoreInMemory [retrieve-as-tool]) <- [...
Topology Highlights:
- Branch Quality Improved? (if, qualityScore > $('Workflow Configura... a...): true->Promote New Embeddings; false->Rollback to Previou...
- Merges (4): Workflow Configuration, Detect Changed Chunks, Calculate Quality Metrics, Send Notification
- Parallel fanout (4): Workflow Configuration->2 parallel; Save Embedding Versio...->2 parallel; Fetch Golden Questions->2 parallel (+1)
Terminal Outputs:
- Fetch Previous Embeddings (postgres [executeQuery])
- Send Notification (httpRequest [POST])
```

- **concise_request:** Create an automation that triggers daily at 02:00 and via webhook to maintain RAG embeddings using OpenAI, Postgres, and auto drift rollback.
- **detailed_request:** I need an automation that triggers daily at 02:00 and via a webhook to maintain a self-healing RAG embedding pipeline. It should fetch documents from a source repository, split them into chunks, and compare new embeddings generated by OpenAI with existing ones in Postgres. The workflow should evaluate if new embeddings improve answer quality, measure semantic drift, and decide whether to promote the new version, rollback, or flag for review. Use OpenAI's gpt-4.1-mini model to generate answers against both new and old embeddings, compare the results, and update the vector store accordingly. If changes are detected, save the new embedding version and send a notification via HTTP POST. Ensure all steps are deterministic and handle any discrepancies in chunk hashes from Postgres.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #92 — `wf-07507` (representative / `tier:complex` | tier=`complex` | cluster=`c-07003` | cov=`0.8` | retries=`0`)

- **Nodes (filtered / raw):** 26 / 26
- **Active Triggers:** Tally Trigger (tallyTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 26 nodes | triggers: 1 event | branches: 3 | merges: 3 | ai-subnodes: 6
Triggers:
- [event] Tally Trigger (tallyTrigger)
Services: OpenAI [qwen/qwen3-vl-4b] x3; discord [message]; postgres; tallyTrigger
Core Steps: set x5; chainLlm x3; merge x3; outputParserStructured x3; code x2; aggregate; httpRequest [GET]; if; switch
AI Providers & Models:
- OpenAI: qwen/qwen3-vl-4b
AI Attachments:
- Sentiment Analysis <- lm: Sentiment LLM (OpenAI, qwen/qwen3-vl-4b), parser: Sentiment Parser (outputParserStructured)
- Text Classification <- lm: Classification LLM (OpenAI, qwen/qwen3-vl-4b), parser: Classification Parser (outputParserStructured)
- Decision Logic <- lm: Routing LLM (OpenAI, qwen/qwen3-vl-4b), parser: Route Parser (outputParserStructured)
Topology Highlights:
- Branch If (if, Image URL notEmpty): true->Fetch Image; false->Empty Keywords Handler
- Branch Channel Router (switch): 0: output.category=="#general-in...->#general-inquiries; 1: output.category=="#happy-cust...->#happy-customers; 2: output.category=="#support-ur...->#support-urgent
- Merges (3): Image Results Merge, AI Results Merge, Build Discord Message
- Parallel fanout (1): Field Mapping->4 parallel
Terminal Outputs:
- Send Discord Notification (discord [message])
```

- **concise_request:** Trigger on Tally webhook, use Qwen3-VL for sentiment, classification, and image analysis, route to Discord channels, and store results in PostgreSQL.
- **detailed_request:** I need an automation that triggers when a Tally webhook is received, maps the raw feedback into normalized fields, and checks if an image URL is present. If so, fetch the image and use Qwen3-VL to analyze sentiment, classify feedback categories, and extract image keywords in parallel. Merge these AI results, aggregate the data, and save it to PostgreSQL. Then, use another Qwen3-VL model to decide the appropriate Discord channel based on the feedback category. Build a Discord embed message with the feedback details and send it to the correct channel. If no image is present, handle it with a default keyword extraction process.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #93 — `wf-08697` (representative / `tier:complex` | tier=`complex` | cluster=`c-08104` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 8 / 13
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 8 nodes | triggers: 1 manual | branches: 2 | merges: 1 | loops: 2
Nodes:
- Manual trigger (manualTrigger)
- settings (set)
- contacts (googleSheets)
- Loop Over Items (splitInBatches)
- seatablelookup (seaTable [search])
- If (if, isEmpty true)
- Create a row (seaTable)
- Update a row (seaTable [update])
Flow (manual trigger):
- Manual trigger -> settings -> contacts -> Loop Over Items
- Loop Over Items (merge <- contacts, Create a row, Update a row) [loop] -> seatablelookup -> If
- If: [true] -> Create a row -> Loop Over Items (loop back) | [false] -> Update a row -> Loop Over Items (loop back)
```

- **concise_request:** Trigger a manual workflow to fetch Google Sheets contacts, loop through each, check if they exist in SeaTable, and insert or update accordingly.
- **detailed_request:** Set up an automation that starts with a manual trigger, loads configuration settings, fetches contacts from a Google Sheet, and loops through each contact. For each contact, search SeaTable to see if it exists. If it doesn't, create a new row in SeaTable; if it does, update the existing row. Ensure the loop continues until all contacts are processed.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #94 — `wf-03315` (representative / `tier:complex` | tier=`complex` | cluster=`c-02494` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 13 / 13
- **Active Triggers:** Manual Trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 13 nodes | triggers: 1 manual | branches: 2 | merges: 2 | loops: 1
Nodes:
- Manual Trigger (manualTrigger)
- Set API Token (set)
- Set Image Parameters (set)
- Create Image Prediction (httpRequest [POST], api.replicate.com)
- Log Request (code)
- Wait 5s (wait)
- Check Status (httpRequest [GET], api.replicate.com)
- Is Complete? (if, status=="succeeded")
- Has Failed? (if, status=="failed")
- Error Response (set)
- Success Response (set)
- Display Result (set)
- Wait 10s (wait)
Flow (manual trigger):
- Manual Trigger -> Set API Token -> Set Image Parameters -> Create Image Prediction -> Log Request -> Wait 5s -> Check Status
- Check Status (merge <- Wait 5s, Wait 10s) -> Is Complete?
- Is Complete?: [true] -> Success Response -> Display Result | [false] -> Has Failed?
- Display Result (merge <- Error Response, Success Response)
- Has Failed?: [true] -> Error Response -> Display Result | [false] -> Wait 10s -> Check Status (loop back)
```

- **concise_request:** Manually trigger a workflow to generate a portrait series from a single image using Replicate's Flux Kontext Portrait Series model, with configurable parameters like background color and number of images.
- **detailed_request:** Manually trigger a workflow to generate a portrait series from a single image using Replicate's Flux Kontext Portrait Series model, with configurable parameters like background color and number of images. The workflow first sets the Replicate API token and defines image generation parameters. It then sends a prediction request to Replicate’s API and waits 5 seconds before checking the status of the request. If the status is 'succeeded', the workflow displays the result. If the status is 'failed', it displays an error response. If the status is neither, it waits 10 seconds and checks the status again, looping until a result or error is obtained.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #95 — `wf-00241` (representative / `tier:complex` | tier=`complex` | cluster=`c-00240` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 24 / 24
- **Active Triggers:** Starts scraper workflow (executeWorkflowTrigger), Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: hourly
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 24 nodes | triggers: 1 event, 1 manual | branches: 3 | merges: 3 | loops: 3 | ai-subnodes: 1
Flow (manual, event trigger, compressed):
- Starts scraper workflow (executeWorkflowTrigger) -> Search Google Maps with query (httpRequest [GET], www.google.com) -> [... 2 steps (code, filter) ...] -> Remove Duplicate URLs (removeDuplicates) -> Loop over URLs
- Schedule Trigger (scheduleTrigger, hourly) -> Get row(s) in sheet (googleSheets) -> Loop over queries
- Loop over URLs (splitInBatches) (merge <- Remove Duplicate URLs, Save DATA to Google Sheet1, If) [loop] -> [Merge, get records if exist]
- Loop over queries (splitInBatches) (merge <- Get row(s) in sheet, Wait between executions) [loop] -> Execute scraper for query (executeWorkflow) -> Update row in sheet (googleSheets [update]) -> Wait between executions (wait) -> Loop over queries (loop back)
- Merge (merge, combineBySql) (merge <- Loop over URLs, Code1) -> If (if, dontExist true)
- get records if exist (googleSheets) -> Aggregate1 (aggregate) -> Code1 (code) -> Merge
- If (if, dontExist true): [true] -> use APIFY (httpRequest [POST]) -> [... 2 steps (aggregate, code) ...] -> AI Agent (agent) -> convert string to json object (code) -> Save DATA to Google Sheet1 (googleSheets [append]) -> Loop over URLs (loop back) | [false] -> Loop over URLs (loop back)
AI Providers & Models:
- OpenRouter: google/gemini-2.5-flash-lite-preview-06-17
AI Attachments:
- AI Agent <- lm: OpenRouter Chat Model (OpenRouter, google/gemini-2.5-flash-lite-preview-06-17)
```

- **concise_request:** Run hourly to scrape Google Maps business URLs, enrich with AI, and export to Google Sheets, looping over queries and URLs with error handling.
- **detailed_request:** Every day at 10:00 AM, run a workflow that scrapes Google Maps business URLs based on queries from a Google Sheet, removes duplicates, and loops over each URL to enrich data using an AI agent powered by the OpenRouter model 'google/gemini-2.5-flash-lite-preview-06-17'. The workflow also loops over search queries, executes a scraper workflow for each, updates the Google Sheet with results, and waits between executions to avoid rate limits. If records do not exist, it uses APIFY to fetch data, aggregates it, and appends the enriched results to the Google Sheet. The process merges data from multiple sources and handles errors by looping back to continue processing remaining URLs or queries.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #96 — `wf-05374` (representative / `tier:complex` | tier=`complex` | cluster=`c-04999` | cov=`0.75` | retries=`0`)

- **Nodes (filtered / raw):** 17 / 17
- **Active Triggers:** On form submission (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 17 nodes | triggers: 1 interactive | branches: 2 | merges: 1 | loops: 1
Nodes:
- On form submission (formTrigger)
- get discussions (olostepScrape [answer])
- Split Out (splitOut)
- Aggregate (aggregate)
- all snippets (set)
- Snippet analyst (googleGemini, gemini-2.5-flash)
- Pain points analyst (googleGemini, gemini-2.5-flash)
- Report editor (googleGemini, gemini-2.5-flash)
- Markdown (markdown)
- Generate HTML Binary File (code)
- Upload html file (googleDrive)
- Transfer HTML to Doc (httpRequest [POST], www.googleapis.com)
- Delete html file (googleDrive [deleteFile])
- Share link & email (googleDrive [share])
- Loop Over Items (splitInBatches)
- Append row in sheet (googleSheets [append])
- Wait (wait)
Flow (interactive trigger):
- On form submission -> get discussions -> Split Out
- Split Out -> [Aggregate, Loop Over Items]
- Aggregate -> all snippets -> Snippet analyst -> Pain points analyst -> Report editor -> Markdown -> Generate HTML Binary File -> Upload html file -> Transfer HTML to Doc -> Delete html file -> Share link & email
- Loop Over Items (merge <- Split Out, Wait) [loop] -> Append row in sheet -> Wait -> Loop Over Items (loop back)
```

- **concise_request:** Triggered by a form submission, use Olostep, Gemini, and Google Docs to generate a buyer persona pain point report with web research, analysis, and document creation.
- **detailed_request:** Build a flow that triggers on a form submission to gather a target persona and product category. Use Olostep to scrape discussions from LinkedIn, forums, and review sites. Split and aggregate the data, then use Gemini (gemini-2.5-flash) to analyze snippets, identify pain points, and generate a report. Convert the report to Markdown, create an HTML file, upload it to Google Drive, transfer it to Google Docs, delete the HTML file, and share the Doc with an email. Also, loop through items to append data to a Google Sheet with a wait between each entry.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #97 — `wf-01957` (representative / `tier:complex` | tier=`complex` | cluster=`c-01908` | cov=`0.8333` | retries=`0`)

- **Nodes (filtered / raw):** 64 / 65
- **Active Triggers:** Watch New Song in Drive (googleDriveTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 64 nodes | triggers: 1 event | branches: 18 | merges: 5
Triggers:
- [event] Watch New Song in Drive (googleDriveTrigger)
Services: googleDrive x8; discord x6; youTube x6; openAi x5; googleSheets x2; googleDriveTrigger
Core Steps: executionData x11; set x8; code x5; dateTime x4; if x3; switch x2; httpRequest; limit; sort
Topology Highlights:
- Branch Genre Styles (switch): 0->Reggae Style; 1->EDM Style; 2->Country Style
- Branch If (if): true->Delete Art; false->Cover Art
- Branch If1 (if): true->Delete Video; false->Combine Audio + Image
- Branch If2 (if): 
- (+1 more If/Switch branches)
- Merges (5): Set Style, Cover Art, Log7, Combine Audio + Image (+1)
- Parallel fanout (14): Watch New Song in Drive->2 parallel; Clean Title->2 parallel; Transcribe->3 parallel (+11)
Terminal Outputs:
- Log8 (executionData)
- Format1 (dateTime)
- Message2 (discord)
- Message6 (discord)
- Log (executionData)
- Log2 (executionData)
- (+13 more terminal outputs)
```

- **concise_request:** Trigger on new song uploads to Google Drive, use AI tools to generate metadata, create music videos, and publish to YouTube with appropriate tags, descriptions, and cover art.
- **detailed_request:** Set up an automation that triggers when a new song is uploaded to Google Drive, extracts and cleans the title, transcribes the audio using OpenAI, generates metadata like descriptions and tags with AI, creates cover art based on the song's genre, combines the audio with the generated image to make a music video, and publishes it to YouTube. The workflow should handle different music genres like Reggae, EDM, and Country, decide whether to delete or keep existing art and video files, and use Discord for notifications. It should also manage parallel processing for tasks like title cleaning, transcription, and metadata generation, and ensure all outputs are logged and formatted correctly.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #98 — `wf-00488` (representative / `tier:complex` | tier=`complex` | cluster=`c-00481` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 11 / 11
- **Active Triggers:** Daily Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Daily Schedule Trigger: daily at 09:00
- **Timezone:** `Asia/Tokyo`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 11 nodes | triggers: 1 event | timezone: Asia/Tokyo | branches: 2 | merges: 1 | loops: 1 | ai-subnodes: 2
Nodes:
- Daily Schedule Trigger (scheduleTrigger, daily at 09:00)
- Get Survey Responses (googleSheets)
- Group & Prepare Data (code)
- Analyze Survey Batch (agent)
- Add Metadata (code)
- Loop Over Batches (splitInBatches)
- Aggregate Results (code)
- Save to Sheet (googleSheets [append])
- Send a message1 (slack [post])
Flow (event trigger):
- Daily Schedule Trigger -> Get Survey Responses -> Group & Prepare Data -> Loop Over Batches
- Loop Over Batches (merge <- Group & Prepare Data, Add Metadata) [done] -> Aggregate Results
- Loop Over Batches [loop] -> Analyze Survey Batch -> Add Metadata -> Loop Over Batches (loop back)
- Aggregate Results -> [Save to Sheet, Send a message1]
AI Attachments:
- Analyze Survey Batch <- lm: OpenRouter Chat Model (OpenRouter), parser: Structure Output (outputParserStructured)
```

- **concise_request:** Create an automation that triggers daily at 09:00 in Asia/Tokyo, retrieves survey responses from Google Sheets, groups them by sentiment, analyzes batches with an AI model, aggregates results, and sends reports to Google Sheets and Slack.
- **detailed_request:** Create an automation that triggers daily at 09:00 in Asia/Tokyo, retrieves survey responses from Google Sheets, groups them by sentiment, loops through batches, analyzes each batch using an OpenRouter Chat Model to extract thematic and actionable insights, adds metadata to the results, aggregates all findings, saves the aggregated results to a Google Sheet, and sends a summary message to a Slack channel. The workflow should process survey responses by splitting them into batches, analyzing each batch with the AI model, and then merging the results before final aggregation. The AI model should be configured to structure its output for clarity and consistency. The automation should handle the grouping, processing, and reporting steps without manual intervention.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #99 — `wf-03219` (representative / `tier:complex` | tier=`complex` | cluster=`c-03088` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 28 / 29
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 28 nodes | triggers: 1 manual | branches: 4 | merges: 3 | loops: 3 | ai-subnodes: 6
Flow (manual trigger, compressed):
- Manual trigger (manualTrigger) -> Folder Name (chainLlm) -> Create folder (googleDrive [folder]) -> Create sheet (googleSheets [create]) -> Edit Fields (set) -> Append row in sheet1 (googleSheets [append]) -> Story Creator (chainLlm) -> Code (code) -> Loop Over Items
- Loop Over Items (splitInBatches) (merge <- Code, Append row in sheet) [loop] -> Append row in sheet (googleSheets [append])
- Append row in sheet (googleSheets [append]) -> [Loop Over Items (loop back), Rows in sheet]
- Rows in sheet (googleSheets) (merge <- Update row in sheet, Append row in sheet) -> If3 (if, Status=="pending")
- If3 (if, Status=="pending"): [true] -> Limit (limit) -> Wait (wait) -> Prompt converter1 (chainLlm) -> Generate an image (googleGemini [image], gemini-2.0-flash-exp-image-generation) -> Upload file (googleDrive) -> Update row in sheet (googleSheets [update]) -> Rows in sheet (loop back) | [false] -> get updated rows
- get updated rows (googleSheets) (merge <- If3, Update Moved) -> If (if, Status=="created")
- If (if, Status=="created"): [true] -> Move file (googleDrive [move]) -> Update Moved (googleSheets [update]) -> get updated rows (loop back) | [false]: (none)
AI Providers & Models:
- Google Gemini: gemini-2.5-flash-lite
AI Attachments:
- Folder Name <- lm: chat model (Google Gemini, gemini-2.5-flash-lite), parser: Json parser1 (outputParserStructured)
- Story Creator <- lm: chat model1 (Google Gemini, gemini-2.5-flash-lite), parser: Json parser (outputParserStructured)
- Prompt converter1 <- lm: chat model2 (Google Gemini, gemini-2.5-flash-lite), parser: Json parser2 (outputParserStructured)
```

- **concise_request:** Create a workflow that starts manually, uses Google Gemini AI to generate emotional stories, creates Google Drive folders and Sheets, generates Veo 3 JSON prompts, and manages image creation and file organization.
- **detailed_request:** I need an automation that starts with a manual trigger, uses Google Gemini AI to generate a unique folder name and an emotional story with 5 scenes, creates a Google Drive folder and a Google Sheet to store story metadata, and then generates Veo 3 JSON prompts for each scene. The workflow should loop through each scene, generate an image using Google Gemini's gemini-2.0-flash-exp-image-generation model, upload the image to Google Drive, and update the Google Sheet with the image status. If the status is 'pending', the workflow should wait before proceeding. Once the status is 'created', the image should be moved to a designated folder in Google Drive, and the Google Sheet should be updated accordingly. The automation should use Google Gemini's gemini-2.5-flash-lite model for generating folder names, stories, and prompts, and ensure all data is organized and tracked in Google Drive and Sheets.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #100 — `wf-09943` (representative / `tier:complex` | tier=`complex` | cluster=`c-09209` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 19 / 30
- **Active Triggers:** Webhook to call for Slack command (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 19 nodes | triggers: 1 event | branches: 5 | merges: 2
Nodes:
- Webhook to call for Slack command (webhook [POST])
- Set vars (set)
- Set config (set)
- Validate webhook signature (code)
- Validate Slack token (if, slack_token check request_token)
- parse command (code)
- Reply to user that command was received (httpRequest [GET])
- if has workflow (if, workflow notEmpty)
- if create thread (if, workflow.startThread true or workflow.sta...)
- Alert user that thread was created (httpRequest [GET])
- Send debug url (httpRequest [GET])
- Start thread (slack [post])
- Set thread info (set)
- Add thread info (merge, combine)
- Execute target workflow (executeWorkflow)
- Add debug info (slack [post])
- Handle other commands (switch)
- Unknown command (httpRequest [GET])
- send help (httpRequest [GET])
Flow (event trigger):
- Webhook to call for Slack command -> Set vars -> Set config -> Validate webhook signature -> Validate Slack token
- Validate Slack token: [true] -> [Reply to user that command was received, parse command] | [false]: (none)
- parse command -> if has workflow
- if has workflow: [true] -> if create thread | [false] -> Handle other commands
- if create thread: [true] -> [Start thread, Alert user that thread was created, Add thread info] | [false] -> [Send debug url, Execute target workflow]
- Handle other commands [0: help] -> send help
- Handle other commands [1: fallback] -> Unknown command
- Start thread -> [Add debug info, Set thread info]
- Add thread info (merge <- if create thread, Set thread info) -> Execute target workflow
- Execute target workflow (merge <- if create thread, Add thread info)
- Set thread info -> Add thread info
```

- **concise_request:** When a Slack command webhook arrives, validate the request, parse the command, route to subworkflows if available, and execute or respond accordingly.
- **detailed_request:** When a webhook arrives from Slack with a POST request, validate the webhook signature using Slack’s signing secret and check the request token against a pre-shared Slack token. Parse the command text into its components, determine if a corresponding subworkflow exists, and route the command accordingly. If the command requires a thread, create a thread in Slack, alert the user, and add thread information. If a subworkflow exists, execute it with the parsed command and thread details. If the command is unknown, respond with a help message or an unknown command response. Ensure all responses are sent via HTTP GET requests to the appropriate endpoints.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #101 — `wf-05948` (targeted / `regression_pinned` | tier=`intermediate` | cluster=`c-05532` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 11 / 11
- **Active Triggers:** Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: daily at 11:40, 14:10, 18:10, 20:10
- **Timezone:** `none`
- **Triage Risk Flags:** `incomplete_schedule(missing times: 20:10)`

**Filtered Graph Digest:**
```text
Summary: 11 nodes | triggers: 1 event
Nodes:
- Schedule Trigger (scheduleTrigger, daily at 11:40, 14:10, 18:10, 20:10)
- Get row(s) (dataTable [get])
- Sort (sort)
- Limit (limit)
- Message a model (anthropic, claude-sonnet-4-5-20250929)
- Params (set)
- get access_token (httpRequest [GET], graph.facebook.com)
- Get instagram id (httpRequest [GET])
- Create container (httpRequest [POST])
- Publish image (httpRequest [POST])
- Update row(s) (dataTable [update])
Flow (event trigger):
- Schedule Trigger -> Get row(s) -> Sort -> Limit -> Message a model -> Params -> get access_token -> Get instagram id -> Create container -> Publish image -> Update row(s)
```

- **concise_request:** Trigger daily at 11:40, 14:10, 18:10, and 20:10 to select an unposted Lightroom photo, generate an AI caption using Anthropic's Claude-sonnet-4-5-20250929 model, and publish it to Instagram with the Graph API, then mark it as posted.
- **detailed_request:** Build a flow that triggers daily at 11:40, 14:10, 18:10, and 20:00 to select the next unposted photo from a Lightroom data table. Sort and limit the results to one photo, then use Anthropic's Claude-sonnet-4-5-20250929 model to generate an Instagram caption based on the photo's ALT text and EXIF metadata. Fetch an Instagram access token from the Graph API, retrieve the Instagram ID, create a media container, and publish the photo. Finally, update the data table to mark the photo as posted.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #102 — `wf-00881` (targeted / `regression_pinned` | tier=`intermediate` | cluster=`c-00868` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 10 / 10
- **Active Triggers:** Pick next video (scheduleTrigger)
- **Raw Schedule(s):** Pick next video: daily hourly 13:00-23:00 (inclusive)
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 10 nodes | triggers: 1 event | ai-subnodes: 1
Nodes:
- Pick next video (scheduleTrigger, daily hourly 13:00-23:00 (inclusive))
- Get next video from folder (googleDrive [fileFolder])
- Generate title & description (chainLlm)
- Clean LLM JSON (code)
- YouTube video metadata (set)
- Initialize resumable upload (httpRequest [POST], www.googleapis.com)
- Download video file (googleDrive [download])
- Upload video file (httpRequest [PUT])
- Move video to Posted (googleDrive [move])
Flow (event trigger):
- Pick next video -> Get next video from folder -> Generate title & description -> Clean LLM JSON -> YouTube video metadata -> Initialize resumable upload -> Download video file -> Upload video file -> Move video to Posted
AI Attachments:
- Generate title & description <- lm: OpenRouter Chat Model1 (OpenRouter)
```

- **concise_request:** Schedule a daily workflow from 13:00 to 23:00 to select a video from Google Drive, generate YouTube metadata with OpenRouter AI, and upload the video to YouTube before moving it to a Posted folder.
- **detailed_request:** Build a flow that triggers daily between 13:00 and 23:00 to select the next unposted video from a specific Google Drive folder. Use the OpenRouter Chat Model1 AI to generate optimized YouTube Shorts titles and descriptions, then clean the JSON output. Set the YouTube video metadata using the generated content. Initialize a resumable upload to YouTube via the Google API, download the video file from Google Drive, and upload it to YouTube. Finally, move the processed video to a 'Posted' folder in Google Drive to avoid duplication.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #103 — `wf-08060` (targeted / `regression_pinned` | tier=`simple` | cluster=`c-07508` | cov=`1.0` | retries=`1`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** Market Hours Trigger1 (scheduleTrigger)
- **Raw Schedule(s):** Market Hours Trigger1: Mon-Fri at 10:00, 12:00, 14:00, 16:00, 18:19, 19:20
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 event
Nodes:
- Market Hours Trigger1 (scheduleTrigger, Mon-Fri at 10:00, 12:00, 14:00, 16:00, 18:19, 19:20)
- Fetch Natural Gas Page1 (httpRequest [GET], oilprice.com)
- Extract Spot & Futures1 (code)
- Build HTML Table1 (code)
- Send Telegram Update1 (telegram)
Flow (event trigger):
- Market Hours Trigger1 -> Fetch Natural Gas Page1 -> Extract Spot & Futures1 -> Build HTML Table1 -> Send Telegram Update1
```

- **concise_request:** Trigger at specific times during market hours to scrape the Henry Hub futures page, extract spot price and forward contracts, format into an HTML table, and send updates to a Telegram channel.
- **detailed_request:** Automatically trigger at 10:00, 12:00, 14:00, 16:00, 18:19, and 19:20 on weekdays to fetch the Henry Hub natural gas futures page from oilprice.com. Extract the current spot price and 12 forward contracts using a custom script, format the data into a structured HTML table with another custom script, and send the formatted update to a Telegram channel. This automation runs during market hours without requiring any API costs.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #104 — `wf-01964` (targeted / `regression_pinned` | tier=`complex` | cluster=`c-01915` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 9 / 13
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 9 nodes | triggers: 1 manual | branches: 1 | merges: 1 | loops: 1 | ai-subnodes: 1
Nodes:
- Manual trigger (manualTrigger)
- News (httpRequest [POST], api.apify.com)
- Script Writer (agent)
- Generate Video1 (httpRequest [POST], api.heygen.com)
- 30 Seconds (wait)
- Get Video1 (httpRequest [GET], api.heygen.com)
- If (if, data.status=="completed")
- Wait (wait)
Flow (manual trigger):
- Manual trigger -> News -> Script Writer -> Generate Video1 -> 30 Seconds -> Get Video1
- Get Video1 (merge <- 30 Seconds, Wait) -> If
- If: [true]: (none) | [false] -> Wait -> Get Video1 (loop back)
AI Attachments:
- Script Writer <- lm: GPT 4.1 Mini (OpenRouter)
```

- **concise_request:** Trigger manually to fetch latest Morning Brew news with Apify, generate a spoken-style script using GPT-4.1 Mini, and create a news video with HeyGen AI.
- **detailed_request:** Build a flow that starts with a manual trigger to fetch the latest Morning Brew newsletter content using an HTTP request to Apify. Then, use the GPT-4.1 Mini model via OpenRouter to generate a concise, spoken-style script from the news content. Next, send the script to HeyGen AI's API to generate a video. Wait 30 seconds, then check the video status using another HTTP request. If the status is 'completed', proceed; if not, wait and check again. Once the video is ready, retrieve it and complete the workflow.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #105 — `wf-09236` (targeted / `regression_pinned` | tier=`intermediate` | cluster=`c-08582` | cov=`1.0` | retries=`2`)

- **Nodes (filtered / raw):** 4 / 5
- **Active Triggers:** Request img (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 4 nodes | triggers: 1 event
Nodes:
- Request img (webhook, responseNode)
- Create data pix (set)
- Create img bin (convertToFile [toBinary])
- Respond to Webhook (respondToWebhook, binary)
Flow (event trigger):
- Request img -> Create data pix -> Create img bin -> Respond to Webhook
```

- **concise_request:** I need an automation that triggers via an HTTP webhook when a tracking pixel is loaded, creates a transparent PNG image, and responds with the image binary to confirm email open detection.
- **detailed_request:** I need an automation that triggers when an HTTP webhook is called, which happens when a tracking pixel is loaded by an email client. The workflow should extract any optional query parameters from the request, generate a transparent 1x1 PNG image as a Base64 string, convert it to binary format, and then respond with the binary image data to the webhook request. This will allow me to track when an email is opened by the recipient. The automation should not include any additional steps beyond creating and sending the image response, and should not use any AI models or external tools beyond what is necessary for image generation and response handling.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #106 — `wf-04960` (targeted / `regression_pinned` | tier=`intermediate` | cluster=`c-04653` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 19 / 19
- **Active Triggers:** Chat Trigger (chatTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `Europe/Amsterdam`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 19 nodes | triggers: 1 interactive | timezone: Europe/Amsterdam | branches: 2 | merges: 2 | ai-subnodes: 5
Triggers:
- [interactive] Chat Trigger (chatTrigger)
Services: OpenRouter [deepseek/deepseek-r1,google/gemini-2.0-flash-001,google/gemma-3n-e4b-it,meta-llama/llama-3.2-1b-instruct,mistralai/mistral-nemo] x5
Core Steps: chainLlm x8; aggregate x2; merge x2; agent
AI Providers & Models:
- OpenRouter: deepseek/deepseek-r1, google/gemini-2.0-flash-001, google/gemma-3n-e4b-it, meta-llama/llama-3.2-1b-instruct, mistralai/mistral-nemo
AI Attachments:
- Answer Agent #1 <- lm: Gemini Model (OpenRouter, google/gemini-2.0-flash-001)
- Answer Agent #3 <- lm: Gemma Model (OpenRouter, google/gemma-3n-e4b-it)
- Answer Agent #2 <- lm: Llama Model (OpenRouter, meta-llama/llama-3.2-1b-instruct)
- Answer Agent #4 <- lm: Mistral Model (OpenRouter, mistralai/mistral-nemo)
- Review Agent #1 <- lm: Gemini Model (OpenRouter, google/gemini-2.0-flash-001)
- Final Analysis Agent <- lm: Deepseek R1 model (OpenRouter, deepseek/deepseek-r1)
- (+3 more AI host nodes)
Topology Highlights:
- Merges (2): Merge Answers, Merge Reviews
- Parallel fanout (2): Chat Trigger->4 parallel; Aggregate Answers->4 parallel
Terminal Outputs:
- Final Analysis Agent (agent)
```

- **concise_request:** Create an automation that uses multiple AI models via OpenRouter to generate answers to chat inputs, aggregates responses, and uses a peer review system to refine the final answer.
- **detailed_request:** Set up an automation that captures user questions through a chat interface and uses five distinct AI models hosted on OpenRouter—Gemini 2.0 Flash, Gemma 3n, Llama 3.2, Mistral Nemo, and Deepseek R1—to independently generate answers. The workflow should run in the Europe/Amsterdam timezone and parallelize the four model responses to user questions. After generating answers, the workflow should merge the responses into a unified dataset and then use a peer review system where each model reviews the others' answers. Finally, the Deepseek R1 model should analyze the aggregated responses and reviews to produce a refined, consensus-based answer. The automation should not include any error handling, logging, or notifications beyond the described steps.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #107 — `wf-00001` (targeted / `regression_pinned` | tier=`intermediate` | cluster=`c-00001` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 6 / 10
- **Active Triggers:** Trigger on New Client Form Submission (googleSheetsTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 6 nodes | triggers: 1 event | ai-subnodes: 1
Nodes:
- Trigger on New Client Form Submission (googleSheetsTrigger [rowAdded], everyMinute)
- Extract and Structure Client Data (set)
- Client Checklist (set)
- Personalize Using Gemini (chainLlm)
- Send Email to Client (gmail [send])
Flow (event trigger):
- Trigger on New Client Form Submission -> Extract and Structure Client Data -> Client Checklist -> Personalize Using Gemini -> Send Email to Client
AI Attachments:
- Personalize Using Gemini <- lm: Google Gemini Chat Model (Google Gemini, gemini-2.0-flash)
```

- **concise_request:** When a new client form submission is added to a Google Sheet, extract client data, generate a personalized onboarding checklist using Google Gemini, and send a welcome email via Gmail.
- **detailed_request:** When a new client form submission is added to a Google Sheet, extract and structure the client data, define a default onboarding checklist, use Google Gemini to personalize the checklist and compose the email body, and send the welcome email to the client via Gmail. This automation runs every minute to ensure timely processing of new submissions. The AI personalization step uses the Google Gemini Chat Model (gemini-2.0-flash) to tailor the content based on the extracted client information. The workflow ensures that each new client receives a customized welcome email with their specific onboarding checklist attached.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #108 — `wf-06321` (targeted / `regression_pinned` | tier=`complex` | cluster=`c-05886` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 116 / 324
- **Active Triggers:** Stage 5 trigger (executeWorkflowTrigger), Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 116 nodes | triggers: 2 manual | branches: 18 | merges: 13 | loops: 1
Triggers:
- [manual] Stage 5 trigger (executeWorkflowTrigger)
- [manual] Manual trigger (manualTrigger)
Services: gmail [send] x7
Core Steps: dataTable [get/table:delete/table] x26; httpRequest [GET/POST/PUT; app.asana.com,api.clickup.com] x20; set x19; splitOut x11; if x8; convertToFile x5; executeWorkflow x5; merge x5; aggregate x3; filter x2; (+3 more)
Topology Highlights:
- Branch If Table Exists (stage 5) (if, id exists): true->Get All Rows; false->Create Lookup Table...
- Branch If No Parent Task (if, parent empty): true->Lookup Asana Project; false->Get Parent Asana Task
- Branch If Not Subtask (if, $('Set Essential Asan... empty): true->Add Task To Section; false->Get ClickUp Task Data
- Branch If Any Field Values (if, custom_fields.some true): true->Create Fields Array; false->If Priority Exists
- (+5 more If/Switch branches)
- Batch loops (1): Loop Over Tasks
- Merges (13): Merge CSV Files, Wait for all lookup tab..., Join ClickUp Lists (sta..., Get Unmatched ClickUp T... (+9)
- Parallel fanout (4): Call '5. Tasks Migrat...->4 parallel; Send Success Message...->4 parallel; Set Workflow Environm...->2 parallel (+1)
Terminal Outputs:
- Send Asana Credentials Error (gmail [send])
- Send Asana Workspace ID Error (gmail [send])
- Send ClickUp Credentials Error (gmail [send])
- Send ClickUp Workspace ID Error (gmail [send])
- Wait for all lookup tables to be deleted (merge, combine)
- Send Success Message (stage 5) (gmail [send])
```

- **concise_request:** Create a workflow that manually triggers a ClickUp to Asana migration, transferring users, spaces, lists, custom fields, tasks, and attachments, using API calls, data tables, and Gmail for notifications.
- **detailed_request:** Design an automation that manually triggers a workflow to migrate ClickUp users, spaces, lists, custom fields, tasks, subtasks, comments, checklists, and attachments to Asana. The workflow should use API calls to ClickUp and Asana, data tables to prevent duplicates, and Gmail to send progress and error notifications. It should include branches to handle conditions like existing tables, parent tasks, and subtasks, and use loops to process tasks in batches. The workflow should also merge CSV files, wait for lookup tables to be deleted, and send success messages via Gmail after migration completes.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #109 — `wf-00961` (targeted / `multi_schedule` | tier=`intermediate` | cluster=`c-00946` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 12 / 12
- **Active Triggers:** Poll New Job Emails (scheduleTrigger), Webhook - New Job Message (webhook)
- **Raw Schedule(s):** Poll New Job Emails: cron '*/20 * * * *'
- **Timezone:** `none`
- **Triage Risk Flags:** `incomplete_schedule(cron '*/20 * * * *')`

**Filtered Graph Digest:**
```text
Summary: 12 nodes | triggers: 2 event | branches: 1 | merges: 1 | ai-subnodes: 1
Nodes:
- Poll New Job Emails (scheduleTrigger, cron '*/20 * * * *')
- Webhook - New Job Message (webhook [POST], responseNode)
- Prepare Message Context (set)
- Python - Detect Job Message (code, python)
- Filter Relevant Jobs (filter)
- Wait 1 - Rate Limit (wait)
- AI - Generate Tailored Reply (agent)
- JS - Format Reply (code)
- Wait 2 - Review Buffer (wait)
- Send Tailored Reply (httpRequest [POST], api.sendgrid.com)
- Update Google Sheet Tracker (httpRequest [POST], sheets.googleapis.com)
Flow (event trigger):
- Poll New Job Emails -> Prepare Message Context
- Webhook - New Job Message -> Prepare Message Context
- Prepare Message Context (merge <- Poll New Job Emails, Webhook - New Job Message) -> Python - Detect Job Message -> Filter Relevant Jobs -> Wait 1 - Rate Limit -> AI - Generate Tailored Reply -> JS - Format Reply -> Wait 2 - Review Buffer
- Wait 2 - Review Buffer -> [Send Tailored Reply, Update Google Sheet Tracker]
AI Attachments:
- AI - Generate Tailored Reply <- lm: OpenAI Chat Model (OpenAI, gpt-4.1-mini)
```

- **concise_request:** Every 20 minutes, poll new job emails and LinkedIn messages, filter relevant ones, generate tailored replies using GPT-4.1-mini, and log responses in Google Sheets.
- **detailed_request:** Every 20 minutes, poll new job emails and receive new job messages via a webhook, then prepare the message context. Use a Python script to detect job messages, filter relevant ones, wait for rate limiting, generate a tailored reply using the OpenAI Chat Model (GPT-4.1-mini), format the reply with JavaScript, wait for a review buffer, then send the reply via SendGrid and update a Google Sheets tracker. This automation runs every 20 minutes without manual intervention.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #110 — `wf-06759` (targeted / `multi_schedule` | tier=`intermediate` | cluster=`c-06269` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 14 / 14
- **Active Triggers:** Poll CMS for Updated Pages (scheduleTrigger), Webhook - New or Updated Content (webhook)
- **Raw Schedule(s):** Poll CMS for Updated Pages: cron '0 */6 * * *'
- **Timezone:** `none`
- **Triage Risk Flags:** `incomplete_schedule(cron '0 */6 * * *')`

**Filtered Graph Digest:**
```text
Summary: 14 nodes | triggers: 2 event | branches: 1 | merges: 1 | ai-subnodes: 1
Nodes:
- Poll CMS for Updated Pages (scheduleTrigger, cron '0 */6 * * *')
- Webhook - New or Updated Content (webhook [POST], responseNode)
- Prepare Content Context (set)
- Wait For Data (wait)
- Fetch Google AI Overview Data (httpRequest [GET], www.googleapis.com)
- Python - Detect GEO Gaps (code, python)
- Filter Pages Needing Optimization (filter)
- Wait 1 - Rate Limit (wait)
- AI - Generate GEO Optimizations (agent)
- JS - Format GEO Output (code)
- Wait 2 - Review Buffer (wait)
- Push Optimizations to CMS (httpRequest [PATCH], your-cms-api.com)
- Update GEO Tracker Sheet (httpRequest [POST], sheets.googleapis.com)
Flow (event trigger):
- Poll CMS for Updated Pages -> Prepare Content Context
- Webhook - New or Updated Content -> Prepare Content Context
- Prepare Content Context (merge <- Poll CMS for Updated Pages, Webhook - New or Updated Co...) -> Wait For Data -> Fetch Google AI Overview Data -> Python - Detect GEO Gaps -> Filter Pages Needing Optimization -> Wait 1 - Rate Limit -> AI - Generate GEO Optimizations -> JS - Format GEO Output -> Wait 2 - Review Buffer
- Wait 2 - Review Buffer -> [Push Optimizations to CMS, Update GEO Tracker Sheet]
AI Attachments:
- AI - Generate GEO Optimizations <- lm: OpenAI Chat Model (OpenAI, gpt-4.1-mini)
```

- **concise_request:** Trigger on scheduled CMS polls and webhooks to detect updated pages, analyze Google AI Overviews with GPT-4, generate optimizations, and push changes to CMS and Sheets.
- **detailed_request:** Build a flow that triggers every 6 hours via a scheduled CMS poll and on new or updated content via a webhook. Prepare the content context, wait for data, fetch Google AI Overview data, detect GEO gaps with Python, filter pages needing optimization, wait for rate limits, generate GEO optimizations using the OpenAI gpt-4.1-mini model, format the output with JavaScript, wait for a review buffer, then push optimizations to the CMS and update a GEO tracker sheet.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #111 — `wf-03120` (targeted / `multi_schedule` | tier=`intermediate` | cluster=`c-02991` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 15 / 15
- **Active Triggers:** Daily Morning Trigger (scheduleTrigger)
- **Raw Schedule(s):** Daily Morning Trigger: cron '0 8 * * *'
- **Timezone:** `none`
- **Triage Risk Flags:** `incomplete_schedule(cron '0 8 * * *')`

**Filtered Graph Digest:**
```text
Summary: 15 nodes | triggers: 1 event | branches: 1 | ai-subnodes: 5
Nodes:
- Daily Morning Trigger (scheduleTrigger, cron '0 8 * * *')
- Configuration (set)
- Get Labeled Newsletters (gmail [getAll])
- Filter Out Empty Results (filter)
- Combine All Newsletters (aggregate)
- AI Newsletter Analyst (agent)
- Format for Slack (code)
- Send to Slack (slack [post])
- Split Out Questions (splitOut)
- Save Questions to Notion (notion [databasePage])
Flow (event trigger):
- Daily Morning Trigger -> Configuration -> Get Labeled Newsletters -> Filter Out Empty Results -> Combine All Newsletters -> AI Newsletter Analyst
- AI Newsletter Analyst -> [Format for Slack, Split Out Questions]
- Format for Slack -> Send to Slack
- Split Out Questions -> Save Questions to Notion
AI Attachments:
- AI Newsletter Analyst <- lm: OpenRouter Chat Model (OpenRouter, google/gemini-2.5-flash), memory: Conversation Memory (memoryBufferWindow), parser: Structured Output Parser (outputParserStructured) <- [lm: Output Parser Model (OpenRouter, google/gemini-2.5-flash)], tool: Perplexity Research Tool (perplexityTool, sonar-pro)
```

- **concise_request:** Trigger daily at 8 AM to fetch labeled Gmail newsletters, analyze them with Gemini via OpenRouter, format insights for Slack, and save questions to Notion.
- **detailed_request:** Build a flow that triggers daily at 8 AM, fetches labeled newsletters from Gmail in the last 24 hours, combines their content, and uses the OpenRouter Chat Model (google/gemini-2.5-flash) with conversation memory to generate an AI intelligence brief. Format the brief for Slack and send it, then extract and save any content-inspiring questions to a Notion database. Use the Perplexity Research Tool (sonar-pro) for additional context during analysis. Ensure the flow filters out empty results and handles the structured output parsing with the same model.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #112 — `wf-02074` (targeted / `multi_schedule` | tier=`simple` | cluster=`c-02020` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** Manual trigger (manualTrigger), 8:30 AM/PM IST (scheduleTrigger)
- **Raw Schedule(s):** 8:30 AM/PM IST: daily at 08:30, 20:30
- **Timezone:** `Asia/Kolkata`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 event, 1 manual | timezone: Asia/Kolkata | merges: 1
Nodes:
- Manual trigger (manualTrigger)
- 8:30 AM/PM IST (scheduleTrigger, daily at 08:30, 20:30)
- Get Trending (httpRequest [GET], api.coingecko.com)
- Format Message (function)
- Send Telegram Message (telegram)
Flow (manual, event trigger):
- Manual trigger -> Get Trending
- 8:30 AM/PM IST -> Get Trending
- Get Trending (merge <- Manual trigger, 8:30 AM/PM IST) -> Format Message -> Send Telegram Message
```

- **concise_request:** Automate sending trending cryptocurrency updates from CoinGecko API to Telegram twice daily at 8:30 AM and PM IST using a manual trigger and scheduled trigger.
- **detailed_request:** Automatically fetch trending cryptocurrency data from the CoinGecko public API at 8:30 AM and 8:30 PM IST every day, format it into a user-friendly message, and send it to a Telegram group or channel. The workflow should support both manual execution for testing and scheduled runs. When triggered, the workflow should retrieve the data via an HTTP request, process it using a formatting function, and then send the formatted message through the Telegram bot. The workflow should merge both manual and scheduled triggers before proceeding to format and send the message.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #113 — `wf-01934` (targeted / `multi_schedule` | tier=`simple` | cluster=`c-01887` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 4 / 4
- **Active Triggers:** Manual Trigger (manualTrigger), Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: cron '0 9 * * 1-5'
- **Timezone:** `none`
- **Triage Risk Flags:** `incomplete_schedule(cron '0 9 * * 1-5')`

**Filtered Graph Digest:**
```text
Summary: 4 nodes | triggers: 1 event, 1 manual | merges: 1
Nodes:
- Manual Trigger (manualTrigger)
- Schedule Trigger (scheduleTrigger, cron '0 9 * * 1-5')
- OpenAI Content Generation (openAi [complete], gpt-3.5-turbo)
- LinkedIn Post (linkedIn [post:create])
Flow (manual, event trigger):
- Manual Trigger -> OpenAI Content Generation
- Schedule Trigger -> OpenAI Content Generation
- OpenAI Content Generation (merge <- Manual Trigger, Schedule Trigger) -> LinkedIn Post
```

- **concise_request:** Create an automation that triggers manually or on weekdays at 9 AM to generate LinkedIn posts using OpenAI GPT and automatically post them.
- **detailed_request:** Build a flow that triggers manually or on weekdays at 9 AM, uses OpenAI GPT-3.5-turbo to generate LinkedIn post content based on a predefined prompt, and automatically posts the generated content publicly on LinkedIn. The flow should merge content from both manual and scheduled triggers before sending it to the LinkedIn post node. Ensure the schedule is set to run every weekday at 9 AM without any additional modifications.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #114 — `wf-07549` (targeted / `multi_schedule` | tier=`complex` | cluster=`c-07042` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 23 / 23
- **Active Triggers:** Poll - Periodic Facility Refresh (scheduleTrigger), Webhook - Emergency Request (webhook)
- **Raw Schedule(s):** Poll - Periodic Facility Refresh: cron '*/5 * * * *'
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 23 nodes | triggers: 2 event | branches: 2 | merges: 3 | ai-subnodes: 1
Triggers:
- [event] Poll - Periodic Facility Refresh (scheduleTrigger, cron '*/5 * * * *')
- [event] Webhook - Emergency Request (webhook [POST], responseNode)
Services: OpenAI [gpt-4.1-mini]
Core Steps: code x7; httpRequest [GET/POST; maps.googleapis.com,api.healthdata.gov,sheets.googleapis.com] x6; respondToWebhook x2; wait x2; agent; filter; set
AI Providers & Models:
- OpenAI: gpt-4.1-mini
AI Attachments:
- AI - Generate Routing Message <- lm: OpenAI Chat Model (OpenAI, gpt-4.1-mini)
Topology Highlights:
- Merges (3): Prepare Location Context, JS - Merge & Deduplicat..., Webhook Response - Send...
- Parallel fanout (2): Filter - Valid Location->3 parallel; Wait - Review Buffer->2 parallel
Terminal Outputs:
- Webhook Response - Send Result (respondToWebhook, json)
- Webhook Response - Error (respondToWebhook, json)
```

- **concise_request:** Create an automation that polls every 5 minutes for nearby hospitals using Google Maps, ranks them with GPT-4.1-mini based on severity and distance, and sends the top result via Twilio when a webhook with GPS coordinates is received.
- **detailed_request:** Create an automation that polls every 5 minutes using a cron schedule '*/5 * * * *' to refresh nearby hospital data via Google Maps and health data APIs. When a webhook with POST request containing GPS coordinates and severity level is received, validate the coordinates, map severity to a score, and fetch nearby hospitals using Google Places API. Enrich the results with live ED capacity data, calculate real-time driving duration with Google Distance Matrix API, and use GPT-4.1-mini to rank facilities using a weighted composite score based on travel time, beds, and wait time adjusted by severity. Select the top-ranked facility with two backup alternatives, then generate a calm, concise routing message for the patient or dispatcher using the OpenAI Chat Model (gpt-4.1-mini). Send the result via a webhook response in JSON format, and handle errors by sending an error webhook response in JSON format.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #115 — `wf-09003` (targeted / `loops` | tier=`complex` | cluster=`c-08377` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 13 / 14
- **Active Triggers:** Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: daily
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 13 nodes | triggers: 1 event | branches: 3 | merges: 1 | loops: 2
Nodes:
- Schedule Trigger (scheduleTrigger, daily)
- Create a session (airtop)
- Create a window (airtop [window])
- Scrape course (airtop [extraction:query])
- Split course data (splitOut)
- Check offer available or not (if, original_price notEmpty)
- Loop Over Items (splitInBatches)
- Close a window (airtop [window:close])
- Terminate a session (airtop [terminate])
- Find discount (code)
- Check discount percentage 50%> (if, discount_percentage >= 50)
- Append 50% up disc data (googleSheets [append])
- Send notify course deal (telegram)
Flow (event trigger):
- Schedule Trigger -> Create a session -> Create a window -> Scrape course -> Split course data -> Check offer available or not
- Check offer available or not: [true] -> Loop Over Items | [false]: (none)
- Loop Over Items (merge <- Check offer available or not, Check discount percentage 50%>, Send notify course deal) [done] -> Close a window -> Terminate a session
- Loop Over Items [loop] -> Find discount -> Check discount percentage 50%>
- Check discount percentage 50%>: [true] -> Append 50% up disc data -> Send notify course deal -> Loop Over Items (loop back) | [false] -> Loop Over Items (loop back)
```

- **concise_request:** Run daily to scrape Udemy course discounts using Airtop, filter for 50%+ discounts, log to Google Sheets, and notify via Telegram.
- **detailed_request:** I need an automation that runs daily to monitor Udemy course discounts for specific topics. It should start by creating an Airtop browser session, open Udemy search results, and use Airtop AI extraction to scrape course data. The extracted data should be split into individual course items, and only courses with an offer (original price present) should be kept. Next, the automation should compute the discount percentage and filter for courses with a discount of 50% or more. These qualifying courses should be logged to a Google Sheets document, and a Telegram notification should be sent for each one. The workflow should close the Airtop window and terminate the session after completing the task.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #116 — `wf-03144` (targeted / `loops` | tier=`complex` | cluster=`c-03015` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 33 / 33
- **Active Triggers:** Run Manually (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 33 nodes | triggers: 1 manual | branches: 9 | merges: 6 | loops: 2
Triggers:
- [manual] Run Manually (manualTrigger)
Services: googleGemini [text:message] x2
Core Steps: code x17; if x8; convertToFile [toJson]; httpRequest [GET]; set; splitInBatches; xml
Topology Highlights:
- Branch Demo Feed Mode (if, config.mode true): true->Demo Feed XML; false->Fetch Feed
- Branch Has Relevant Sources (if, hasSources true): true->Demo Brief Mode; false->No Stories Result
- Branch Demo Brief Mode (if, config.mode true): true->Demo Brief Response; false->AI Enabled
- Branch AI Enabled (if, config.enableAI true): true->Create Research Brief; false->Evidence Only Result
- (+4 more If/Switch branches)
- Batch loops (1): Process Feeds
- Merges (6): Process Feeds, Prepare XML, Validate Brief Citations, Validate Content Citations (+2)
Terminal Outputs:
- Download Review Bundle (convertToFile [toJson])
```

- **concise_request:** Run manually to collect RSS/Atom feeds, filter by keywords, generate research briefs with Google Gemini, and create LinkedIn/newsletter drafts without automated publishing.
- **detailed_request:** Build a flow that runs manually to collect and filter RSS/Atom feeds from sources like TechCrunch and The Verge based on specific keywords. Use Google Gemini to generate structured research summaries and create ready-to-review LinkedIn and newsletter drafts. The flow should include branches to handle demo feed mode, validate sources, and decide whether to enable AI for brief creation. It should also include loops to process feeds in batches and merges to combine results. The final output should be a downloadable review bundle in JSON format.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #117 — `wf-06666` (targeted / `loops` | tier=`complex` | cluster=`c-06219` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 35 / 37
- **Active Triggers:** When Executed by Another Workflow (executeWorkflowTrigger), Manual trigger (manualTrigger), Schedule Trigger (scheduleTrigger), Telegram Trigger (telegramTrigger)
- **Raw Schedule(s):** Schedule Trigger: every 20 minutes
- **Timezone:** `none`
- **Triage Risk Flags:** `potential_invented_side_effect(noOp/dead-error)`

**Filtered Graph Digest:**
```text
Summary: 35 nodes | triggers: 2 event, 2 manual | branches: 7 | merges: 5 | loops: 1 | ai-subnodes: 3
Triggers:
- [manual] When Executed by Another Workflow (executeWorkflowTrigger)
- [manual] Manual trigger (manualTrigger)
- [event] Schedule Trigger (scheduleTrigger, every 20 minutes)
- [event] Telegram Trigger (telegramTrigger)
Services: apify [Datasets] x3; telegram x3; OpenRouter [x-ai/grok-3] x2; mongoDb [insert] x2; telegramTrigger; twitter
Core Steps: if x6; set x6; aggregate x2; chainLlm; code; executeWorkflow; filter; outputParserStructured; wait
AI Providers & Models:
- OpenRouter: OpenRouter Chat Model, x-ai/grok-3
AI Attachments:
- Basic LLM Chain <- lm: OpenRouter Chat Model1 (OpenRouter, x-ai/grok-3), parser: Structured Output Parser (outputParserStructured) <- [lm: OpenRou...
Topology Highlights:
- Branch If1 (if, value true): true->Find documents
- Branch If3 (if, message.text=="/reply"): true->Find documents
- Branch If4 (if, randomized_item regex \d{19}): true->Community search actor; false->Search keyword actor
- Branch If2 (if, $json notEmpty): true->Community filter; false->If5
- (+2 more If/Switch branches)
- Cycles (1): Increment Failure C...->Keyword/Community List
- Merges (5): Find documents, parse reply, Keyword/Community List, Get dataset items (+1)
Terminal Outputs:
- Insert documents (mongoDb [insert])
- Execute Workflow (executeWorkflow)
- Send a scraping failure message (telegram)
```

- **concise_request:** Create a Twitter reply bot that triggers manually or via Telegram, uses OpenRouter's x-ai/grok-3 model to generate replies, filters tweets with MongoDB, and sends status updates via Telegram.
- **detailed_request:** Set up an automation that triggers manually or via Telegram commands, runs every 20 minutes, and uses Apify actors to fetch tweets based on keywords or community IDs. Filter out tweets that have already been replied to using MongoDB, generate intelligent replies with OpenRouter's x-ai/grok-3 model, and post replies automatically to Twitter. Send status updates about the process via Telegram, log replies in MongoDB to avoid duplication, and handle branching logic for community and keyword searches. Use structured output parsing and conditional checks to ensure only relevant tweets are replied to, and include error handling for scraping failures by sending messages via Telegram.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #118 — `wf-05114` (targeted / `loops` | tier=`complex` | cluster=`c-04770` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 14 / 14
- **Active Triggers:** Manual Start (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 14 nodes | triggers: 1 manual | branches: 3 | merges: 1 | loops: 2
Nodes:
- Manual Start (manualTrigger)
- Get Search Criteria (googleSheets)
- Filter Search Results (filter)
- Create Paginated Search Queries (code)
- Batch Process 50 Pages (splitInBatches)
- Post to LinkedIn Search API (httpRequest [POST], google.serper.dev)
- Terminate on Error (stopAndError)
- Wait for Rate Limit (wait)
- Extract Profile Data (code)
- Deduplicate Profiles by URL (code)
- Read Existing Profiles from Sheets (googleSheets)
- Filter New Profiles (code)
- Check for New Profiles (if, $json notEmpty)
- Append New Profiles to Sheets (googleSheets [append])
Flow (manual trigger):
- Manual Start -> Get Search Criteria -> Filter Search Results -> Create Paginated Search Queries -> Batch Process 50 Pages
- Batch Process 50 Pages (merge <- Create Paginated Search Que..., Check for New Profiles, Append New Profiles to Sheets) [loop] -> Post to LinkedIn Search API
- Post to LinkedIn Search API [out0] -> Wait for Rate Limit -> Extract Profile Data -> Deduplicate Profiles by URL -> Read Existing Profiles from Sheets -> Filter New Profiles -> Check for New Profiles
- Post to LinkedIn Search API [out1] -> Terminate on Error
- Check for New Profiles: [true] -> Append New Profiles to Sheets -> Batch Process 50 Pages (loop back) | [false] -> Batch Process 50 Pages (loop back)
```

- **concise_request:** Start a manual workflow that reads search criteria from Google Sheets, uses Serper API to find LinkedIn profiles, extracts and deduplicates data, then appends new profiles back to the sheet.
- **detailed_request:** Set up an automation that starts manually, reads search criteria from a Google Sheets tab, filters active/eligible rows, creates paginated search queries, and processes them in batches of 50 pages. Use the Serper API to perform LinkedIn profile searches, wait for rate limits, extract profile data, deduplicate by URL, compare against existing profiles in the sheet, and append only new profiles back to the Google Sheets document. If an error occurs during the API call, the workflow should terminate. The process should loop until all batches are processed or no new profiles are found.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #119 — `wf-01245` (targeted / `loops` | tier=`complex` | cluster=`c-01224` | cov=`0.6667` | retries=`0`)

- **Nodes (filtered / raw):** 10 / 11
- **Active Triggers:** Trigger Everyday (scheduleTrigger)
- **Raw Schedule(s):** Trigger Everyday: daily
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 10 nodes | triggers: 1 event | branches: 3 | merges: 1 | loops: 2
Nodes:
- Trigger Everyday (scheduleTrigger, daily)
- Get Low Stock Product (googleSheets)
- Order Handling (code)
- Generate Email & PO (code)
- Switch Email & PO (switch)
- Send Order to Suplier (gmail [send])
- Loop Over Items (splitInBatches)
- Get Purchase Order (googleSheets)
- Check Record Exists Or Not (if, Order Status exists)
- Store a Purchase Order (googleSheets [append])
Flow (event trigger):
- Trigger Everyday -> Get Low Stock Product -> Order Handling -> Generate Email & PO -> Switch Email & PO
- Switch Email & PO [0: Email] -> Send Order to Suplier
- Switch Email & PO [1: Purchase Order] -> Loop Over Items
- Loop Over Items (merge <- Switch Email & PO, Check Record Exists Or Not, Store a Purchase Order) [loop] -> Get Purchase Order -> Check Record Exists Or Not
- Check Record Exists Or Not: [true] -> Loop Over Items (loop back) | [false] -> Store a Purchase Order -> Loop Over Items (loop back)
```

- **concise_request:** Automate daily inventory procurement by using Google Sheets and Gmail to fetch low-stock items, calculate reorder quantities, generate purchase orders, send emails to suppliers, and log orders in a Google Sheet.
- **detailed_request:** Automatically fetch low-stock products from a Google Sheet every day, calculate reorder quantities, generate purchase orders and emails, send emails to suppliers, and log orders in a Google Sheet. The workflow starts with a daily trigger, retrieves low-stock items from a Google Sheet, processes each item to determine reorder quantities, generates both purchase orders and emails, then routes them through a switch. Emails are sent directly to suppliers, while purchase orders are looped through to check if they already exist in the Google Sheet. If they do not exist, they are appended to the sheet. The process loops over items until all are handled, ensuring no duplicates are created and all orders are logged.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #120 — `wf-08878` (targeted / `loops` | tier=`complex` | cluster=`c-08267` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** Manual trigger (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 manual | branches: 1 | merges: 1 | loops: 1
Nodes:
- Manual trigger (manualTrigger)
- Read Google Sheets (googleSheets)
- Loop Over Items (splitInBatches)
- Update Google Sheets (googleSheets [update])
- Edit Fields (set)
Flow (manual trigger):
- Manual trigger -> Read Google Sheets -> Loop Over Items
- Loop Over Items (merge <- Read Google Sheets, Edit Fields) [done] -> Update Google Sheets
- Loop Over Items [loop] -> Edit Fields -> Loop Over Items (loop back)
```

- **concise_request:** Create a workflow that manually triggers, reads Google Sheets rows marked 'READY', processes each in a loop, edits fields, and updates the sheet with results.
- **detailed_request:** Design an automation that manually triggers, reads data from a Google Sheet filtered by rows marked as 'READY', processes each row in a loop, edits specific fields, and updates the Google Sheet to reflect the processed status and results. The workflow should start with a manual trigger, read the relevant rows from Google Sheets, split the data into batches for iterative processing, edit the fields of each row, and then update the corresponding rows in the Google Sheet to indicate they have been processed. The loop should continue until all rows are processed, and the final step should ensure the Google Sheet is updated with the latest status and any transformed data.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #121 — `wf-08910` (targeted / `branches` | tier=`complex` | cluster=`c-08296` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 24 / 24
- **Active Triggers:** Run manually (manualTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `Europe/Warsaw`
- **Triage Risk Flags:** `timezone_omitted_or_mismatched(Europe/Warsaw)`

**Filtered Graph Digest:**
```text
Summary: 24 nodes | triggers: 1 manual | timezone: Europe/Warsaw | branches: 2 | merges: 2 | loops: 1
Flow (manual trigger, compressed):
- Run manually (manualTrigger) -> [... 2 steps (set, code) ...] -> Read destination (httpRequest [GET]) -> Prepare tabs and lock (code) -> Acquire destination lock (httpRequest [POST]) -> Read existing rows (httpRequest [GET]) -> Validate existing tables (code) -> Resume an existing run? (if, $('Validate configura... true)
- Resume an existing run? (if, $('Validate configura... true): [true] -> Load recovery run (httpRequest [GET]) -> Capture run | [false] -> Start bounded Coupang run (httpRequest [POST]) -> Capture run
- Capture run (code) (merge <- Load recovery run, Start bounded Coupang run) -> Read original run input (httpRequest [GET]) -> Prepare run checkpoint (code) -> Save run checkpoint (httpRequest [POST]) -> Wait for Actor status
- Wait for Actor status (httpRequest [GET]) (merge <- Save run checkpoint, Actor succeeded?) -> Inspect Actor status (code) -> Actor succeeded? (if, finished true)
- Actor succeeded? (if, finished true): [true] -> Fetch complete bounded dataset (httpRequest [GET]) -> Plan price observations (code) -> Write prices history and run log (httpRequest [POST]) -> Prepare lock release (code) -> Release destination lock (httpRequest [POST]) -> Run summary (code) | [false] -> Wait for Actor status (loop back)
```

- **concise_request:** Run manually to scrape Coupang product-option prices using Apify, validate Google Sheets structure, lock the sheet, track price history, and release the lock upon completion.
- **detailed_request:** Set up an automation that runs manually to scrape Coupang product-option prices using the Apify FalconScrape Coupang Listings Scraper, validate the structure of a Google Sheets destination, lock the sheet to prevent conflicts, track price history, and release the lock upon completion. The workflow should first read the destination Google Sheets document, prepare tabs and lock the sheet via an HTTP request, then check if an existing run should be resumed. If not, start a new bounded Coupang run, capture the run details, and wait for the Actor status. If the Actor succeeds, fetch the complete dataset, plan price observations, write the price history and run log to the sheet, prepare and release the lock, and generate a run summary. If the Actor fails, wait for the status again in a loop until it succeeds.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #122 — `wf-06983` (targeted / `branches` | tier=`intermediate` | cluster=`c-06515` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 7 / 10
- **Active Triggers:** Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: every 5 seconds
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 7 nodes | triggers: 1 event | branches: 1 | merges: 1
Nodes:
- Schedule Trigger (scheduleTrigger, every 5 seconds)
- Get Status (redis [get])
- Redis Key exists (if, workflowStatus notEmpty)
- Continue if Idle (filter)
- Set Running (redis [set])
- Execute Workflow (executeWorkflow)
- Set Idle (redis [set])
Flow (event trigger):
- Schedule Trigger -> Get Status -> Redis Key exists
- Redis Key exists: [true] -> Continue if Idle -> Set Running | [false] -> Set Running
- Set Running (merge <- Redis Key exists, Continue if Idle) -> Execute Workflow -> Set Idle
```

- **concise_request:** Prevent overlapping executions of a scheduled workflow using Redis by checking its status every 5 seconds and controlling execution based on a Redis key.
- **detailed_request:** Build a flow that checks every 5 seconds using a schedule trigger whether a main workflow is idle or running by reading a Redis key. If the Redis key indicates the workflow is idle, set the key to 'running' and execute the main workflow, then set the key back to 'idle' after completion. If the key indicates the workflow is already running, skip execution to prevent overlaps. Use Redis commands to get, set, and check the status of the workflow, and ensure only one instance of the workflow runs at a time.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #123 — `wf-06952` (targeted / `branches` | tier=`complex` | cluster=`c-06484` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 23 / 23
- **Active Triggers:** Manual Trigger: Run Churn Analysis (manualTrigger), Trigger: Receive Tickets for Scoring (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 23 nodes | triggers: 1 event, 1 manual | branches: 2 | merges: 2 | loops: 1 | ai-subnodes: 6
Triggers:
- [manual] Manual Trigger: Run Churn Analysis (manualTrigger)
- [event] Trigger: Receive Tickets for Scoring (webhook [POST], responseNode)
Services: OpenAI [gpt-5-mini]; emailSend; googleSheetsTool; hubspot [deal:getAll]
Core Steps: code x4; outputParserStructured x2; agent; chainLlm; httpRequestTool [POST]; markdown; mcpClientTool; merge; respondToWebhook; sentimentAnalysis; (+3 more)
AI Providers & Models:
- OpenAI: gpt-5-mini
AI Attachments:
- AI: Analyze Ticket Sentiment <- lm: Config: Set LLM for Agent & Chains (OpenAI, gpt-5-mini)
- AI Agent: Gather Customer Data <- lm: Config: Set LLM for Agent & Chains (OpenAI, gpt-5-mini), tool: Tool: Get HubSpot Data (mcpClientTool), parser: AI: Structur...
- AI Chain: Analyze for Churn Risk <- lm: Config: Set LLM for Agent & Chains (OpenAI, gpt-5-mini), parser: AI: Structure Alert Email (outputParserStructured)
Topology Highlights:
- Batch loops (1): Start Loop: For Each Deal
- Merges (2): Merge: Consolidate Results, Start Loop: For Each Deal
Terminal Outputs:
- Respond: Return Total Score Export to Sheets (respondToWebhook)
```

- **concise_request:** Run a manual or webhook-triggered churn analysis using HubSpot and Google Sheets data with OpenAI's gpt-5-mini to predict customer churn risk and send alerts.
- **detailed_request:** Automatically fetch customer support tickets via webhook, analyze their sentiment using OpenAI's gpt-5-mini model, gather HubSpot deal data, and evaluate churn risk by combining ticket sentiment, deal details, and product usage trends. Use a loop to process each HubSpot deal, merge results, and generate structured email alerts with OpenAI's gpt-5-mini model. Export the final churn risk scores to Google Sheets and return the results via webhook. The workflow should run manually on demand or automatically when new tickets are received, using the specified AI model for all analysis and decision-making steps.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #124 — `wf-08145` (targeted / `branches` | tier=`intermediate` | cluster=`c-07586` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 10 / 10
- **Active Triggers:** When Facebook Lead Received (facebookLeadAdsTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 10 nodes | triggers: 1 event | branches: 2 | merges: 1
Nodes:
- When Facebook Lead Received (facebookLeadAdsTrigger)
- Fetch Lead from Sheets (googleSheets)
- Check If Row Exists (if, row_number empty)
- Upsert Lead in Sheets (googleSheets [appendOrUpdate])
- Check If Contacted (if, contacted? false and dnd false)
- Set Address Fields (set)
- Add Calcom Params (code)
- Send WhatsApp Message (whatsApp [send])
- Save Session to Redis (redis [push])
- Mark Contacted in Sheets (googleSheets [update])
Flow (event trigger):
- When Facebook Lead Received -> Fetch Lead from Sheets -> Check If Row Exists
- Check If Row Exists: [true] -> Upsert Lead in Sheets -> Set Address Fields | [false] -> Check If Contacted
- Set Address Fields (merge <- Upsert Lead in Sheets, Check If Contacted) -> Add Calcom Params -> Send WhatsApp Message -> Save Session to Redis -> Mark Contacted in Sheets
- Check If Contacted: [true] -> Set Address Fields | [false]: (none)
```

- **concise_request:** Trigger on new Facebook Lead Ads, check Google Sheets for existing lead, generate Cal.com booking details, and send WhatsApp message with personalized booking link.
- **detailed_request:** Build a flow that triggers when a new lead is received via Facebook Lead Ads. Check Google Sheets to see if the lead already exists. If it does, update the sheet and set address fields; if not, check if the lead has been contacted before. Generate Cal.com autofill parameters, send a WhatsApp message with the booking link, save the session state in Redis, and mark the lead as contacted in the Google Sheet.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #125 — `wf-01599` (targeted / `branches` | tier=`intermediate` | cluster=`c-01564` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 6 / 6
- **Active Triggers:** Schedule Trigger (scheduleTrigger)
- **Raw Schedule(s):** Schedule Trigger: Mon at 09:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 6 nodes | triggers: 1 event | branches: 1 | ai-subnodes: 2
Nodes:
- Schedule Trigger (scheduleTrigger, Mon at 09:00)
- AI Agent (agent)
- Gmail (gmail [send])
- Notion (notion [databasePage:update])
Flow (event trigger):
- Schedule Trigger -> AI Agent
- AI Agent -> [Notion, Gmail]
AI Attachments:
- AI Agent <- lm: OpenRouter Chat Model (OpenRouter, perplexity/sonar-deep-research), tool: Think (toolThink)
```

- **concise_request:** Run weekly on Monday at 09:00 using an AI agent via OpenRouter to research new AI tools, save results to Notion, and send a report via Gmail.
- **detailed_request:** Every Monday at 09:00, use an AI agent connected to the OpenRouter platform with the perplexity/sonar-deep-research model to research recent and innovative artificial intelligence tools. The AI agent should generate a curated report on no-code, productivity, and analytics tools launched or popularized in the last three months. Save the results to a Notion database page and send the report as an email through Gmail. The workflow should follow the defined schedule precisely and execute the AI research, data storage, and email sending steps in sequence without additional conditions or branches.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #126 — `wf-04178` (targeted / `branches` | tier=`intermediate` | cluster=`c-03961` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 16 / 16
- **Active Triggers:** Webhook Trigger (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 16 nodes | triggers: 1 event | branches: 2 | merges: 2 | ai-subnodes: 4
Nodes:
- Webhook Trigger (webhook [POST])
- Workflow Configuration (set)
- Check Evaluation Type (if, $('Workflow Configura... exists)
- Fetch Regulatory Database (httpRequest [GET])
- Split Components (splitOut)
- Automotive Compliance Evaluator (agent)
- Aggregate Results (aggregate)
- Calculate Risk Score (code)
- Enrich with Metadata (set)
- Check Compliance Status (if, $('Calculate Risk Sco... > 70 or $('Enric...)
- Log Non-Compliant to Database (httpRequest [POST])
- Respond to Webhook (respondToWebhook, json)
Flow (event trigger):
- Webhook Trigger -> Workflow Configuration -> Check Evaluation Type
- Check Evaluation Type: [true] -> Split Components -> Automotive Compliance Evaluator | [false] -> Fetch Regulatory Database -> Automotive Compliance Evaluator
- Automotive Compliance Evaluator (merge <- Fetch Regulatory Database, Split Components) -> Aggregate Results -> Calculate Risk Score -> Enrich with Metadata -> Check Compliance Status
- Check Compliance Status: [true] -> Log Non-Compliant to Database -> Respond to Webhook | [false] -> Respond to Webhook
- Respond to Webhook (merge <- Check Compliance Status, Log Non-Compliant to Database)
AI Attachments:
- Automotive Compliance Evaluator <- lm: OpenAI Chat Model (OpenAI, gpt-4.1-mini), parser: Structured Output Parser (outputParserStructured), tool: Calculator (toolCalculator), tool: Performance Simulation Tool (toolCode)
```

- **concise_request:** Trigger a webhook to evaluate automotive components using OpenAI GPT-4.1-mini and regulatory APIs, splitting components or fetching context as needed, then aggregate results and log non-compliant items.
- **detailed_request:** Create an automation that triggers on a webhook POST request, sets workflow configuration, and checks if the payload contains multiple components. If so, split each component and evaluate them separately using a LangChain agent with OpenAI GPT-4.1-mini, structured output parser, calculator tool, and performance simulation tool. If not, fetch regulatory database context by component type before evaluation. Aggregate results, calculate a risk score, enrich with metadata, and check if the risk score exceeds 70 or if metadata indicates non-compliance. If true, log non-compliant results to a database. Respond to the webhook with the evaluation outcome, merging results from both compliance checks and database logging.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #127 — `wf-03990` (targeted / `error_handling` | tier=`intermediate` | cluster=`c-03783` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 6 / 6
- **Active Triggers:** Error Trigger (errorTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 6 nodes | triggers: 1 error
Error Flow (error trigger):
- Error Trigger (errorTrigger) -> set_recipient_EMAIL/NUMBER (set) -> separate items (code) -> Send message (whatsApp [send]) -> Wait (wait) -> Send Email (gmail [send])
```

- **concise_request:** Trigger on workflow errors, extract recipient info, send immediate WhatsApp alerts followed by a delayed Gmail email notification.
- **detailed_request:** Automatically fetch error events from other workflows, extract recipient email and phone number, split into separate items, send an immediate WhatsApp message, wait for a set duration, then send a formal Gmail email as a record. The workflow should trigger whenever an error occurs in another workflow, extract the necessary contact details, and send alerts through both WhatsApp and Gmail. First, send a WhatsApp message to notify the recipient immediately, then after a delay, send a detailed email via Gmail for documentation purposes. Ensure the sequence of actions is followed precisely with no steps omitted.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #128 — `wf-07680` (targeted / `error_handling` | tier=`complex` | cluster=`c-07164` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 16 / 16
- **Active Triggers:** Schedule Trigger (scheduleTrigger), Error Trigger (errorTrigger)
- **Raw Schedule(s):** Schedule Trigger: cron '0 10 * * 1-5'
- **Timezone:** `none`
- **Triage Risk Flags:** `incomplete_schedule(cron '0 10 * * 1-5')`

**Filtered Graph Digest:**
```text
Summary: 16 nodes | triggers: 1 event, 1 error | branches: 2 | merges: 1 | loops: 1 | ai-subnodes: 3
Nodes:
- Schedule Trigger (scheduleTrigger, cron '0 10 * * 1-5')
- Fetch Overdue POs from Airtable (airtable [search], table=tbljnudRYQrW7ASRM)
- AI Agent: Agent Writer (agent)
- Create Calendar Event (googleCalendar)
- Save Calendar Link to Airtable (airtable [update], table=tbljnudRYQrW7ASRM)
- Send Slack Notification (slack [post])
- Send Email Confirmation (gmail [send])
- Process Each PO Individually (splitInBatches)
- If (if, Supplier Email notEmpty)
- Initial Slack Alert (slack [post])
- Send a message (slack [post])
Flow (event trigger):
- Schedule Trigger -> Fetch Overdue POs from Airtable -> Process Each PO Individually
- Process Each PO Individually (merge <- Fetch Overdue POs from Airt..., Send Email Confirmation) [done] -> Initial Slack Alert
- Process Each PO Individually [loop] -> If
- If: [true] -> AI Agent: Agent Writer -> Create Calendar Event -> Save Calendar Link to Airtable -> Send Slack Notification -> Send Email Confirmation -> Process Each PO Individually (loop back) | [false] -> Send a message
AI Attachments:
- AI Agent: Agent Writer <- lm: AI Model: GPT-4 Screening Engine (OpenAI, gpt-4o-mini), memory: AI Memory: Candidate Context (memoryBufferWindow), parser: Parse AI Output (Structured JSON) (outputParserStructured)
Error Flow (error trigger):
- Error Trigger (errorTrigger) -> Slack - Error Alert (slack [post])
```

- **concise_request:** Automate scheduling supplier follow-ups from Airtable POs older than 30 days using GPT-4, Google Calendar, Slack, and Gmail every weekday at 10 AM.
- **detailed_request:** Automatically fetch overdue purchase orders from Airtable every weekday at 10 AM, process each one individually, and use GPT-4 to generate a meeting agenda and next steps. For each valid supplier email, create a Google Calendar event, save the event link back to Airtable, send a Slack notification, and confirm via email. If a supplier email is missing, send a message to Slack. In case of errors, alert via Slack.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #129 — `wf-05679` (targeted / `error_handling` | tier=`intermediate` | cluster=`c-05288` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 16 / 16
- **Active Triggers:** Telegram Trigger (telegramTrigger), Workflow Error Handler (errorTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 16 nodes | triggers: 1 event, 1 error | branches: 1 | ai-subnodes: 5
Nodes:
- Telegram Trigger (telegramTrigger)
- Extract Query & Chat ID (set)
- Classify Intent with AI (agent)
- Is Price Check Intent? (if)
- Fetch OHLC Data from TwelveData (httpRequest)
- Analyze Price Trends with AI (agent)
- Structure Analysis Data (set)
- Format Message for Telegram (agent)
- Send Analysis to Telegram (telegram)
Flow (event trigger):
- Telegram Trigger -> Extract Query & Chat ID -> Classify Intent with AI -> Is Price Check Intent?
- Is Price Check Intent?: [true] -> Fetch OHLC Data from TwelveData -> Analyze Price Trends with AI -> Structure Analysis Data -> Format Message for Telegram -> Send Analysis to Telegram | [false]: (none)
AI Attachments:
- Classify Intent with AI <- lm: OpenAI GPT-4o-mini (OpenAI), parser: Parse Intent JSON (outputParserStructured)
- Analyze Price Trends with AI <- lm: OpenAI GPT-4o-mini Analysis (OpenAI), parser: Parse Analysis JSON (outputParserStructured)
- Format Message for Telegram <- lm: OpenAI GPT-4o-mini Formatter (OpenAI)
Error Flow (error trigger):
- Workflow Error Handler (errorTrigger) -> Send Error Email (gmail)
```

- **concise_request:** Trigger a Telegram bot to classify user intent, fetch crypto price data from TwelveData using GPT-4o-mini, and send analysis back to the user.
- **detailed_request:** Automatically fetch user messages from Telegram, extract the query and chat ID, use GPT-4o-mini to classify the intent, check if it's a price check request, fetch OHLC data from TwelveData if true, analyze the price trends with GPT-4o-mini, structure the analysis data, format the message using GPT-4o-mini, and send the analysis back to the user via Telegram. If an error occurs during the workflow, send an error email through Gmail.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #130 — `wf-08521` (targeted / `error_handling` | tier=`intermediate` | cluster=`c-07944` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 18 / 18
- **Active Triggers:** Telegram: Breakdown Report (telegramTrigger), On Workflow Error (errorTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 18 nodes | triggers: 1 event, 1 error | branches: 2 | ai-subnodes: 1
Nodes:
- Telegram: Breakdown Report (telegramTrigger)
- Normalise Intake Data (code)
- Split Into Vendor Items (code)
- Send Vendor Quote Request Emails (gmail [sendAndWait])
- Wait for Vendor Reply Window (wait)
- If (if, data.approved exists)
- Aggregate Vendor Quotes (code)
- AI Agent: Analyse & Rank Vendor Quotes (agent)
- Parse AI Analysis (code)
- Email PM: Vendor Comparison + Approval Request (gmail [sendAndWait])
- Wait for PM Approval Response (wait)
- Approved? (if, data.approved exists)
- Email PM: Rejection Notice (gmail [send])
- Send Booking Confirmation to Vendor (gmail [send])
- Notify Foreman via Telegram: Booking Confirmed (telegram)
Flow (event trigger):
- Telegram: Breakdown Report -> Normalise Intake Data -> Split Into Vendor Items -> Send Vendor Quote Request Emails -> Wait for Vendor Reply Window -> If
- If: [true] -> Aggregate Vendor Quotes -> AI Agent: Analyse & Rank Vendor Quotes -> Parse AI Analysis -> Email PM: Vendor Comparison + Approval Request -> Wait for PM Approval Response -> Approved? | [false]: (none)
- Approved?: [true] -> [Notify Foreman via Telegram: Booking..., Send Booking Confirmation to Vendor] | [false] -> Email PM: Rejection Notice
AI Attachments:
- AI Agent: Analyse & Rank Vendor Quotes <- lm: Azure OpenAI Chat Model (Azure OpenAI, gpt-4o-mini)
Error Flow (error trigger):
- On Workflow Error (errorTrigger) -> Slack – Send Error Alert (slack [post])
```

- **concise_request:** Trigger a workflow when a Telegram breakdown report is received, send rental quotes to vendors, use Azure OpenAI to rank quotes, and notify the foreman and project manager via email and Telegram.
- **detailed_request:** Set up an automation that triggers when a site foreman sends a breakdown report via Telegram. Normalize the intake data, split it into vendor items, and send quote requests to five vendors via Gmail. Wait for vendor replies, then aggregate the quotes and use Azure OpenAI's gpt-4o-mini model to analyze and rank them. Email the project manager with a comparison table and approval request. If approved, notify the foreman via Telegram and send a booking confirmation to the vendor. If rejected, send a rejection notice to the project manager. If the workflow encounters an error, send an alert to Slack.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #131 — `wf-03847` (targeted / `error_handling` | tier=`intermediate` | cluster=`c-03649` | cov=`1.0` | retries=`2`)

- **Nodes (filtered / raw):** 13 / 13
- **Active Triggers:** Daily Inventory Check (scheduleTrigger), On Workflow Error (errorTrigger)
- **Raw Schedule(s):** Daily Inventory Check: daily at 07:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 13 nodes | triggers: 1 event, 1 error | branches: 3 | merges: 1
Nodes:
- Daily Inventory Check (scheduleTrigger, daily at 07:00)
- Set Detector Configuration (set)
- Fetch Shopify Orders (shopify [getAll])
- Fetch Shopify Products (shopify [product:getAll])
- Merge Orders and Products (merge, append)
- Identify Dead Inventory (code)
- If Dead Inventory Found (if, status!="clean")
- Prepare CSV Report Data (code)
- Create Dead Inventory CSV (convertToFile)
- Email Dead Inventory Report (gmail [send])
- Send CSV Report to Slack (slack [file])
Flow (event trigger):
- Daily Inventory Check -> Set Detector Configuration
- Set Detector Configuration -> [Fetch Shopify Orders, Fetch Shopify Products]
- Fetch Shopify Orders -> Merge Orders and Products
- Fetch Shopify Products -> Merge Orders and Products
- Merge Orders and Products (merge <- Fetch Shopify Orders, Fetch Shopify Products) -> Identify Dead Inventory -> If Dead Inventory Found
- If Dead Inventory Found: [true] -> Prepare CSV Report Data -> Create Dead Inventory CSV | [false]: (none)
- Create Dead Inventory CSV -> [Email Dead Inventory Report, Send CSV Report to Slack]
Error Flow (error trigger):
- On Workflow Error (errorTrigger) -> Post Error to Slack (slack [post])
```

- **concise_request:** Trigger daily at 07:00 to check Shopify inventory, identify dead products, and send CSV reports via Gmail and Slack.
- **detailed_request:** I need an automation that triggers daily at 07:00 to check Shopify inventory, identify products that haven't moved within a set window, and send CSV reports via Gmail and Slack. The workflow should start by fetching recent orders and products from Shopify, merge them, and use a code step to detect dead inventory. If dead inventory is found, it should prepare a CSV report, save it as a file, and send it via Gmail and to a designated Slack channel. If an error occurs during the workflow, it should post the error message to Slack.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #132 — `wf-05527` (targeted / `error_handling` | tier=`intermediate` | cluster=`c-05145` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 12 / 12
- **Active Triggers:** Schedule Trigger1 (scheduleTrigger), Error Trigger (errorTrigger)
- **Raw Schedule(s):** Schedule Trigger1: cron '0 9 * * *'
- **Timezone:** `none`
- **Triage Risk Flags:** `incomplete_schedule(cron '0 9 * * *')`

**Filtered Graph Digest:**
```text
Summary: 12 nodes | triggers: 1 event, 1 error | branches: 3 | merges: 1
Nodes:
- Schedule Trigger1 (scheduleTrigger, cron '0 9 * * *')
- Google Sheets - Read Guests1 (googleSheets)
- IF - Before Arrival1 (if, Stay Status=="upcoming")
- IF - During Stay1 (if, Stay Status=="checked_in")
- Set - Guest Context (Before)1 (set)
- Set - Guest Context (During)1 (set)
- AI - Generate Upsell1 (openAi, gpt-4o-mini)
- Code - Parse AI Response1 (code)
- Google Sheets - Update Row1 (googleSheets [update])
- Slack - Notify Team1 (slack [post])
Flow (event trigger):
- Schedule Trigger1 -> Google Sheets - Read Guests1
- Google Sheets - Read Guests1 -> [IF - Before Arrival1, IF - During Stay1]
- IF - Before Arrival1: [true] -> Set - Guest Context (Before)1 -> AI - Generate Upsell1 | [false]: (none)
- IF - During Stay1: [true] -> Set - Guest Context (During)1 -> AI - Generate Upsell1 | [false]: (none)
- AI - Generate Upsell1 (merge <- Set - Guest Context (Before)1, Set - Guest Context (During)1) -> Code - Parse AI Response1 -> Google Sheets - Update Row1 -> Slack - Notify Team1
Error Flow (error trigger):
- Error Trigger (errorTrigger) -> Alert on Workflow Failure (slack [post])
```

- **concise_request:** Create a daily 9:00 AM automation that reads guest data from Google Sheets, filters by stay status, generates upsell recommendations using OpenAI, updates the sheet, and notifies the team via Slack.
- **detailed_request:** Create an automation that runs every day at 9:00 AM, reads all guest rows from a Google Sheets document, splits guest records into two paths based on their stay status—'upcoming' for guests before arrival and 'checked_in' for guests during their stay. For each path, normalize guest fields into a consistent JSON structure, then use OpenAI's gpt-4o-mini model to generate upsell recommendations. Parse the AI response, update the corresponding guest row in the Google Sheets document, and send a notification to the team via Slack. If any error occurs during the workflow, send an alert to the team via Slack.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #133 — `wf-09667` (targeted / `large_40plus` | tier=`complex` | cluster=`c-08966` | cov=`0.8571` | retries=`0`)

- **Nodes (filtered / raw):** 209 / 209
- **Active Triggers:** Airtable Finalize Post Trigger (airtableTrigger), Airtable Select Chapters Image Trigger (airtableTrigger), Airtable Select Content Trigger (airtableTrigger), Create New Topic (airtableTrigger), Select Chapters Trigger (airtableTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 209 nodes | triggers: 5 event | branches: 26 | merges: 17 | loops: 14 | ai-subnodes: 13
Triggers:
- [event] Airtable Finalize Post Trigger (airtableTrigger)
- [event] Airtable Select Chapters Image Trigger (airtableTrigger)
- [event] Airtable Select Content Trigger (airtableTrigger)
- [event] Create New Topic (airtableTrigger)
- [event] Select Chapters Trigger (airtableTrigger)
Services: airtable x50; OpenAI x6; airtableTrigger x5; googleDrive x3; perplexityTool x3; editImage x2; wordpress
Core Steps: wait x28; splitOut x17; httpRequest x15; set x13; splitInBatches x12; code x11; if x8; limit x7; filter x5; aggregate x4; (+8 more)
AI Providers & Models:
- OpenAI: OpenAI Chat Model, OpenAI Chat Model1, OpenAI Chat Model2, OpenAI Chat Model3, OpenAI Chat Model4, OpenAI Chat Model5
AI Attachments:
- Initial Research <- lm: OpenAI Chat Model (OpenAI), parser: Structured Output Parser4 (outputParserStructured), tool: Message a model in Perplexity...
- Researcher <- lm: OpenAI Chat Model1 (OpenAI), tool: Message a model in Perplexity1 (perplexityTool)
- Copywriter <- lm: OpenAI Chat Model4 (OpenAI), parser: Structured Output Parser (outputParserStructured)
- Subchapter Researcher <- lm: OpenAI Chat Model2 (OpenAI), tool: Message a model in Perplexity2 (perplexityTool)
- Subchapter Copywriter <- lm: OpenAI Chat Model3 (OpenAI), parser: Structured Output Parser3 (outputParserStructured)
- Blog Planner <- lm: OpenAI Chat Model5 (OpenAI), parser: Structured Output Parser1 (outputParserStructured)
Topology Highlights:
- Branch Check Status And Confirmation (if): true->Airtable Select Con...
- Branch If Status And Confirmation (if): true->Airtable Select Cha...
- Branch Check Status & Confirmation (if): true->Confirm Topic
... [truncated]
```

- **concise_request:** Create an automation triggered by Airtable events to generate WordPress blog content using OpenAI and Perplexity AI models, with human review steps and image management.
- **detailed_request:** Set up an automation that triggers from Airtable events to manage WordPress blog content creation, using OpenAI and Perplexity AI models for research and copywriting. When a new topic is added to Airtable, the workflow should check its status and confirmation, then generate blog content, including chapters and subchapters, using specific AI models like OpenAI Chat Model5 for planning, OpenAI Chat Model2 for subchapter research, and OpenAI Chat Model4 for copywriting. The workflow should manage featured images via Google Drive and Airtable, include human review steps, and publish the final content on WordPress. The automation should handle branching based on status checks, use structured output parsers, and integrate with Perplexity AI tools for additional research. The workflow should also include loops for content planning and image selection, and ensure all steps are synchronized with Airtable records.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #134 — `wf-02605` (targeted / `large_40plus` | tier=`complex` | cluster=`c-02516` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 64 / 65
- **Active Triggers:** Telegram Trigger (telegramTrigger), Webhook (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 64 nodes | triggers: 2 event | branches: 5 | merges: 4 | ai-subnodes: 18
Triggers:
- [event] Telegram Trigger (telegramTrigger)
- [event] Webhook (webhook)
Services: dataTableTool x8; telegram x7; Google Gemini x5; googleGemini x4; telegramTrigger
Core Steps: agent x8; code x7; set x7; dataTable x6; memoryBufferWindow x5; switch x3; if; merge
AI Providers & Models:
- Google Gemini: Google Gemini Chat Model, Google Gemini Chat Model1, Google Gemini Chat Model2, Google Gemini Chat Model3, Google Gemini Chat Model4
AI Attachments:
- Register Agent <- lm: Google Gemini Chat Model1 (Google Gemini), memory: Simple Memory1 (memoryBufferWindow), tool: Register User (dataTableTool)
- Cal AI Router Agent <- lm: Google Gemini Chat Model2 (Google Gemini)
- Update Meal Agent (Step 2 - Ask f... <- lm: Google Gemini Chat Model (Google Gemini)
- Update Meal Agent (Step 3 - Final... <- lm: Google Gemini Chat Model (Google Gemini), memory: Simple Memory2 (memoryBufferWindow), tool: fetchmealdetails (dataTableToo...
- Profile Agent <- lm: Google Gemini Chat Model4 (Google Gemini), memory: Simple Memory4 (memoryBufferWindow), tool: Set Update Profile State (dat...
- Report Agent <- lm: Google Gemini Chat Model4 (Google Gemini), memory: Simple Memory3 (memoryBufferWindow), tool: getDailyMealReport (dataTable...
- (+2 more AI host nodes)
Topology Highlights:
- Branch If (if): true->Get Conversation State; false->get_message (register)
- Branch Conversation State Router (switch): 0->Update Meal Agent (...; 1->Update Meal Agent (...; 2->Profile Agent
- Branch Sequential Routing (switch): 0->Input Message Router; 1->Update Meal Agent (...; 2->Report Agent
- Branch Input Message Router (switch): 0->Analyze Text Message; 1->Download Voice Message; 2->Download IMAGE
... [truncated]
```

- **concise_request:** Create an automation that uses Telegram, Google Gemini AI models, and Data Tables to track calories, log meals, and manage user profiles through conversational interactions.
- **detailed_request:** Set up an automation that uses Telegram to receive user messages, processes them with Google Gemini AI models, and manages structured data with Data Tables to track calories, log meals, and manage user profiles. The workflow should handle text, voice, and image inputs, route messages based on type, and use memory buffers to maintain conversation state. It should include agents like Register Agent, Cal AI Router Agent, Update Meal Agent, Profile Agent, and Report Agent, each using specific Google Gemini models and Data Table tools. The workflow should branch based on message content and conversation state, with specific agents handling registration, meal updates, profile management, and daily meal reports. Ensure the automation uses the specified AI models and Data Table tools as described.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #135 — `wf-08783` (targeted / `large_40plus` | tier=`complex` | cluster=`c-08185` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 23 / 61
- **Active Triggers:** On form submission1 (formTrigger), Todoist Webhook Setup Helper1 (formTrigger), OAuth redirect1 (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 23 nodes | triggers: 1 event, 2 interactive | branches: 2 | merges: 1
Nodes:
- On form submission1 (formTrigger)
- Todoist Webhook Setup Helper1 (formTrigger)
- OAuth redirect1 (webhook, responseNode)
- Get variables1 (code)
- Generate security token1 (crypto)
- Store variables1 (code)
- Redirect to Auth Page1 (form [completion])
- Verify security token1 (if, $('OAuth redirect1')....=="state")
- Exchange Tokens1 (httpRequest [POST], todoist.com)
- Get Notion Databases1 (notion [database:getAll])
- Prep Dropdown2 (code)
- Choose Notion Database1 (form)
- Get Notion Database ID1 (code)
- Get projects1 (httpRequest [GET], api.todoist.com)
- Prep Dropdown3 (code)
- Choose Todoist Project1 (form)
- Get Todoist Project ID1 (code)
- Get sections1 (httpRequest [GET], api.todoist.com)
- Choose Timezone1 (form)
- Generate config1 (code)
- Form1 (form [completion])
- Respond with error1 (respondToWebhook, text)
- Respond with success1 (respondToWebhook, text)
Flow (interactive, event trigger):
- On form submission1 -> Get Notion Databases1 -> Prep Dropdown2 -> Choose Notion Database1 -> Get Notion Database ID1 -> Get projects1 -> Prep Dropdown3 -> Choose Todoist Project1 -> Get Todoist Project ID1 -> Get sections1 -> Choose Timezone1 -> Generate config1 -> Form1
- Todoist Webhook Setup Helper1 -> Generate security token1 -> Store variables1 -> Redirect to Auth Page1
- OAuth redirect1 -> Get variables1 -> Verify security token1
- Verify security token1: [true] -> Exchange Tokens1 | [false] -> Respond with error1
- Exchange Tokens1 [out0] -> Respond with success1
- Exchange Tokens1 [out1] -> Respond with error1
- Respond with error1 (merge <- Verify security token1, Exchange Tokens1)
```

- **concise_request:** When a form is submitted, sync tasks between Notion and Todoist using Redis, with OAuth setup and timezone selection.
- **detailed_request:** When a webhook arrives from a form submission, generate a JSON config for syncing tasks between Notion and Todoist using Redis. First, retrieve all Notion databases and display them in a dropdown for selection. Then, fetch Todoist projects and display them in another dropdown. Select a timezone and generate a configuration file. Additionally, set up Todoist OAuth by generating a security token, redirecting to an authentication page, and exchanging tokens upon returning from the OAuth redirect. If the security token verification fails, respond with an error. If successful, respond with a success message. This automation ensures bidirectional task synchronization between Notion and Todoist with proper authentication and configuration.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #136 — `wf-03915` (targeted / `large_40plus` | tier=`complex` | cluster=`c-03716` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 40 / 42
- **Active Triggers:** Daily Unconfirmed Dispatch Sweep (scheduleTrigger), Poll Weather Every 3 Hours (scheduleTrigger), Crew Marks Site Done (webhook), Run Dispatch Follow Up Now (webhook), Run Weather Check Now (webhook)
- **Raw Schedule(s):** Daily Unconfirmed Dispatch Sweep: cron '0 7 * * *'; Poll Weather Every 3 Hours: cron '0 */3 * * *'
- **Timezone:** `Asia/Jakarta`
- **Triage Risk Flags:** `incomplete_schedule(cron '0 7 * * *')`, `incomplete_schedule(cron '0 */3 * * *')`

**Filtered Graph Digest:**
```text
Summary: 40 nodes | triggers: 5 event | timezone: Asia/Jakarta | branches: 8 | merges: 2 | ai-subnodes: 1
Triggers:
- [event] Daily Unconfirmed Dispatch Sweep (scheduleTrigger, cron '0 7 * * *')
- [event] Poll Weather Every 3 Hours (scheduleTrigger, cron '0 */3 * * *')
- [event] Crew Marks Site Done (webhook [POST])
- [event] Run Dispatch Follow Up Now (webhook [POST])
- [event] Run Weather Check Now (webhook [POST])
Services: googleSheets [append/update] x7; gmail [send] x6; telegram x5; OpenAI [gpt-4o-mini]
Core Steps: code x7; if x4; set x3; agent; httpRequest [GET; api.open-meteo.com]
AI Providers & Models:
- OpenAI: gpt-4o-mini
AI Attachments:
- Write Dispatch Briefs <- lm: Dispatch Brief Model (OpenAI, gpt-4o-mini)
Topology Highlights:
- Branch Site Row Valid? (if, valid true): true->Fetch Site Forecast; false->Build Invalid Site...
- Branch Dispatch Needed? (if, needs_dispatch true): true->Combine Dispatch Sites
- Branch Unconfirmed Dispatches? (if, open_count >= 1): true->Email Unconfirmed D...
- Branch Confirmation Ready? (if, ready true): true->Update Dispatch Log; false->Build Confirmation...
- Merges (2): Read Dispatch Log For S..., Read Site Registry
- Parallel fanout (6): Evaluate Dispatch Rules->2 parallel; Split Dispatch Briefs->4 parallel; Unconfirmed Dispatches?->2 parallel (+3)
Terminal Outputs:
- Append Check Log (googleSheets [append])
- Email Crew Dispatch Brief (gmail [send])
- Email Property Contact Notice (gmail [send])
- Log Dispatch (googleSheets [append])
- Email Unconfirmed Dispatch Report (gmail [send])
- Email Site Admin About Invalid Row (gmail [send])
- (+9 more terminal outputs)
```

- **concise_request:** I need an automation that triggers daily and every 3 hours using Open-Meteo, evaluates snow/ice forecasts with GPT-4o-mini, sends Gmail dispatch briefs and notices, and handles crew confirmations and invalid rows.
- **detailed_request:** I need an automation that triggers daily at 7 AM and every 3 hours using Asia/Jakarta timezone, pulls weather data from Open-Meteo, evaluates snow and ice conditions against property thresholds using GPT-4o-mini, sends Gmail dispatch briefs and notices to crews and property contacts, handles crew confirmation callbacks, and manages invalid rows from Google Sheets. The workflow should check for valid site rows, fetch hourly forecasts, determine if dispatch is needed, generate AI-powered dispatch briefs, and send follow-up emails for unconfirmed dispatches. It should also log dispatch actions and invalid rows in Google Sheets, and use Telegram for notifications. The automation should handle parallel evaluations and merges of site data, and send emails for invalid rows, unconfirmed dispatches, and confirmation readiness.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #137 — `wf-06184` (targeted / `large_40plus` | tier=`complex` | cluster=`c-05751` | cov=`0.75` | retries=`1`)

- **Nodes (filtered / raw):** 96 / 100
- **Active Triggers:** Check every minute - Photo (cron), Check every minute - Tasks (cron), Telegram Webhook - Receiving messages (telegramTrigger)
- **Raw Schedule(s):** Check every minute - Photo: every minute; Check every minute - Tasks: every minute
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 96 nodes | triggers: 3 event | branches: 36 | merges: 9
Triggers:
- [event] Check every minute - Photo (cron, every minute)
- [event] Check every minute - Tasks (cron, every minute)
- [event] Telegram Webhook - Receiving messages (telegramTrigger)
Services: googleSheets [update/append] x18; telegram [file] x16; googleDrive; telegramTrigger
Core Steps: if x29; code x26; merge x3
Topology Highlights:
- Branch Are there messages to send? (if, $items().length >): true->Send to Telegram -...
- Branch Are there messages to send? - Tasks (if, $items().length >): true->Send to Telegram -...
- Branch Are there updates? (if, $items().length >): true->Update status in ta...
- Branch Are there updates? - Tasks (if, $items().length >): true->Update status in ta...
- (+25 more If/Switch branches)
- Merges (9): Check Command1, Check Process Report1, Check new user1, Merge file streams2 (+5)
- Parallel fanout (11): Process incoming mess...->15 parallel; Are there messages to...->2 parallel; Are there messages to...->2 parallel (+8)
Terminal Outputs:
- Update status in table - Photo (googleSheets [update])
- Update status in table - Tasks (googleSheets [update])
- Confirm GPS Receipt (telegram)
- Confirm Report Save1 (telegram)
- Error - Task Not Found (telegram)
- Error message (telegram)
- (+11 more terminal outputs)
```

- **concise_request:** Build an automation that triggers every minute to check tasks and photo reports, sends reminders via Telegram, updates Google Sheets, and handles incoming messages with conditional branches and merges.
- **detailed_request:** Build a flow that triggers every minute to check for pending tasks and photo reports, sends reminders via Telegram, updates Google Sheets with statuses, and processes incoming Telegram messages. The workflow should handle multiple conditional branches to determine if there are messages or updates to send, merge parallel streams, and manage errors by sending appropriate Telegram messages. It should use Google Sheets for updating task and photo report statuses, interact with Telegram for sending and receiving messages, and include logic for confirming GPS receipt and report saves. The automation should run continuously, checking every minute and handling all incoming messages through a Telegram webhook.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #138 — `wf-04165` (targeted / `large_40plus` | tier=`complex` | cluster=`c-03948` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 66 / 70
- **Active Triggers:** Telegram Trigger1 (telegramTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 66 nodes | triggers: 1 event | branches: 4 | merges: 1 | loops: 1 | ai-subnodes: 2
Triggers:
- [event] Telegram Trigger1 (telegramTrigger)
Services: telegram [sendDocument] x3; OpenAI [chatgpt-4o-latest,gpt-4o-mini] x2; telegramTrigger
Core Steps: code x29; httpRequest [POST; api.telegram.org,api.openai.com] x20; set x5; chainLlm x3; if; splitInBatches; switch
AI Providers & Models:
- OpenAI: chatgpt-4o-latest, gpt-4o-mini
AI Attachments:
- 🤖 AI Parse Text <- lm: OpenAI Model 1 (OpenAI, chatgpt-4o-latest)
- 🤖 AI Rerank <- lm: OpenAI Model 2 (OpenAI, gpt-4o-mini)
- 🤖 AI Transform <- lm: OpenAI Model 2 (OpenAI, gpt-4o-mini)
Topology Highlights:
- Branch Route (switch): 0: LANG->📤 Lang Menu; 1: LANG_OK->Answer Lang CB; 2: WORKS_UPD->Works Updated
- Branch IF PDF (if, skip!="true"): true->📤 Send PDF
- Batch loops (1): Loop
- Merges (1): Loop
- Parallel fanout (1): Final->2 parallel
Terminal Outputs:
- 📤 Ask New Work (httpRequest [POST], api.telegram.org)
- 📤 Details (httpRequest [POST], api.telegram.org)
- 📤 Edit Menu (httpRequest [POST], api.telegram.org)
- 📤 Fallback (httpRequest [POST], api.telegram.org)
- 📤 Help (httpRequest [POST], api.telegram.org)
- 📤 Lang Menu (httpRequest [POST], api.telegram.org)
- (+7 more terminal outputs)
```

- **concise_request:** Create a Telegram bot that uses OpenAI models to parse and estimate construction costs from user text, with branching logic and loops for handling multiple requests.
- **detailed_request:** Set up an automation that uses a Telegram bot to accept free-form construction descriptions from users, then uses OpenAI's chatgpt-4o-latest and gpt-4o-mini models to parse the text, transform the query, and rerank results. The workflow should include branching logic for handling different user inputs, such as language selection and updates to works, and should use loops to process multiple requests. It should send messages, documents, and menus via the Telegram Bot API based on user interactions and AI processing outcomes, with specific outputs like 'Ask New Work,' 'Details,' and 'Edit Menu.' The automation should handle conditions like skipping PDFs and include parallel processing for final outputs.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #139 — `wf-09865` (targeted / `mcp_trigger` | tier=`intermediate` | cluster=`c-09134` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 19 / 19
- **Active Triggers:** GitLab Tool MCP Server (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `America/New_York`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 19 nodes | triggers: 1 [mcp-server] | timezone: America/New_York | ai-subnodes: 18
Nodes:
- GitLab Tool MCP Server (mcpTrigger)
Flow ([mcp-server] trigger):
- GitLab Tool MCP Server
AI Attachments:
- GitLab Tool MCP Server <- tool: Create a comment on an issue (gitlabTool), tool: Create a file (gitlabTool), tool: Create a release (gitlabTool), tool: Create an issue (gitlabTool), tool: Delete a file (gitlabTool), tool: Delete a release (gitlabTool), tool: Edit a file (gitlabTool), tool: Edit an issue (gitlabTool), tool: Get a file (gitlabTool), tool: Get a release (gitlabTool), tool: Get a repository (gitlabTool), tool: Get a user's repositories (gitlabTool), tool: Get an issue (gitlabTool), tool: Get issues of a repository (gitlabTool), tool: Get many releases (gitlabTool), tool: List files (gitlabTool), tool: Lock an issue (gitlabTool), tool: Update a release (gitlabTool)
```

- **concise_request:** Expose an MCP server that triggers GitLab operations like creating, editing, and retrieving issues, files, and releases using the GitLab Tool.
- **detailed_request:** Expose an MCP server that listens for incoming requests and triggers GitLab operations such as creating a comment on an issue, creating a file, creating a release, creating an issue, deleting a file, deleting a release, editing a file, editing an issue, getting a file, getting a release, getting a repository, getting a user's repositories, getting an issue, getting issues of a repository, getting many releases, listing files, locking an issue, and updating a release. The server should be configured to handle these operations using the GitLab Tool, and it should be set up to run in the America/New_York timezone. The workflow should be designed to expose all 18 primary GitLab operations in a centralized and standardized manner for clients or automated systems to interact with GitLab repositories, issues, files, and releases programmatically.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #140 — `wf-06004` (targeted / `mcp_trigger` | tier=`intermediate` | cluster=`c-05579` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 19 / 19
- **Active Triggers:** When chat message received (chatTrigger), MCP Server Trigger (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 19 nodes | triggers: 1 [mcp-server], 1 interactive | ai-subnodes: 16
Nodes:
- When chat message received (chatTrigger)
- AI Agent (agent)
- MCP Server Trigger (mcpTrigger)
Flow (interactive, [mcp-server] trigger):
- When chat message received -> AI Agent
- MCP Server Trigger
AI Attachments:
- AI Agent <- lm: Google Gemini Chat Model (Google Gemini), tool: MCP Client (mcpClientTool), memory: Simple Memory (memoryBufferWindow)
- MCP Server Trigger <- tool: Add a comment in Jira Software (jiraTool), tool: Create an email notification for an issue in Jira Sof... (jiraTool), tool: Create an issue in Jira Software (jiraTool), tool: Delete an issue in Jira Software (jiraTool), tool: Get a comment in Jira Software (jiraTool), tool: Get an issue changelog in Jira Software (jiraTool), tool: Get an issue in Jira Software (jiraTool), tool: Get many comments in Jira Software (jiraTool), tool: Get many issues in Jira Software (jiraTool), tool: Get the status of an issue in Jira Software (jiraTool), tool: Remove a comment in Jira Software (jiraTool), tool: Update a comment in Jira Software (jiraTool), tool: Update an issue in Jira Software (jiraTool)
```

- **concise_request:** Create an automation that triggers on chat messages and MCP Server events, using Google Gemini AI and Jira tools to manage issues, comments, and notifications.
- **detailed_request:** Create an automation that triggers when a chat message is received and when an MCP Server event occurs. Use the Google Gemini Chat Model to process the chat messages, and connect it to an AI Agent that utilizes memory and interacts with the MCP Client. The MCP Server Trigger should execute Jira operations such as adding comments, creating issues, creating email notifications, deleting issues, getting comments, getting issue changelogs, getting issues, getting many comments, getting many issues, getting issue statuses, removing comments, updating comments, updating issues, and more. Ensure the workflow handles these actions based on the chat messages and MCP Server events without additional steps or modifications.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #141 — `wf-09909` (targeted / `mcp_trigger` | tier=`complex` | cluster=`c-09176` | cov=`1.0` | retries=`1`)

- **Nodes (filtered / raw):** 46 / 46
- **Active Triggers:** Pipedrive Tool MCP Server (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `America/New_York`
- **Triage Risk Flags:** `mcp_called_webhook`

**Filtered Graph Digest:**
```text
Summary: 46 nodes | triggers: 1 [mcp-server] | timezone: America/New_York | ai-subnodes: 45
Triggers:
- [mcp-server] Pipedrive Tool MCP Server (mcpTrigger)
Services: pipedriveTool [dealProduct/file/lead] x45
AI Attachments:
- Pipedrive Tool MCP Server <- tool: Add a deal product (pipedriveTool [dealProduct]), tool: Create a deal (pipedriveTool), tool: Create a file (pipedriveTool...
Terminal Outputs:
- Pipedrive Tool MCP Server (mcpTrigger)
```

- **concise_request:** I need an automation that triggers via an MCP server to handle 45 Pipedrive operations, allowing AI agents to invoke CRM actions like creating, updating, or deleting deals, leads, and files.
- **detailed_request:** I need an automation that triggers via an MCP server exposing 45 Pipedrive CRM operations, enabling AI agents or external systems to invoke actions like creating, updating, or deleting deals, leads, files, and other CRM entities through a single webhook endpoint. The automation should be set to run in the America/New_York timezone and use the Pipedrive tool to perform specific actions such as adding a deal product, creating a file, or managing notes. Each operation should be clearly mapped to its corresponding Pipedrive resource, and the workflow should handle the execution of these operations based on the input received via the MCP server trigger. The automation should not include any additional error handling, logging, or notifications beyond what is explicitly described.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #142 — `wf-09862` (targeted / `mcp_trigger` | tier=`intermediate` | cluster=`c-09131` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 10 / 10
- **Active Triggers:** Emelia Tool MCP Server (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `America/New_York`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 10 nodes | triggers: 1 [mcp-server] | timezone: America/New_York | ai-subnodes: 9
Nodes:
- Emelia Tool MCP Server (mcpTrigger)
Flow ([mcp-server] trigger):
- Emelia Tool MCP Server
AI Attachments:
- Emelia Tool MCP Server <- tool: Add a contact list (emeliaTool), tool: Add a contact to a campaign (emeliaTool), tool: Create a campaign (emeliaTool), tool: Duplicate a campaign (emeliaTool), tool: Get a campaign (emeliaTool), tool: Get many campaigns (emeliaTool), tool: Get many contact lists (emeliaTool), tool: Pause a campaign (emeliaTool), tool: Start a campaign (emeliaTool)
```

- **concise_request:** Create an MCP server workflow that triggers nine Emelia Tool operations for managing campaigns and contact lists based on incoming requests.
- **detailed_request:** Build a flow that listens for incoming requests via an MCP server trigger and routes them to one of nine Emelia Tool operations, including adding a contact list, adding a contact to a campaign, creating a campaign, duplicating a campaign, retrieving a campaign, retrieving many campaigns, retrieving many contact lists, pausing a campaign, and starting a campaign. The workflow should be set to run in the America/New_York timezone and should handle each request by invoking the appropriate Emelia Tool function based on the input received.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #143 — `wf-08663` (targeted / `mcp_trigger` | tier=`intermediate` | cluster=`c-00036` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 7 / 7
- **Active Triggers:** Swagger2OpenAPI Converter MCP Server (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `America/New_York`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 7 nodes | triggers: 1 [mcp-server] | timezone: America/New_York | ai-subnodes: 6
Nodes:
- Swagger2OpenAPI Converter MCP Server (mcpTrigger)
Flow ([mcp-server] trigger):
- Swagger2OpenAPI Converter MCP Server
AI Attachments:
- Swagger2OpenAPI Converter MCP Server <- tool: Check API Status (httpRequestTool), tool: Convert Swagger in Body (httpRequestTool), tool: Convert Swagger to OpenAPI (httpRequestTool), tool: Redirect to Badge SVG (httpRequestTool), tool: Validate OpenAPI Definition (httpRequestTool), tool: Validate OpenAPI in Body (httpRequestTool)
```

- **concise_request:** Create an automation that triggers via an MCP server, converts incoming Swagger API definitions to OpenAPI format, validates them, and provides status and badge outputs.
- **detailed_request:** Create an automation that triggers via an MCP server exposing tools for AI agents, converts incoming Swagger API definitions to OpenAPI format using HTTP request tools, validates the converted definitions, and provides status and badge outputs. The workflow should handle incoming requests via the MCP server trigger, use HTTP request tools to check API status, convert Swagger in the body, convert Swagger to OpenAPI, validate the OpenAPI definition, validate OpenAPI in the body, and redirect to a badge SVG. The automation should operate in the America/New_York timezone and ensure all transformations and validations are performed as specified.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #144 — `wf-04247` (targeted / `mcp_trigger` | tier=`complex` | cluster=`c-04019` | cov=`1.0` | retries=`0`)

- **Nodes (filtered / raw):** 17 / 20
- **Active Triggers:** Webhook (webhook), MCP Server Trigger (mcpTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 17 nodes | triggers: 1 event, 1 [mcp-server] | branches: 4 | merges: 2 | ai-subnodes: 1
Triggers:
- [event] Webhook (webhook)
- [mcp-server] MCP Server Trigger (mcpTrigger)
Services: slack [post]
Core Steps: code x4; httpRequest [POST; api.deploy-platform.example.com,api.payments.example.com,api.internal-data.example.com] x4; if x2; switch x2; toolCode; wait
AI Attachments:
- MCP Server Trigger <- tool: Code Tool (toolCode)
Topology Highlights:
- Branch IF - Tool Call Valid? (if, isValid true): true->JS - Log Call (Pre-...
- Branch Switch - Route By Tool Category (switch): 0: isDestructive false->Switch - Route To E...; 1: isDestructive true->Slack - Request App...
- Branch IF - Approved? (if, approved true): true->Switch - Route To E...
- Branch Switch - Route To Execution Tool (switch): 0: toolName=="deploy_service"->HTTP - Execute: Dep...; 1: toolName ==->HTTP - Execute: Que...; 2: toolName ==->HTTP - Execute: Sea...
- Merges (2): Switch - Route To Execu..., JS - Merge Execution Re...
Terminal Outputs:
- MCP Server Trigger (mcpTrigger)
- JS - Log Call (Post-Execution) (code)
```

- **concise_request:** Expose an MCP server that accepts tool calls from clients, validates them, routes destructive actions through Slack approval, and executes production tools with audit logging.
- **detailed_request:** Expose an MCP server that accepts tool calls from clients, validates them, routes destructive actions through Slack approval, and executes production tools with audit logging. When an MCP client calls the server, the workflow first validates the tool call using a Code Tool. If valid, it logs the call and routes it based on the tool category. For destructive actions, it sends a Slack message requesting approval. If approved, it executes the tool via HTTP requests to specific endpoints like api.deploy-platform.example.com, api.payments.example.com, or api.internal-data.example.com. Non-destructive actions proceed directly to execution. The workflow merges results and logs post-execution details.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #145 — `wf-07655` (targeted / `low_coverage` | tier=`simple` | cluster=`c-07139` | cov=`0.6667` | retries=`0`)

- **Nodes (filtered / raw):** 5 / 5
- **Active Triggers:** Webhook (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 5 nodes | triggers: 1 event
Nodes:
- Webhook (webhook [POST])
- Perform a scan (urlScanIo)
- Wait (wait)
- Message a model (openAi, gpt-4.1-nano)
- Send a message (gmail [send])
Flow (event trigger):
- Webhook -> Perform a scan -> Wait -> Message a model -> Send a message
```

- **concise_request:** When a webhook arrives with a URL, scan it using urlscan.io, wait for results, analyze with GPT-4o mini, then send an email with the findings.
- **detailed_request:** When a webhook arrives with a URL, scan it using urlscan.io, wait for the scan to complete, then send the scan results to GPT-4o mini for security classification and summarization. After the AI analysis is complete, send an email via Gmail with the scan details, AI analysis, and links to scan artifacts. The workflow should process each incoming URL submission automatically without manual intervention, ensuring that all scan results are analyzed and reported promptly.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #146 — `wf-02293` (targeted / `low_coverage` | tier=`complex` | cluster=`c-02224` | cov=`0.6667` | retries=`0`)

- **Nodes (filtered / raw):** 14 / 14
- **Active Triggers:** Every Day at 7am (scheduleTrigger)
- **Raw Schedule(s):** Every Day at 7am: daily at 07:00
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 14 nodes | triggers: 1 event | branches: 3 | merges: 1 | loops: 1
Nodes:
- Every Day at 7am (scheduleTrigger, daily at 07:00)
- Set Sheet Config (set)
- Initialize Page Number (set)
- Fetch Segments (hostingerApi [reach:listSegments])
- Split Segment Records (splitOut)
- Add Sync Timestamp (set)
- Upsert Segments in Sheets (googleSheets [appendOrUpdate])
- Fetch Contacts Page (hostingerApi [reach])
- Set Pagination State (set)
- If More Pages Exist (if, hasMore true)
- Advance to Next Page (set)
- Split Contact Records (splitOut)
- Map Contact Fields (set)
- Upsert Contacts in Sheets (googleSheets [appendOrUpdate])
Flow (event trigger):
- Every Day at 7am -> Set Sheet Config
- Set Sheet Config -> [Initialize Page Number, Fetch Segments]
- Initialize Page Number -> Fetch Contacts Page
- Fetch Segments -> Split Segment Records -> Add Sync Timestamp -> Upsert Segments in Sheets
- Fetch Contacts Page (merge <- Initialize Page Number, Advance to Next Page) -> [Split Contact Records, Set Pagination State]
- Split Contact Records -> Map Contact Fields -> Upsert Contacts in Sheets
- Set Pagination State -> If More Pages Exist
- If More Pages Exist: [true] -> Advance to Next Page -> Fetch Contacts Page (loop back) | [false]: (none)
```

- **concise_request:** Every day at 7am, fetch Hostinger Reach contacts and segments, map contact fields, add sync timestamps, and upsert them into separate Google Sheets tabs.
- **detailed_request:** Build a flow that triggers every day at 7am, initializes Google Sheets configuration, fetches Hostinger Reach contacts in paginated batches, maps each contact to standard fields, and upserts them into a Google Sheet. In parallel, fetch Hostinger Reach segments, add a sync timestamp to each segment, and upsert them into a separate Google Sheet tab. The contacts are retrieved page by page, looping until all contacts are fetched, and the pagination state is updated after each page. The workflow uses the Hostinger API to fetch contacts and segments and the Google Sheets integration to upsert records.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #147 — `wf-03393` (targeted / `low_coverage` | tier=`complex` | cluster=`c-03229` | cov=`0.6667` | retries=`0`)

- **Nodes (filtered / raw):** 10 / 10
- **Active Triggers:** Telegram_Trigger (telegramTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 10 nodes | triggers: 1 event | branches: 1 | merges: 1 | loops: 1 | ai-subnodes: 3
Nodes:
- Telegram_Trigger (telegramTrigger)
- X Post Agent (agent)
- Revision Agent (agent)
- Set Post (set)
- Request Feedback (telegram)
- Text Classifier (textClassifier)
- X Post (twitter)
Flow (event trigger):
- Telegram_Trigger -> X Post Agent -> Set Post
- Set Post (merge <- X Post Agent, Revision Agent) -> Request Feedback -> Text Classifier
- Text Classifier [out0] -> X Post
- Text Classifier [out1] -> Revision Agent -> Set Post (loop back)
AI Attachments:
- X Post Agent <- lm: GPT 4.1 (OpenRouter), tool: Tavily Search (toolHttpRequest)
- Revision Agent <- lm: GPT 4.1 (OpenRouter)
- Text Classifier <- lm: 2.0 Flash (OpenRouter)
```

- **concise_request:** Automatically create and post X posts using Gemini and GPT-4.1 AI, with Telegram approval, classifying content for revision or publishing.
- **detailed_request:** Automatically fetch post creation requests from Telegram, generate content using GPT-4.1 via OpenRouter and Tavily Search, classify the content with 2.0 Flash on OpenRouter, and send for human approval. If approved, post to X; if not, revise with GPT-4.1 and loop back for re-classification. Ensure the workflow includes a feedback loop through Telegram and uses AI models as specified.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #148 — `wf-05536` (targeted / `low_coverage` | tier=`intermediate` | cluster=`c-05154` | cov=`0.6667` | retries=`0`)

- **Nodes (filtered / raw):** 7 / 7
- **Active Triggers:** Get-Details (formTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 7 nodes | triggers: 1 interactive | ai-subnodes: 1
Nodes:
- Get-Details (formTrigger)
- Extract from File (extractFromFile [pdf])
- Generate-MCQ (chainLlm)
- Template (code)
- Upload a File (uploadToUrl)
- Send a message (gmail [send])
Flow (interactive trigger):
- Get-Details -> Extract from File -> Generate-MCQ -> Template -> Upload a File -> Send a message
AI Attachments:
- Generate-MCQ <- lm: Google Gemini Chat Model1 (Google Gemini)
```

- **concise_request:** Create an automation that uses a form trigger to generate interactive MCQ quizzes from PDF textbooks with Google Gemini, then uploads the quiz and sends it via Gmail.
- **detailed_request:** Create an automation that starts with a form trigger to collect user inputs, extracts text from a PDF file, uses Google Gemini to generate multiple-choice questions, formats the quiz with a code template, uploads the quiz to a URL, and sends the result via Gmail. The workflow should process the PDF file, generate the quiz using the Google Gemini Chat Model1, format the output, upload the quiz to a specified URL, and send the quiz as an email message through Gmail. The automation should follow this exact sequence: form trigger, extract text from PDF, generate MCQs with Gemini, format the quiz, upload the quiz, and send it via Gmail.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #149 — `wf-09770` (targeted / `low_coverage` | tier=`intermediate` | cluster=`c-09048` | cov=`0.6667` | retries=`0`)

- **Nodes (filtered / raw):** 12 / 12
- **Active Triggers:** When chat message received (manualChatTrigger)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 12 nodes | triggers: 1 event | branches: 1 | ai-subnodes: 2
Nodes:
- When chat message received (manualChatTrigger)
- Globals (set)
- Search By ID (httpRequest [GET], example.atlassian.net)
- Split Out (splitOut)
- Page Schema (set)
- Confluence Page Storage View (httpRequest [GET], example.atlassian.net)
- HTML to Markdown (markdown)
- AI Agent (agent)
- Chat Response (set)
- Send Telegram Message (telegram)
Flow (event trigger):
- When chat message received -> Globals -> Search By ID -> Split Out -> Page Schema -> Confluence Page Storage View -> HTML to Markdown -> AI Agent
- AI Agent -> [Chat Response, Send Telegram Message]
AI Attachments:
- AI Agent <- lm: gpt-4o-mini (OpenAI), memory: Window Buffer Memory (memoryBufferWindow)
```

- **concise_request:** When a chat message is received, fetch Confluence page content by ID, convert it to Markdown, use the gpt-4o-mini model to process it, and send the response via Telegram.
- **detailed_request:** I need an automation that triggers when a chat message is received, sets global variables, searches for a Confluence page by ID using an HTTP request, splits the output, retrieves the page's storage view content, converts the HTML to Markdown, processes the content with the gpt-4o-mini model from OpenAI using a window buffer memory, and then sends the resulting chat response via Telegram. The workflow should follow the exact sequence of steps outlined, using the specified tools and models without any additional error handling or notifications.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 

### #150 — `wf-09241` (targeted / `low_coverage` | tier=`intermediate` | cluster=`c-08585` | cov=`0.5` | retries=`0`)

- **Nodes (filtered / raw):** 11 / 11
- **Active Triggers:** When chat message received (chatTrigger), Webhook (webhook)
- **Raw Schedule(s):** none
- **Timezone:** `none`
- **Triage Risk Flags:** None

**Filtered Graph Digest:**
```text
Summary: 11 nodes | triggers: 1 event, 1 interactive | ai-subnodes: 7
Nodes:
- When chat message received (chatTrigger)
- Webhook (webhook [POST])
- AI Traveling Planner Agent (agent)
- MongoDB Atlas Vector Store1 (vectorStoreMongoDBAtlas [insert])
Flow (interactive, event trigger):
- When chat message received -> AI Traveling Planner Agent
- Webhook -> MongoDB Atlas Vector Store1
AI Attachments:
- AI Traveling Planner Agent <- lm: Google Gemini Chat Model (Google Gemini, gemini-2.0-flash), memory: MongoDB Chat Memory (memoryMongoDbChat), tool: MongoDB Atlas Vector Store (vectorStoreMongoDBAtlas [retrieve-as-tool]) <- [embed: Embeddings OpenAI (OpenAI Embeddings)]
- MongoDB Atlas Vector Store1 <- embed: Embeddings OpenAI1 (OpenAI Embeddings), docLoader: Default Data Loader (documentDefaultDataLoader) <- [splitter: Recursive Character Text Splitter (textSplitterRecursiveCharacterTextSplitter)]
```

- **concise_request:** Create an automation that uses a webhook to receive travel POIs, inserts them into MongoDB Atlas with vector embeddings from OpenAI, and uses Google Gemini to power a chat agent for travel planning.
- **detailed_request:** Set up an automation that receives travel-related points of interest via a webhook, processes and splits the text, generates vector embeddings using OpenAI, and stores them in MongoDB Atlas’s vector store collection. Also, set up a chat agent that uses Google Gemini LLM to interact with users, leveraging MongoDB Atlas for memory and vector search to provide personalized travel recommendations based on the stored data.

- **Grade:** `[ ] Pass | [ ] Minor Issue | [ ] Fail` — **Notes:** 
