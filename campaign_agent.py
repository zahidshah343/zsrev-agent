import json, os, re
from datetime import datetime, timezone
import requests
from dotenv import load_dotenv
from google import genai

load_dotenv()
TOPICS = [
    ("RCM Denial Management", "LinkedIn", "Preventing front-desk registration denials"),
    ("EMR Consulting", "LinkedIn", "4 post-go-live EMR workflow bottlenecks"),
    ("Prior Authorization", "X", "Automating prior auth status checks inside EMR"),
    ("Clean Claim Rate", "LinkedIn", "Achieving 98% clean claim rate benchmarks"),
    ("EMR Training & Adoption", "Facebook", "15-minute daily huddles that cut charting time"),
]
MODELS_TO_TRY = [os.getenv("GEMINI_MODEL", "gemini-3.8-flash")]
def _redact(t): return re.sub(r"AQ\.[A-Za-z0-9._-]+", "AQ.REDACTED", re.sub(r"key=[^&\s]+", "key=REDACTED", t))
def generate_with_gemini(topic, platform, angle):
    key = os.getenv("GEMINI_API_KEY")
    if not key: return f"[{platform}] {topic} — {angle}\nhttps://zsrev.com/ #RCM #EMR #zsrev"
    prompt = f"Write a concise, high-converting {platform} post for zsrev.com (B2B EMR consulting & RCM denial management). Topic: {topic}. Angle: {angle}. Include CTA to https://zsrev.com/ and 3-5 hashtags. Output only the post text."
    client = genai.Client(api_key=key)
    last_err = None
    for m in dict.fromkeys(MODELS_TO_TRY):
        try:
            r = client.interactions.create(model=m, input=prompt, store=False)
            txt = (getattr(r, "output_text", None) or "").strip()
            if txt: return txt
        except Exception as e: last_err = _redact(str(e))
    return f"[Fallback Draft] {topic}: {angle} — https://zsrev.com/ (Error: {last_err or 'empty'})"
def send_to_telegram(text):
    tok, cid = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not tok or not cid: return
    try:
        requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json={"chat_id": cid, "text": text}, timeout=15).raise_for_status()
    except Exception as e: print("Telegram error:", _redact(str(e)))
def main():
    now = datetime.now(timezone.utc)
    topic, platform, angle = TOPICS[now.timetuple().tm_yday % len(TOPICS)]
    draft = generate_with_gemini(topic, platform, angle)
    out = {"date": now.strftime("%Y-%m-%d"), "topic": topic, "platform": platform, "angle": angle, "draft": draft}
    with open("daily_campaign_draft.json", "w", encoding="utf-8") as f: json.dump(out, f, indent=2)
    msg = f"📣 zsrev.com Daily Draft ({out['date']})\nPlatform: {platform}\nTopic: {topic}\n\n{draft}"
    print(msg); send_to_telegram(msg)
if __name__ == "__main__": main()
