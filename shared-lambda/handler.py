import json
import boto3
from botocore.exceptions import ClientError

# ============================================================
# 1. AWS CLIENTS & CONFIG
# ============================================================
s3 = boto3.client("s3")
bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")

NOVA_MICRO_ARN = "us.amazon.nova-micro-v1:0"

BUCKETS = {
    "nextgen": "nextgencode-chatbot-kb-prod",
    "infotekguide": "infotekguide-chatbot-kb-prod",
    "schaumburg": "schaumburgmarketplace-chatbot-kb-prod",
}

BRAND_CONFIG = {
    "nextgen": {"name": "NextGen Code Expert", "fallback_url": "https://www.nextgencodeexpert.com/contact"},
    "infotekguide": {"name": "InfotekGuide", "fallback_url": "https://www.infotekguide.net/contact"},
    "schaumburg": {"name": "Schaumburg Marketplace", "fallback_url": "https://www.schaumburgmarketplace.net/contact-us"}
}

# Global Cache to persist data across "warm" Lambda starts
KB_CACHE = {}

# ============================================================
# 2. UTILS & DATA LOADING
# ============================================================
def cors_headers():
    return {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Allow-Methods": "OPTIONS,POST"
    }

def load_knowledge_base(source):
    """Downloads and flattens bundled JSON files from S3 into a searchable list."""
    if source in KB_CACHE:
        return KB_CACHE[source]
    
    bucket = BUCKETS.get(source)
    if not bucket: raise ValueError(f"Unknown source: {source}")
    
    kb_entries = []
    try:
        resp = s3.list_objects_v2(Bucket=bucket)
        for obj in resp.get("Contents", []):
            if not obj["Key"].endswith(".json"): continue
            
            # Download and parse
            file_content = s3.get_object(Bucket=bucket, Key=obj["Key"])["Body"].read().decode("utf-8")
            data = json.loads(file_content)

            # Bundle-Aware Logic: If the JSON is a list, treat each item as an entry
            items = data if isinstance(data, list) else [data]
            
            for item in items:
                # Unwrap consolidated format: {"source": "x.json", "data": {...}}
                payload = item.get("data", item) if isinstance(item, dict) and "data" in item else item
                payload = payload if isinstance(payload, dict) else {}
                kb_entries.append({
                    "key": item.get("source", obj["Key"]) if isinstance(item, dict) else obj["Key"],
                    "title": payload.get("name") or payload.get("title", "Info"),
                    "content": json.dumps(payload),
                    "url": payload.get("url") or f"https://{source}.net",
                    "tags": [t.lower() for t in payload.get("tags", [])]
                })
                
        KB_CACHE[source] = kb_entries
        return kb_entries
    except Exception as e:
        print(f"Error loading KB: {e}")
        return []

# ============================================================
# 3. SEARCH & GENERATION
# ============================================================
def find_best_match(question, kb):
    """Scores entries based on Tags and Content hits."""
    q_lower = question.lower().translate(str.maketrans('', '', '?!.,\''))
    q_words = q_lower.split()
    STOP_WORDS = {"what", "is", "the", "how", "do", "i", "a", "an", "of", "for", "to", "me", "can", "you"}
    filtered_q = [w for w in q_words if w not in STOP_WORDS]

    best_entry = None
    max_score = 0

    for entry in kb:
        score = 0
        # Full phrase match in tags (highest weight)
        if q_lower in entry["tags"]:
            score += 100
        # Multi-word tag match — longer tag = higher score
        for tag in entry["tags"]:
            if tag in q_lower:
                score += 10 * len(tag.split())
        # Keyword scoring on content
        search_text = (entry["title"] + " " + entry["content"]).lower()
        score += sum(1 for w in filtered_q if w in search_text)

        if score > max_score:
            max_score = score
            best_entry = entry

    return best_entry or (kb[0] if kb else None)

def generate_answer(context, question, entry, source):
    config = BRAND_CONFIG.get(source, BRAND_CONFIG["infotekguide"])
    
    end_link = f"[{entry['title']}]({entry['url']})" if entry['url'] != config['fallback_url'] else ""
    prompt = f"""You are a helpful assistant for {config['name']}.
Answer the question using ONLY the context below. Be complete and do not cut off your answer.
If the context does not contain the answer, say: "I don't have that info. Please visit [Contact Us]({config['fallback_url']})."
{"Always end with exactly one link on its own line: " + end_link if end_link else ""}

CONTEXT: {context}
QUESTION: {question}"""

    try:
        response = bedrock.converse(
            modelId=NOVA_MICRO_ARN,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": 600, "temperature": 0.1}
        )
        return response["output"]["message"]["content"][0]["text"]
    except Exception as e:
        return f"Service temporarily unavailable. Please check our [Website]({config['fallback_url']})."

# ============================================================
# 4. HANDLER
# ============================================================
def lambda_handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return {"statusCode": 200, "headers": cors_headers(), "body": ""}

    try:
        body = json.loads(event.get("body", "{}"))
        question = body.get("question", "").strip()
        source = body.get("source", "infotekguide")

        if not question:
            return {"statusCode": 400, "headers": cors_headers(), "body": json.dumps({"error": "No question provided"})}

        # Warmup ping — return early without hitting Bedrock
        if question == "__warmup__":
            return {"statusCode": 200, "headers": cors_headers(), "body": json.dumps({"answer": "ok"})}

        # Greeting handler
        greetings = {"hi", "hello", "hey", "how are you", "good morning", "good afternoon", "good evening"}
        q_clean = question.lower().strip("!.,")
        if q_clean in greetings or any(q_clean.startswith(g) for g in greetings):
            config = BRAND_CONFIG.get(source, list(BRAND_CONFIG.values())[0])
            return {"statusCode": 200, "headers": cors_headers(), "body": json.dumps({"answer": f"Hello! How can I help you today? Please visit [Contact Us]({config['fallback_url']}) for more information.", "matched_item": "Greeting", "source": source})}

        # 1. Load Data (Uses Cache if warm)
        kb = load_knowledge_base(source)
        if not kb:
            raise ValueError("Knowledge base is empty or unreachable.")

        # 2. Search
        match = find_best_match(question, kb)

        # 3. Generate
        answer = generate_answer(match["content"], question, match, source)

        return {
            "statusCode": 200,
            "headers": cors_headers(),
            "body": json.dumps({
                "answer": answer,
                "matched_item": match["title"],
                "source": source
            })
        }

    except Exception as e:
        print(f"Lambda Error: {e}")
        return {"statusCode": 500, "headers": cors_headers(), "body": json.dumps({"error": "Internal server error"})}