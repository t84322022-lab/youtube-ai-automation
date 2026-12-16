
import os
import json
import time
import urllib.request
import urllib.error
from pathlib import Path

API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = "gemini-3.8-flash"

TOPIC = os.getenv(
    "VIDEO_TOPIC",
    "چگونه سیاه‌چاله‌ها تشکیل می‌شوند؟"
)


def generate_storyboard():

    if not API_KEY:
        raise ValueError("GEMINI_API_KEY is missing")

    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{MODEL}:generateContent"
        f"?key={API_KEY}"
    )

    prompt = f"""
برای یک مستند علمی سینمایی و دقیق درباره موضوع زیر،
یک سناریوی کامل و نقشه انیمیشن سه‌بعدی تولید کن.

موضوع: {TOPIC}

خروجی فقط JSON معتبر باشد.

ساختار خروجی:

{{
  "title": "عنوان مستند",
  "scenes": [
    {{
      "number": 1,
      "title": "عنوان صحنه",
      "narration": "متن کامل گویندگی",
      "visual_description": "شرح دقیق تصویر سه‌بعدی",
      "objects": ["اشیای موجود در صحنه"],
      "actions": ["حرکت‌ها و اتفاقات تصویری به ترتیب"],
      "camera": "زاویه و حرکت دوربین",
      "duration": 20
    }}
  ]
}}

قوانین:

- دقیقاً ۶ صحنه مستقل تولید کن.
- روایت علمی، دقیق و بدون اطلاعات ساختگی باشد.
- متن فارسی روان و مناسب گویندگی مستند باشد.
- هر صحنه ادامه منطقی صحنه قبلی باشد.
- اتفاقات تصویری دقیقاً با متن گویندگی هماهنگ باشند.
- حرکت اجسام و دوربین را با جزئیات توضیح بده.
- شکل، اندازه نسبی، جهت حرکت و تغییرات پدیده‌ها را مشخص کن.
- از توصیف‌های مبهم خودداری کن.
- برای هر صحنه یک روایت مستقل و قابل گویندگی بنویس.
- مدت هر صحنه بر حسب ثانیه باشد.
- از تکرار غیرضروری مطالب خودداری کن.
"""

    data = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.3
        }
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={
            "Content-Type": "application/json"
        },
        method="POST"
    )

    for attempt in range(5):

        try:
            with urllib.request.urlopen(
                request,
                timeout=120
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

            raw = result["candidates"][0]["content"]["parts"][0]["text"]

            storyboard = json.loads(raw)

            scenes = storyboard.get("scenes", [])

            if len(scenes) != 6:
                raise ValueError(
                    "Expected exactly 6 scenes"
                )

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
                            f"Missing {key} in scene "
                            f"{scene.get('number')}"
                        )

                if not scene["narration"].strip():
                    raise ValueError(
                        f"Empty narration in scene "
                        f"{scene.get('number')}"
                    )

            return storyboard

        except urllib.error.HTTPError as error:

            error_body = error.read().decode(
                "utf-8",
                errors="replace"
            )

            print(
                "Gemini API Error:",
                error.code
            )

            print(error_body)

            if error.code not in (
                429, 500, 502, 503, 504
            ):
                raise

            if attempt == 4:
                raise

            wait_time = 20 * (2 ** attempt)

            print(
                f"Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)

        except (
            urllib.error.URLError,
            TimeoutError
        ) as error:

            print("Network Error:", error)

            if attempt == 4:
                raise

            wait_time = 20 * (2 ** attempt)

            print(
                f"Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)

    raise RuntimeError(
        "Storyboard generation failed"
    )


def main():

    output_dir = Path("output")

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    print("Generating documentary storyboard...")

    storyboard = generate_storyboard()

    storyboard_path = (
        output_dir / "storyboard.json"
    )

    with open(
        storyboard_path,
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

    script_path = (
        output_dir / "script.txt"
    )

    with open(
        script_path,
        "w",
        encoding="utf-8"
    ) as file:

        file.write(full_script)

    print("Script generated successfully.")
    print("Six-scene storyboard generated.")
    print("Output:", output_dir)


if __name__ == "__main__":
    main()
