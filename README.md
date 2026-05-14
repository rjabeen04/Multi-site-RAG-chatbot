# Multi-Site RAG Chatbot Pipeline
### Wix → API Gateway → Lambda → S3 Knowledge Base → Amazon Bedrock

A production-ready, fully serverless **Retrieval-Augmented Generation (RAG) chatbot** deployed across multiple client websites. Each site has its own scraped knowledge base, branding, and frontend embed — all powered by a single shared AWS backend.

---

## 🏗️ Architecture Overview

```
User types a question on a Wix website
        ↓
Wix HTML/JS embed (wix_embed.html)
        ↓
AWS API Gateway (POST /chat)
        ↓
Shared Lambda Router
  ├── Reads "source" from request body
  ├── Routes to correct S3 Knowledge Base
  │     ├── nextgencode-chatbot-kb-prod
  │     ├── infotekguide-chatbot-kb-prod
  │     └── schaumburgmarketplace-chatbot-kb-prod
  ├── Keyword + tag-based search across JSON KB entries
  └── Sends matched context to Amazon Bedrock
        ↓
Amazon Bedrock (Nova Micro) generates a grounded response
        ↓
JSON response returned to the Wix frontend
        ↓
Answer displayed in the chat widget
```

---

## 🌐 Sites Supported

| Site | Brand Name | Knowledge Base |
|------|-----------|----------------|
| nextgencode-chatbot | NextGen Code Expert | `nextgencode-chatbot-kb-prod` |
| infotekguide-chatbot | InfotekGuide | `infotekguide-chatbot-kb-prod` |
| schaumburgmarketplace-chatbot | Schaumburg Marketplace | `schaumburgmarketplace-chatbot-kb-prod` |

Each site has its own folder with scraped data, a frontend embed, and brand-specific fallback messaging.

---

## 📁 Project Structure

```
Multi-site-RAG-chatbot/
│
├── infotekguide-chatbot/
│   ├── data/
│   │   └── consolidated/          # Scraped & chunked JSON KB files
│   │       ├── business-qa.json
│   │       ├── career-support.json
│   │       ├── cloud-ops.json
│   │       ├── data-ai.json
│   │       ├── development.json
│   │       ├── enrollment.json
│   │       └── general-info.json
│   ├── data_ingestion/
│   │   └── scrape.py              # Playwright + BS4 scraper for this site
│   └── frontend/
│       └── wix_embed.html         # Wix chat widget embed code
│
├── nextgencode-chatbot/
│   ├── data/                      # Page-level JSON files (one per scraped page)
│   ├── data_ingestion/
│   │   └── scrape.py
│   └── frontend/
│       ├── wix_embed.html
│       ├── app.js
│       ├── chat_widget.html
│       └── style.css
│
├── schaumburgmarketplace-chatbot/
│   ├── data/
│   │   ├── consolidated/          # Consolidated topic bundles
│   │   └── consolidate_data.py    # Script to merge raw pages into topic bundles
│   ├── data_ingestion/
│   │   └── scrape.py
│   └── frontend/
│       └── wix_embed.html
│
└── shared-lambda/
    ├── handler.py                 # Single Lambda serving all 3 sites
    ├── requirements.txt
    └── README.md
```

---

## 🔧 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Wix (HTML embed + vanilla JS) |
| API | AWS API Gateway (HTTP API) |
| Backend | AWS Lambda (Python 3.12) |
| AI Model | Amazon Bedrock — Nova Micro (`us.amazon.nova-micro-v1:0`) |
| Knowledge Base | Amazon S3 (JSON files, one bucket per site) |
| Web Scraping | Playwright + BeautifulSoup4 |
| Auth / Security | IAM roles, Lambda environment variables |
| Runtime Config | Lambda environment variables (no secrets in code) |

---

## 🕷️ Scraping Pipeline

Each site's knowledge base is built using an automated scraping pipeline:

1. **Playwright** renders JavaScript-heavy pages in a headless browser
2. **BeautifulSoup4** parses the HTML and extracts meaningful content (headings, paragraphs, lists, FAQs)
3. Content is cleaned, structured, and saved as tagged JSON entries
4. JSON files are uploaded to site-specific S3 buckets
5. The Lambda loads and caches these files on warm start

**Example JSON entry format:**
```json
{
  "title": "Cloud Computing Bootcamp",
  "content": "A 12-week hands-on program covering AWS, Azure, and GCP...",
  "url": "https://www.infotekguide.net/cloud-bootcamp",
  "tags": ["cloud", "aws", "bootcamp", "training"]
}
```

---

## 🧠 How the RAG Pipeline Works

1. **User sends a question** from the Wix embed with a `source` field (e.g., `"infotekguide"`)
2. **Lambda loads the KB** from S3 for that site (cached in memory on warm starts)
3. **Search runs in two passes:**
   - Full-phrase tag match (highest weight)
   - Multi-word tag match (weighted by tag length)
   - Keyword scoring against page title + content
4. **Best-matching KB entry** is selected and its content is injected into a prompt
5. **Bedrock generates an answer** grounded strictly in that content
6. **Response is returned** as JSON with the answer and matched page title

---

## 🔒 Security

- All sensitive config (bucket names, model IDs) stored in **Lambda environment variables** — never in code or GitHub
- `.env` used locally for development; excluded from version control via `.gitignore`
- CORS configured in Lambda response headers
- S3 buckets are private; Lambda accesses them via IAM role

**Environment variables required (set in AWS Lambda Console):**

| Variable | Description |
|----------|-------------|
| `BUCKET_NEXTGEN` | S3 bucket name for NextGen site |
| `BUCKET_INFOTEK` | S3 bucket name for InfotekGuide site |
| `BUCKET_SCHAUMBURG` | S3 bucket name for Schaumburg site |
| `BEDROCK_MODEL_ID` | Bedrock model ID (Nova Micro) |

---

## 🚀 Deployment

### Lambda
1. Zip `shared-lambda/handler.py` + `requirements.txt`
2. Upload to AWS Lambda
3. Set environment variables (see Security section above)
4. Connect to API Gateway with a `POST /chat` route

### Wix Frontend
1. Open Wix Editor → Add HTML embed element
2. Paste contents of `frontend/wix_embed.html`
3. Update `API_URL` in the embed to point to your API Gateway endpoint
4. Publish the page

### Local Development
```bash
cd shared-lambda
pip install -r requirements.txt
# Create a .env file with your environment variables
python -c "from handler import lambda_handler; print(lambda_handler({'httpMethod': 'POST', 'body': '{\"question\": \"what services do you offer?\", \"source\": \"infotekguide\"}'}, None))"
```

---

## 📦 Requirements

```
boto3
botocore
python-dotenv
```

Install with:
```bash
pip install -r shared-lambda/requirements.txt
```

---

## 💡 Key Design Decisions

- **Single shared Lambda** routes all 3 sites — reduces cost and maintenance overhead
- **In-memory KB caching** (`KB_CACHE`) eliminates repeated S3 reads on warm Lambda starts
- **Bundle-aware JSON loading** handles both single-page and consolidated multi-entry formats
- **Graceful warmup ping** (`__warmup__`) pre-warms the Lambda without hitting Bedrock
- **Greeting handler** short-circuits LLM calls for simple greetings

---

## 👩‍💻 Author

Built by ** (Reshma) Jabeen**  
AWS Cloud & AI Solutions | Python | Serverless Architecture  
[GitHub](https://github.com/rjabeen04)
