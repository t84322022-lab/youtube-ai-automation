
import os
import json
import time
import urllib.request
import urllib.error
from pathlib import Path

API_KEY = os.getenv("GEMINI_API_KEY")
TOPIC = os.getenv(
    "VIDEO_TOPIC",
    "چگونه سیاه‌چاله‌ها تشکیل می‌شوند؟"
)

def generate_script(topic):
    if not API_KEY:
        raise ValueError("GEMINI_API_KEY is missing!")

    url = (
        "https://generativelanguage.googleapis.com/"
        "v1beta/models/gemini-3.5-flash-lite:generateContent"
        f"?key={API_KEY}"
    )

    prompt = f"""
برای یک ویدیوی آموزشی یوتیوب درباره موضوع زیر سناریو بنویس:

موضوع: {topic}

شرایط:
- شروع جذاب
- توضیح علمی و دقیق
- زبان فارسی روان
- ساختار مناسب ویدیوی آموزشی
- تقسیم متن به ۶ بخش مشخص
- هر بخش دارای عنوان کوتاه باشد
- پایان تأثیرگذار

فقط متن سناریو را تولید کن.
"""

    data = {
        "contents": [{
            "parts": [{"text": prompt}]
        }]
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    for attempt in range(5):
        try:
            with urllib.request.urlopen(
                request, timeout=90
            ) as response:
                result = json.loads(
                    response.read().decode("utf-8")
                )

            return result["candidates"][0]["content"]["parts"][0]["text"]

        except urllib.error.HTTPError as error:
            message = error.read().decode("utf-8")
            print("Gemini API Error:", error.code, message)

            if error.code not in (429, 500, 502, 503, 504):
                raise

            if attempt == 4:
                raise

            wait = 15 * (attempt + 1)
            print(f"Retrying in {wait} seconds...")
            time.sleep(wait)

    raise RuntimeError("Script generation failed")


def main():
    print("YouTube AI System Started!")

    script = generate_script(TOPIC)

    Path("output").mkdir(exist_ok=True)

    with open(
        "output/script.txt", "w", encoding="utf-8"
    ) as file:
        file.write(script)

    print("Script generated successfully!")


if __name__ == "__main__":
    main()
