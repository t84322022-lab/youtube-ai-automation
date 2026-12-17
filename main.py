
import os
import json
import time
import random
import re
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
    "سفری به ناشناخته‌های جهان؛ از زمین تا اعماق کیهان"
)

CHARACTERS = {
    "arad": {
        "name": "آراد",
        "role": "پرسشگر",
        "description": (
            "مرد جوان، کنجکاو، باهوش و پرانرژی. "
            "او نماینده مخاطب است و سؤال‌های طبیعی و عمیق می‌پرسد."
        ),
        "voice": "صدای جوان، واضح، پرانرژی و طبیعی"
    },
    "doctor_rad": {
        "name": "دکتر راد",
        "role": "دانشمند",
        "description": (
            "مرد دانشمند، باتجربه، آرام و دقیق. "
            "او مفاهیم علمی را با مثال و توضیح قابل فهم بیان می‌کند."
        ),
        "voice": "صدای مردانه، بم، عمیق، آرام و مستند"
    }
}


def build_prompt():
    return f"""
تو نویسنده و کارگردان یک مجموعه علمی سینمایی هستی.

یک قسمت کامل و جذاب درباره موضوع زیر بساز:

موضوع: {TOPIC}

این مجموعه باید داستان‌محور باشد، نه یک سخنرانی علمی معمولی.

شخصیت‌های ثابت:

شخصیت اول:
نام: آراد
شناسه: arad
ویژگی: جوان، کنجکاو، باهوش و پرسشگر.
وظیفه: سؤال‌های واقعی و هوشمندانه مخاطب را مطرح می‌کند.

شخصیت دوم:
نام: دکتر راد
شناسه: doctor_rad
ویژگی: دانشمند باتجربه، آرام، دقیق و خوش‌بیان.
وظیفه: پاسخ علمی می‌دهد و موضوع را با مثال و آزمایش توضیح می‌دهد.

شخصیت‌ها باید در تمام قسمت‌ها ظاهر، لباس و هویت ثابتی داشته باشند.

ساختار داستان:

- قسمت با یک اتفاق جذاب و غیرمنتظره شروع شود.
- آراد با مشاهده اتفاق، سؤال مطرح کند.
- دکتر راد پاسخ را با توضیح علمی بدهد.
- در طول داستان یک کشف یا مسئله تازه مطرح شود.
- شخصیت‌ها با هم وارد موقعیت‌ها و محیط‌های مختلف شوند.
- هر صحنه ادامه منطقی صحنه قبلی باشد.
- پایان قسمت یک نتیجه علمی و یک نکته تأمل‌برانگیز داشته باشد.

گفت‌وگوها:

- دقیقاً از دو شخصیت بالا استفاده کن.
- هر صحنه حداقل 4 و حداکثر 7 نوبت دیالوگ داشته باشد.
- هر نوبت دیالوگ فقط متعلق به یک شخصیت باشد.
- ترتیب پرسش و پاسخ طبیعی باشد.
- آراد نباید فقط سؤال‌های ساده و تکراری بپرسد.
- دکتر راد نباید پاسخ‌های طولانی و خسته‌کننده بدهد.
- پاسخ‌ها باید علمی، قابل فهم و همراه مثال باشند.
- از تکرار اطلاعات در صحنه‌های مختلف خودداری کن.
- گفت‌وگوها باید طبیعی باشند، نه شبیه متن کتاب درسی.

طراحی بصری:

- برای هر صحنه یک تصویر سه‌بعدی سینمایی دقیق طراحی کن.
- هر دو شخصیت در صورت نیاز باید در محیط حضور داشته باشند.
- موقعیت بدن، جهت نگاه و حرکت شخصیت‌ها را مشخص کن.
- برای هر دیالوگ یک دستور تصویری مشخص ارائه بده.
- تغییر نما باید با مفهوم دیالوگ هماهنگ باشد.
- محیط‌ها، اشیا، نور، سایه و عمق میدان را دقیق توصیف کن.
- از نماهای تکراری و تصاویر ثابت خودداری کن.
- برای هر اتفاق علمی، تصویرسازی اختصاصی در نظر بگیر.
- از توصیف‌هایی مانند «یک فضای زیبا» یا «یک تصویر جذاب» استفاده نکن.
- جزئیات تصویری باید قابل تبدیل به دستور ساخت انیمیشن باشند.

دقت علمی:

- اطلاعات علمی معتبر و قابل دفاع باشند.
- عدد، تاریخ یا کشف علمی را جعل نکن.
- بین واقعیت علمی و فرضیه تفاوت قائل شو.
- اگر موضوعی هنوز ناشناخته است، صریحاً بیان کن.
- توضیحات را متناسب با سطح مخاطب عمومی ارائه بده.

خروجی فقط JSON معتبر باشد.
هیچ متن یا توضیحی خارج از JSON ننویس.

ساختار خروجی:

{{
  "title": "عنوان قسمت",
  "topic": "{TOPIC}",
  "characters": [
    {{
      "id": "arad",
      "name": "آراد",
      "role": "پرسشگر",
      "appearance": "توصیف دقیق ظاهر ثابت",
      "clothing": "توصیف لباس ثابت"
    }},
    {{
      "id": "doctor_rad",
      "name": "دکتر راد",
      "role": "دانشمند",
      "appearance": "توصیف دقیق ظاهر ثابت",
      "clothing": "توصیف لباس ثابت"
    }}
  ],
  "scenes": [
    {{
      "number": 1,
      "title": "عنوان صحنه",
      "location": "مکان دقیق اتفاق",
      "duration": 30,
      "narration": "متن کامل تمام دیالوگ‌های صحنه",
      "visual_description": "توصیف کامل صحنه سه‌بعدی",
      "objects": [
        "اشیای حاضر در صحنه"
      ],
      "actions": [
        "حرکت‌ها و اتفاقات تصویری"
      ],
      "camera": "زاویه و حرکت دوربین",
      "dialogue": [
        {{
          "speaker": "arad",
          "text": "متن دیالوگ",
          "emotion": "حالت احساسی",
          "delivery": "نحوه بیان",
          "visual_action": "حرکت شخصیت هنگام صحبت",
          "camera_shot": "نوع نما"
        }},
        {{
          "speaker": "doctor_rad",
          "text": "متن پاسخ",
          "emotion": "حالت احساسی",
          "delivery": "نحوه بیان",
          "visual_action": "حرکت شخصیت هنگام صحبت",
          "camera_shot": "نوع نما"
        }}
      ],
      "visual_beats": [
        {{
          "description": "اتفاق تصویری",
          "objects": ["اشیای حاضر"],
          "movement": "حرکت دقیق",
          "camera": "حرکت دوربین",
          "duration": 5
        }}
      ]
    }}
  ]
}}

قوانین نهایی:

1. دقیقاً 6 صحنه تولید کن.
2. هر صحنه باید 4 تا 7 دیالوگ داشته باشد.
3. شناسه شخصیت‌ها فقط arad و doctor_rad باشد.
4. narration باید از ترکیب دیالوگ‌های همان صحنه ساخته شود.
5. مدت هر صحنه بین 20 تا 45 ثانیه باشد.
6. مدت visual_beats با مدت صحنه تناسب داشته باشد.
7. داستان باید پیوسته باشد.
8. ظاهر دو شخصیت در تمام صحنه‌ها ثابت بماند.
9. دیالوگ‌ها فارسی روان و مناسب گفتار باشند.
10. متن هر دیالوگ باید با حرکت تصویری همان لحظه هماهنگ باشد.
11. برای هر صحنه حداقل 3 اتفاق تصویری مشخص طراحی کن.
12. از تولید زیرنویس یا نوشته‌های تصادفی روی تصویر خودداری کن.
13. از توضیحات کلی و غیرقابل اجرا پرهیز کن.
"""


def extract_json(raw):
    raw = raw.strip()

    raw = re.sub(
        r"^```(?:json)?\s*",
        "",
        raw,
        flags=re.IGNORECASE
    )

    raw = re.sub(
        r"\s*```$",
        "",
        raw
    )

    start = raw.find("{")
    end = raw.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("No JSON object found")

    return json.loads(raw[start:end + 1])


def validate_storyboard(storyboard):

    if not isinstance(storyboard, dict):
        raise ValueError("Storyboard must be a JSON object")

    scenes = storyboard.get("scenes", [])

    if len(scenes) != 6:
        raise ValueError("Expected exactly 6 scenes")

    if not storyboard.get("title"):
        raise ValueError("Missing episode title")

    characters = storyboard.get("characters", [])

    character_ids = {
        character.get("id")
        for character in characters
    }

    if not {"arad", "doctor_rad"}.issubset(character_ids):
        raise ValueError("Both characters are required")

    required_scene_fields = [
        "number",
        "title",
        "location",
        "duration",
        "narration",
        "visual_description",
        "objects",
        "actions",
        "camera",
        "dialogue",
        "visual_beats"
    ]

    for index, scene in enumerate(scenes, start=1):

        for field in required_scene_fields:
            if field not in scene:
                raise ValueError(
                    f"Missing {field} in scene {index}"
                )

        if not isinstance(scene["dialogue"], list):
            raise ValueError(
                f"Invalid dialogue in scene {index}"
            )

        if not 4 <= len(scene["dialogue"]) <= 7:
            raise ValueError(
                f"Scene {index} must have 4 to 7 dialogue turns"
            )

        if not 20 <= int(scene["duration"]) <= 45:
            raise ValueError(
                f"Invalid duration in scene {index}"
            )

        if not scene["visual_description"].strip():
            raise ValueError(
                f"Empty visual description in scene {index}"
            )

        combined_dialogue = []

        for line in scene["dialogue"]:

            if line.get("speaker") not in (
                "arad",
                "doctor_rad"
            ):
                raise ValueError(
                    f"Invalid speaker in scene {index}"
                )

            if not line.get("text", "").strip():
                raise ValueError(
                    f"Empty dialogue in scene {index}"
                )

            for field in [
                "emotion",
                "delivery",
                "visual_action",
                "camera_shot"
            ]:
                if not line.get(field):
                    raise ValueError(
                        f"Missing {field} in scene {index}"
                    )

            combined_dialogue.append(line["text"].strip())

        # Keep narration for compatibility with the old voice.py.
        scene["narration"] = "\n".join(combined_dialogue)

        if not isinstance(scene["visual_beats"], list):
            raise ValueError(
                f"Invalid visual beats in scene {index}"
            )

        if len(scene["visual_beats"]) < 3:
            raise ValueError(
                f"Scene {index} needs at least 3 visual beats"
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
            "temperature": 0.65,
            "maxOutputTokens": 16000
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
        timeout=240
    ) as response:

        result = json.loads(
            response.read().decode("utf-8")
        )

    raw = result["candidates"][0]["content"]["parts"][0]["text"]

    storyboard = extract_json(raw)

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
                    429,
                    500,
                    502,
                    503,
                    504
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

            if attempt < 2:

                wait = (
                    10 * (2 ** attempt)
                    + random.randint(1, 5)
                )

                print(
                    f"Retrying {model} in {wait} seconds..."
                )

                time.sleep(wait)

        print(f"Switching from {model}...")

    raise RuntimeError(
        "All Gemini models failed. "
        "Check Gemini API availability and project limits."
    )


def save_outputs(storyboard):

    output_dir = Path("output")
    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    storyboard_path = output_dir / "storyboard.json"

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

    script_lines = [
        storyboard["title"],
        ""
    ]

    for scene in storyboard["scenes"]:

        script_lines.append(
            f"\n--- صحنه {scene['number']}: {scene['title']} ---\n"
        )

        for line in scene["dialogue"]:

            speaker = (
                "آراد"
                if line["speaker"] == "arad"
                else "دکتر راد"
            )

            script_lines.append(
                f"{speaker}: {line['text']}"
            )

    script_path = output_dir / "script.txt"

    with open(
        script_path,
        "w",
        encoding="utf-8"
    ) as file:

        file.write("\n".join(script_lines))

    characters_path = output_dir / "characters.json"

    with open(
        characters_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            storyboard["characters"],
            file,
            ensure_ascii=False,
            indent=2
        )

    print("Saved storyboard.json")
    print("Saved script.txt")
    print("Saved characters.json")


def main():

    print("=" * 50)
    print("TWO-CHARACTER DOCUMENTARY GENERATOR")
    print("=" * 50)

    print(f"Topic: {TOPIC}")

    print("Characters:")
    print("1. Arad - Questioner")
    print("2. Doctor Rad - Scientist")

    print("Generating cinematic dialogue and storyboard...")

    storyboard = generate_storyboard()

    save_outputs(storyboard)

    print("=" * 50)
    print("STORYBOARD GENERATED SUCCESSFULLY")
    print(f"Episode: {storyboard['title']}")
    print(f"Scenes: {len(storyboard['scenes'])}")
    print("=" * 50)


if __name__ == "__main__":
    main()
