import os
import json
from datetime import datetime
import requests
from dotenv import load_dotenv

load_dotenv()

TOPICS = [
    ("RCM Denial Management", "LinkedIn", "Preventing front-desk registration denials"),
    ("EMR Consulting", "LinkedIn", "4 post-go-live EMR workflow bottlenecks"),
    ("Prior Authorization", "X", "Automating prior auth status checks inside EMR"),
    ("Clean Claim Rate", "LinkedIn", "Achieving 98% clean claim rate benchmarks"),
    ("EMR Training & Adoption", "Facebook", "15-minute daily huddles that cut charting time"),
]

def generate_with_gemini(topic: str, platform: str, angle: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return f"[{platform}] {topic} — {angle}\n\nVisit https://zsrev.com/ to learn how our EMR & RCM team helps clinics reduce denials and streamline workflows.\n#RCM #EMR #zsrev"

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    prompt = (
        f"Write a concise, high-converting {platform} post for zsrev.com "
        f"(a B2B EMR consulting and RCM denial management company). "
        f"Topic: {topic}. Angle: {angle}. Include a clear CTA to https://zsrev.com/ "
        f"and 3-5 relevant hashtags. Output only the post text."
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        r = requests.post(url, json=payload, timeout=30)
        r.raise_for_status()
        data = r.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as e:
        return f"[Fallback Draft] {topic}: {angle} — Learn more at https://zsrev.com/ (Error: {e})"

def send_to_telegram(text: str):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("Telegram credentials not set — skipping Telegram notification.")
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=15)
        print("Sent draft to Telegram.")
    except Exception as e:
        print(f"Telegram send failed: {e}")

def main():
    day_idx = datetime.utcnow().timetuple().tm_yday % len(TOPICS)
    topic, platform, angle = TOPICS[day_idx]
    draft = generate_with_gemini(topic, platform, angle)

    out = {
        "date": datetime.utcnow().strftime("%Y-%m-%d"),
        "topic": topic,
        "platform": platform,
        "angle": angle,
        "draft": draft,
    }
    with open("daily_campaign_draft.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    message = f"📣 zsrev.com Daily Draft ({out['date']})\nPlatform: {platform}\nTopic: {topic}\n\n{draft}"
    print(message)
    send_to_telegram(message)

if __name__ == "__main__":
    main()
