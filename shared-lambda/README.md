# Shared Lambda for Multi-Site Chatbot

Handles 3-4 sites via source routing.

## Supported Sites

| Source | S3 Bucket | Brand |
|--------|-----------|-------|
| `itexps` | itexps-chatbot-kb-prod | ITEXPS |
| `nextgen` | nextgencode-chatbot-kb | NextGen Code Expert |

## How It Works

1. Frontend sends `source` parameter in request body
2. Lambda routes to correct S3 bucket
3. Returns brand-specific response

## Deploy

```bash
zip handler.zip handler.py
# Upload to AWS Lambda Console
```

## Add New Site

1. Add bucket to `BUCKETS` dict
2. Add config to `BRAND_CONFIG` dict
3. Create `KEYWORDS_MAP_<site>` and add to `KEYWORDS_MAPS`
