
import os
import json
import time
import random
import urllib.request
import urllib.error
from pathlib import Path

API_KEY = os.getenv("GEMINI_API_KEY")

MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash"
]

TOPIC = os.getenv(
    "VIDEO_TOPIC",
    "چگونه سیاه‌چاله‌ها تشکیل می‌شوند؟"
)


def build_prompt():
    return f"""
برای یک مستند علمی سینمایی درباره موضوع زیر،
سناریوی دقیق و نقشه انیمیشن سه‌بعدی تولید کن.

موضوع: {TOPIC}

خروجی فقط JSON معتبر باشد.

ساختار:

{{
  "title": "عنوان مستند",
  "scenes": [
    {{
      "number": 1,
      "title": "عنوان صحنه",
      "narration": "متن کامل گویندگی",
      "visual_description": "شرح دقیق تصویر سه‌بعدی",
      "objects": ["اشیای موجود در صحنه"],
      "actions": ["حرکت‌ها و اتفاقات تصویری"],
      "camera": "حرکت و زاویه دوربین",
      "duration": 20
    }}
  ]
}}

قوانین:
- دقیقاً ۶ صحنه تولید کن.
- اطلاعات علمی دقیق و بدون جعل باشند.
- متن فارسی روان و مناسب گویندگی مستند باشد.
- صحنه‌ها ادامه منطقی یکدیگر باشند.
- تصاویر دقیقاً با متن گویندگی هماهنگ باشند.
- حرکت اجسام و دوربین را با جزئیات شرح بده.
- اندازه نسبی، جهت حرکت و تغییرات را مشخص کن.
- از توصیف‌های مبهم خودداری کن.
- مدت هر صحنه بر حسب ثانیه باشد.
"""


def validate_storyboard(storyboard):
    scenes = storyboard.get("scenes", [])

    if len(scenes) != 6:
        raise ValueError("Expected exactly 6 scenes")

    required = [
        "narration",
        "visual_description",
        "objects",
        "actions",
        "camera"
    ]

    for index, scene in enumerate(scenes, start=1):
        for key in required:
            if key not in scene:
                raise ValueError(
                    f"Missing {key} in scene {index}"
                )

        if not isinstance(scene["narration"], str):
            raise ValueError(
                f"Invalid narration in scene {index}"
            )

        if not scene["narration"].strip():
            raise ValueError(
                f"Empty narration in scene {index}"
            )

    return storyboard


def request_model(model):
    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{model}:generateContent"
    )

    data = {
        "contents": [{
            "parts": [{
                "text": build_prompt()
            }]
        }],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.3,
            "maxOutputTokens": 12000
        }
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": API_KEY
        },
        method="POST"
    )

    with urllib.request.urlopen(
        request,
        timeout=180
    ) as response:
        result = json.loads(
            response.read().decode("utf-8")
        )

    raw = result["candidates"][0]["content"]["parts"][0]["text"]

    storyboard = json.loads(raw)

    return validate_storyboard(storyboard)


def generate_storyboard():

    if not API_KEY:
        raise ValueError("GEMINI_API_KEY is missing")

    for model in MODELS:

        print(f"Trying Gemini model: {model}")

        for attempt in range(3):

            try:
                storyboard = request_model(model)

                print(
                    f"Storyboard generated with {model}"
                )

                return storyboard

            except urllib.error.HTTPError as error:

                body = error.read().decode(
                    "utf-8",
                    errors="replace"
                )

                print(
                    f"Gemini error {error.code} on {model}"
                )
                print(body)

                if error.code == 404:
                    print("Model unavailable. Switching model.")
                    break

                if error.code not in (
                    429, 500, 502, 503, 504
                ):
                    raise

            except (
                urllib.error.URLError,
                TimeoutError,
                OSError
            ) as error:

                print(
                    f"Connection error on {model}: {error}"
                )

            except (
                json.JSONDecodeError,
                KeyError,
                IndexError,
                ValueError
            ) as error:

                print(
                    f"Invalid model response: {error}"
                )

                if attempt == 2:
                    break

            if attempt < 2:
                wait = (10 * (2 ** attempt)) + random.randint(1, 5)

                print(
                    f"Retrying {model} in {wait} seconds..."
                )

                time.sleep(wait)

        print(f"Switching from {model}...")

    raise RuntimeError(
        "All Gemini models failed. "
        "Check Gemini API availability and project limits."
    )


def main():

    output_dir = Path("output")
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Generating documentary storyboard...")

    storyboard = generate_storyboard()

    with open(
        output_dir / "storyboard.json",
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
        output_dir / "script.txt",
        "w",
        encoding="utf-8"
    ) as file:
        file.write(full_script)

    print("Script generated successfully.")
    print("Six-scene storyboard generated.")


if __name__ == "__main__":
    main()
