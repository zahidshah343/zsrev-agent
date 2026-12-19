import json
import os
import re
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

MODELS_TO_TRY = [
    os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
]


def _redact_secrets(text: str) -> str:
    text = re.sub(r"key=[^&\s]+", "key=REDACTED", text)
    text = re.sub(r"AQ\.[A-Za-z0-9._-]+", "AQ.REDACTED", text)
    return text


def generate_with_gemini(topic: str, platform: str, angle: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return (
            f"[{platform}] {topic} — {angle}\n\n"
            "Visit https://zsrev.com/ to learn how our EMR & RCM team helps clinics "
            "reduce denials and streamline workflows.\n#RCM #EMR #zsrev"
        )

    prompt = (
        f"Write a concise, high-converting {platform} post for zsrev.com "
        f"(a B2B EMR consulting and RCM denial management company). "
        f"Topic: {topic}. Angle: {angle}. Include a clear CTA to https://zsrev.com/ "
        f"and 3-5 relevant hashtags. Output only the post text."
    )

    client = genai.Client(api_key=api_key)
    last_error = None

    for model_name in dict.fromkeys(MODELS_TO_TRY):
        try:
            interaction = client.interactions.create(
                model=model_name,
                input=prompt,
                store=False,
            )
            text = (getattr(interaction, "output_text", None) or "").strip()
            if text:
                return text
        except Exception as e:
            last_error = _redact_secrets(str(e))

    return (
        f"[Fallback Draft] {topic}: {angle} — Learn more at https://zsrev.com/ "
        f"(Generation error: {last_error or 'empty response'})"
    )


def send_to_telegram(text: str):
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("Telegram credentials not set — skipping Telegram notification.")
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        resp = requests.post(url, json={"chat_id": chat_id, "text": text}, timeout=15)
        resp.raise_for_status()
        print("Sent draft to Telegram.")
    except Exception as e:
        print(f"Telegram send failed: {_redact_secrets(str(e))}")


def main():
    now_utc = datetime.now(timezone.utc)
    day_idx = now_utc.timetuple().tm_yday % len(TOPICS)
    topic, platform, angle = TOPICS[day_idx]
    draft = generate_with_gemini(topic, platform, angle)

    out = {
        "date": now_utc.strftime("%Y-%m-%d"),
        "topic": topic,
        "platform": platform,
        "angle": angle,
        "draft": draft,
    }
    with open("daily_campaign_draft.json", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    message = (
        f"📣 zsrev.com Daily Draft ({out['date']})\n"
        f"Platform: {platform}\n"
        f"Topic: {topic}\n\n{draft}"
    )
    print(message)
    send_to_telegram(message)


if __name__ == "__main__":
    main()
