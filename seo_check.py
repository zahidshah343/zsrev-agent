import json
from datetime import datetime
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://zsrev.com/"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ZSREV-SEO-Audit/1.0)"}

def check_url_status(url: str):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        return r.status_code, r.text
    except Exception as e:
        return None, str(e)

def audit_homepage():
    status, html = check_url_status(BASE_URL)
    report = {
        "checked_at": datetime.utcnow().isoformat() + "Z",
        "url": BASE_URL,
        "status_code": status,
        "checks": []
    }
    if status != 200:
        report["checks"].append({"item": "Homepage Accessible", "status": "FAIL", "note": f"Status={status} ({html[:120]})"})
        return report

    soup = BeautifulSoup(html, "html.parser")

    # Title
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    t_len = len(title)
    t_ok = 30 <= t_len <= 65
    report["checks"].append({
        "item": "Page Title Tag (50-60 chars ideal)",
        "status": "PASS" if t_ok else "WARN",
        "value": title,
        "note": f"Length: {t_len} chars"
    })

    # Meta Description
    meta_desc = soup.find("meta", attrs={"name": "description"})
    desc = meta_desc["content"].strip() if meta_desc and meta_desc.get("content") else ""
    d_len = len(desc)
    d_ok = 120 <= d_len <= 165
    report["checks"].append({
        "item": "Meta Description (150-160 chars ideal)",
        "status": "PASS" if d_ok else "WARN",
        "value": desc,
        "note": f"Length: {d_len} chars"
    })

    # H1 Tags
    h1s = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
    report["checks"].append({
        "item": "Single H1 Heading",
        "status": "PASS" if len(h1s) == 1 else "WARN",
        "value": " | ".join(h1s[:3]),
        "note": f"Found {len(h1s)} H1 tag(s)"
    })

    # Canonical
    canonical = soup.find("link", attrs={"rel": "canonical"})
    c_href = canonical["href"].strip() if canonical and canonical.get("href") else ""
    report["checks"].append({
        "item": "Canonical URL Tag",
        "status": "PASS" if c_href else "FAIL",
        "value": c_href,
        "note": "Present" if c_href else "Missing canonical link tag"
    })

    # Open Graph
    og_title = soup.find("meta", attrs={"property": "og:title"})
    og_desc = soup.find("meta", attrs={"property": "og:description"})
    og_ok = bool(og_title and og_desc)
    report["checks"].append({
        "item": "Open Graph / Social Meta Tags",
        "status": "PASS" if og_ok else "WARN",
        "value": f"og:title={'yes' if og_title else 'no'}, og:description={'yes' if og_desc else 'no'}",
        "note": "Clean previews on LinkedIn/X" if og_ok else "Missing og:title or og:description"
    })

    # robots.txt & sitemap.xml
    for path in ["robots.txt", "sitemap.xml"]:
        full_url = urljoin(BASE_URL, path)
        code, _ = check_url_status(full_url)
        report["checks"].append({
            "item": f"{path} Accessibility",
            "status": "PASS" if code == 200 else "WARN",
            "value": full_url,
            "note": f"HTTP {code}"
        })

    return report

if __name__ == "__main__":
    result = audit_homepage()
    print(f"=== SEO Audit for {result['url']} ({result['checked_at']}) ===")
    for c in result["checks"]:
        print(f"[{c['status']}] {c['item']} -> {c['note']}")
    with open("seo_report.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print("Saved seo_report.json")
