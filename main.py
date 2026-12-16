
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

def generate_storyboard():
    if not API_KEY:
        raise ValueError("GEMINI_API_KEY is missing")

    url = (
        "https://generativelanguage.googleapis.com/"
        "v1beta/models/gemini-3.5-flash-lite:generateContent"
        f"?key={API_KEY}"
    )

    prompt = f"""
برای یک مستند علمی سینمایی درباره موضوع زیر،
یک سناریوی دقیق و یک نقشه انیمیشن تولید کن.

موضوع: {TOPIC}

خروجی باید فقط JSON معتبر باشد.

ساختار:
{{
  "title": "عنوان مستند",
  "scenes": [
    {{
      "number": 1,
      "title": "عنوان صحنه",
      "narration": "متن کامل گویندگی این صحنه",
      "visual_description": "شرح دقیق تصویر سه بعدی",
      "objects": ["اشیای موجود در صحنه"],
      "actions": ["اتفاقات و حرکت های تصویری به ترتیب"],
      "camera": "حرکت و زاویه دوربین",
      "duration": 20
    }}
  ]
}}

قوانین:
- دقیقاً ۶ صحنه مستقل بساز.
- روایت علمی، دقیق و بدون اطلاعات ساختگی باشد.
- متن فارسی روان و مناسب گویندگی باشد.
- هر صحنه باید ادامه منطقی صحنه قبلی باشد.
- اتفاقات تصویری باید دقیقاً با متن همان صحنه هماهنگ باشند.
- برای هر صحنه حرکت واقعی اجسام و دوربین را شرح بده.
- از توصیف های مبهم مثل «تصویر زیبایی از فضا» استفاده نکن.
- برای پدیده های علمی، شکل، اندازه نسبی، جهت حرکت و تغییرات را مشخص کن.
- هر بخش narration باید مستقل و قابل گویندگی باشد.
- duration زمان پیشنهادی بر حسب ثانیه است.
"""

    data = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.3
        }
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
                request, timeout=120
            ) as response:
                result = json.loads(
                    response.read().decode("utf-8")
                )

            raw = result["candidates"][0]["content"]["parts"][0]["text"]
            storyboard = json.loads(raw)

            scenes = storyboard.get("scenes", [])

            if len(scenes) != 6:
                raise ValueError("Expected exactly 6 scenes")

            for scene in scenes:
                required = [
                    "narration",
                    "visual_description",
                    "objects",
                    "actions",
                    "camera"
                ]

                for key in required:
                    if key not in scene:
                        raise ValueError(
                            f"Missing {key} in scene {scene.get('number')}"
                        )

            return storyboard

        except urllib.error.HTTPError as error:
            print("Gemini API Error:", error.code)
            print(error.read().decode("utf-8"))

            if error.code not in (429, 500, 502, 503, 504):
                raise

            if attempt == 4:
                raise

            time.sleep(15 * (attempt + 1))

    raise RuntimeError("Storyboard generation failed")


def main():
    Path("output").mkdir(exist_ok=True)

    storyboard = generate_storyboard()

    with open(
        "output/storyboard.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            storyboard,
            file,
            ensure_ascii=False,
            indent=2
        )

    full_script = "\n\n".join(
        scene["narration"]
        for scene in storyboard["scenes"]
    )

    with open(
        "output/script.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write(full_script)

    print("Script generated.")
    print("Six-scene storyboard generated.")


if __name__ == "__main__":
    main()
