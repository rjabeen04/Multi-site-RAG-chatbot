# NextGen Code Expert Chatbot

## Project Structure
```
nextgencode-chatbot/
├── data/              # Scraped JSON files (one per page)
├── frontend/          # Chat widget
│   ├── app.js         # Sends source: "nextgen"
│   ├── style.css
│   └── chat_widget.html
├── data_ingestion/    # Scraper
│   └── scrape.py
└── README.md
```

## Setup

### 1. Scrape website
```bash
cd data_ingestion
pip install playwright beautifulsoup4 lxml
playwright install chromium
python scrape.py
```

### 2. Create S3 bucket
```bash
aws s3 mb s3://nextgencode-chatbot-kb
aws s3 sync ../data s3://nextgencode-chatbot-kb/
```

### 3. Run locally
```bash
cd frontend
python3 -m http.server 8080
# Open http://localhost:8080/chat_widget.html
```

## Notes
- Uses same Lambda as ITEXPS (source routing)
- API endpoint: `https://0sobzbid25.execute-api.us-east-1.amazonaws.com/ask`
- Sends `source: "nextgen"` in request body
