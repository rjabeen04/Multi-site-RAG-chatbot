from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
import json
import os

BASE_URL = "https://www.schaumburgmarketplace.net"
OUTPUT_DIR = "../data"

def clean(html):
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    return " ".join(text.split())

def discover_pages(page, base_url):
    links = set([base_url])
    page.goto(base_url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(2000)
    
    hrefs = page.eval_on_selector_all("a[href]", "els => els.map(el => el.href)")
    
    for href in hrefs:
        if href.startswith(base_url) and not href.endswith(('.pdf', '.jpg', '.png', '.gif', '.svg')):
            links.add(href.rstrip('/'))
    
    return links

def scrape_site():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        print("Discovering pages...")
        all_pages = discover_pages(page, BASE_URL)
        print(f"Found {len(all_pages)} pages:\n")

        for idx, url in enumerate(sorted(all_pages)):
            name = url.replace(BASE_URL, "").strip("/") or "home"
            name = name.replace("/", "_") or f"page_{idx}"
            
            print(f"Scraping {name} → {url}")

            try:
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_timeout(2000)

                cleaned_text = clean(page.content())

                output_path = os.path.join(OUTPUT_DIR, f"{name}.json")
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(
                        {
                            "title": name.replace("_", " ").title(),
                            "content": cleaned_text,
                            "url": url
                        },
                        f,
                        indent=2,
                        ensure_ascii=False
                    )

                print(f"  ✔ Saved {output_path}")

            except Exception as e:
                print(f"  ✖ Failed: {e}")

        browser.close()

    print(f"\nDone! All pages saved in {OUTPUT_DIR}/")

if __name__ == "__main__":
    scrape_site()
