import json
import os
import random
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
TOPIC = os.getenv("VIDEO_TOPIC", "سفری به ناشناخته‌های جهان؛ از زمین تا اعماق کیهان").strip()
MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite"]
OUTPUT = Path("output")

CHARACTERS = [
    {"id": "arad", "name": "آراد", "role": "پرسشگر", "appearance": "جوان کنجکاو با چهره ثابت و طبیعی", "clothing": "لباس فضانوردی سرمه‌ای با جزئیات فیروزه‌ای"},
    {"id": "doctor_rad", "name": "دکتر راد", "role": "دانشمند", "appearance": "دانشمند میانسال با چهره آرام و ثابت", "clothing": "لباس علمی تیره با جزئیات نقره‌ای"},
]


def build_prompt():
    schema = {
        "title": "عنوان قسمت",
        "topic": TOPIC,
        "characters": CHARACTERS,
        "scenes": [{
            "number": 1,
            "title": "عنوان صحنه",
            "location": "مکان دقیق",
            "duration": 30,
            "narration": "متن دیالوگ‌ها",
            "visual_description": "شرح دقیق محیط سه‌بعدی",
            "objects": ["جرم یا شیء مهم"],
            "actions": ["اتفاق قابل مشاهده"],
            "camera": "نوع نما و حرکت دوربین",
            "dialogue": [
                {"speaker": "arad", "text": "پرسش فارسی", "emotion": "کنجکاو", "delivery": "روان", "visual_action": "کنش قابل مشاهده", "camera_shot": "نمای متوسط"},
                {"speaker": "doctor_rad", "text": "پاسخ علمی فارسی", "emotion": "آرام", "delivery": "شمرده", "visual_action": "اشاره به پدیده", "camera_shot": "نمای نزدیک"},
                {"speaker": "arad", "text": "پرسش تکمیلی", "emotion": "متعجب", "delivery": "طبیعی", "visual_action": "چرخش نگاه به پدیده", "camera_shot": "نمای باز"},
                {"speaker": "doctor_rad", "text": "جمع‌بندی کوتاه", "emotion": "مطمئن", "delivery": "روشن", "visual_action": "نمایش نتیجه علمی", "camera_shot": "نمای نزدیک"}
            ],
            "visual_beats": [
                {"description": "اتفاق تصویری اول و مشخص", "objects": ["جرم اصلی"], "movement": "حرکت آرام جرم", "camera": "حرکت رو به جلو", "duration": 8},
                {"description": "اتفاق تصویری دوم و متفاوت", "objects": ["ساختار علمی"], "movement": "چرخش ساختار", "camera": "چرخش مداری", "duration": 10},
                {"description": "اتفاق تصویری سوم و نتیجه", "objects": ["جزئیات پدیده"], "movement": "گسترش یا تغییر شکل", "camera": "نمای نزدیک", "duration": 8}
            ]
        }]
    }
    return f"""تو نویسنده علمی، فیلمنامه‌نویس و کارگردان یک مستند انیمیشنی سه‌بعدی فارسی هستی.
موضوع قسمت: {TOPIC}

هدف: یک داستان علمی پیوسته، دقیق، جذاب و مناسب مخاطب عمومی بساز. فقط اطلاعات علمی قابل دفاع بنویس؛ واقعیت، فرضیه و ناشناخته‌ها را از هم جدا کن. عدد یا منبع علمی جعل نکن.

دو شخصیت ثابت:
- آراد (arad): جوان کنجکاو و باهوش که سؤال‌های دقیق و طبیعی می‌پرسد.
- دکتر راد (doctor_rad): دانشمند آرام و دقیق که پاسخ‌های علمی روشن و قابل فهم می‌دهد.

ساختار:
- دقیقاً ۶ صحنه پیوسته داشته باش؛ هر صحنه ۲۰ تا ۴۵ ثانیه.
- هر صحنه ۴ تا ۷ نوبت دیالوگ داشته باشد و گوینده هر نوبت فقط یکی از دو شخصیت باشد.
- گفت‌وگوها طبیعی، فارسی روان و مناسب تبدیل متن به گفتار باشند. از جمله‌های خیلی طولانی، واژه‌های دشوار غیرضروری و اعداد نوشتاری مبهم پرهیز کن.
- در هر صحنه حداقل ۳ visual_beats داشته باش. هر beat باید یک اتفاق تصویری مستقل، روشن و قابل تبدیل به هندسه و حرکت سه‌بعدی باشد.
- از تکرار یک کره یا ستاره برای همه موضوعات پرهیز کن. اگر موضوع سیاه‌چاله است، قرص برافزایشی و عدسی گرانشی؛ اگر سیاره است، سطح و جو و قمر؛ اگر کهکشان است، بازوهای مارپیچی؛ اگر سحابی است، توده‌های گاز و غبار را توصیف کن.
- برای هر دیالوگ visual_action مشخص و مرتبط با همان جمله بنویس. دوربین، نور، عمق و حرکت را دقیق توصیف کن.
- شخصیت‌ها فقط در صورتی وارد تصویر شوند که حرکت و حضورشان واقعاً برای صحنه لازم باشد؛ انیمیشن باید موضوع علمی را در اولویت قرار دهد.
- نوشته، زیرنویس یا حروف تصادفی روی تصویر پیشنهاد نکن.

خروجی فقط JSON معتبر و مطابق ساختار زیر باشد. هیچ متن دیگری ننویس:
{json.dumps(schema, ensure_ascii=False)}

قوانین نهایی: title غیرخالی؛ دقیقاً ۶ صحنه؛ هر صحنه ۴ تا ۷ دیالوگ؛ speaker فقط arad یا doctor_rad؛ هر دیالوگ دارای text, emotion, delivery, visual_action, camera_shot؛ هر صحنه دارای حداقل ۳ visual_beats؛ duration هر صحنه ۲۰ تا ۴۵؛ narration باید دقیقاً از متن دیالوگ‌های همان صحنه ساخته شود؛ زبان تمام دیالوگ‌ها فارسی باشد.
"""


def extract_json(raw):
    raw = raw.strip().lstrip("\ufeff")
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.I)
    raw = re.sub(r"\s*```$", "", raw)
    start = raw.find("{")
    end = raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("پاسخ مدل JSON کامل ندارد")
    return json.loads(raw[start:end + 1])


def validate_storyboard(data):
    if not isinstance(data, dict) or not str(data.get("title", "")).strip():
        raise ValueError("عنوان قسمت نامعتبر است")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or len(scenes) != 6:
        raise ValueError("مدل باید دقیقاً ۶ صحنه تولید کند")
    chars = {c.get("id") for c in data.get("characters", []) if isinstance(c, dict)}
    if not {"arad", "doctor_rad"}.issubset(chars):
        data["characters"] = CHARACTERS
    for idx, scene in enumerate(scenes, 1):
        if not isinstance(scene, dict):
            raise ValueError(f"صحنه {idx} ساختار نامعتبر دارد")
        scene["number"] = idx
        for key in ("title", "location", "visual_description", "camera"):
            if not str(scene.get(key, "")).strip():
                raise ValueError(f"فیلد {key} در صحنه {idx} خالی است")
        duration = float(scene.get("duration", 30))
        if not 20 <= duration <= 45:
            raise ValueError(f"مدت صحنه {idx} باید بین ۲۰ تا ۴۵ ثانیه باشد")
        scene["duration"] = duration
        dialogue = scene.get("dialogue")
        if not isinstance(dialogue, list) or not 4 <= len(dialogue) <= 7:
            raise ValueError(f"تعداد دیالوگ‌های صحنه {idx} باید ۴ تا ۷ باشد")
        normalized = []
        for line_no, line in enumerate(dialogue, 1):
            if not isinstance(line, dict) or line.get("speaker") not in ("arad", "doctor_rad"):
                raise ValueError(f"گوینده دیالوگ {line_no} صحنه {idx} نامعتبر است")
            line["text"] = re.sub(r"\s+", " ", str(line.get("text", ""))).strip()
            if not line["text"]:
                raise ValueError(f"متن دیالوگ {line_no} صحنه {idx} خالی است")
            for field in ("emotion", "delivery", "visual_action", "camera_shot"):
                if not str(line.get(field, "")).strip():
                    line[field] = "حرکت طبیعی و متناسب با گفت‌وگو"
            normalized.append(line["text"])
        scene["narration"] = "\n".join(normalized)
        beats = scene.get("visual_beats")
        if not isinstance(beats, list) or len(beats) < 3:
            raise ValueError(f"صحنه {idx} حداقل به ۳ اتفاق تصویری نیاز دارد")
        clean_beats = []
        for beat in beats:
            if not isinstance(beat, dict):
                continue
            beat["description"] = str(beat.get("description", "")).strip()
            if beat["description"]:
                beat["duration"] = max(1.0, float(beat.get("duration", 5) or 5))
                clean_beats.append(beat)
        if len(clean_beats) < 3:
            raise ValueError(f"توصیف اتفاق‌های تصویری صحنه {idx} ناقص است")
        scene["visual_beats"] = clean_beats
        scene.setdefault("objects", [])
        scene.setdefault("actions", [])
    data["topic"] = TOPIC
    data["characters"] = CHARACTERS
    return data


def request_model(model):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": build_prompt()}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.55,
            "maxOutputTokens": 20000,
        },
    }
    request = urllib.request.Request(
        url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": API_KEY}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=300) as response:
        result = json.loads(response.read().decode("utf-8"))
    candidates = result.get("candidates") or []
    if not candidates:
        raise ValueError(f"Gemini پاسخ قابل استفاده نداد: {result.get('promptFeedback', {})}")
    candidate = candidates[0]
    finish = candidate.get("finishReason", "")
    parts = candidate.get("content", {}).get("parts", [])
    raw = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
    if not raw:
        raise ValueError("متن خروجی Gemini خالی است")
    if finish == "MAX_TOKENS":
        raise ValueError("خروجی Gemini به سقف توکن رسید و ناقص ماند")
    return validate_storyboard(extract_json(raw))


def generate_storyboard():
    if not API_KEY:
        raise RuntimeError("کلید GEMINI_API_KEY در GitHub Secrets تنظیم نشده است")
    last_error = None
    for model in MODELS:
        print(f"Generating with {model}...")
        for attempt in range(3):
            try:
                return request_model(model)
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")
                last_error = RuntimeError(f"Gemini HTTP {exc.code}: {body[:1200]}")
                if exc.code == 404:
                    break
                if exc.code not in (408, 429, 500, 502, 503, 504):
                    raise last_error
            except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, json.JSONDecodeError) as exc:
                last_error = exc
            if attempt < 2:
                delay = min(45, 8 * (2 ** attempt) + random.randint(0, 4))
                print(f"Attempt {attempt + 1} failed: {last_error}. Retry in {delay}s")
                time.sleep(delay)
    raise RuntimeError(f"تمام مدل‌های Gemini ناموفق بودند: {last_error}")


def save_outputs(data):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "storyboard.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [data["title"], ""]
    for scene in data["scenes"]:
        lines.append(f"--- صحنه {scene['number']}: {scene['title']} ---")
        for line in scene["dialogue"]:
            speaker = "آراد" if line["speaker"] == "arad" else "دکتر راد"
            lines.append(f"{speaker}: {line['text']}")
        lines.append("")
    (OUTPUT / "script.txt").write_text("\n".join(lines), encoding="utf-8")
    (OUTPUT / "characters.json").write_text(json.dumps(data["characters"], ensure_ascii=False, indent=2), encoding="utf-8")
    print("Storyboard and script saved.")


def main():
    print(f"Topic: {TOPIC}")
    storyboard = generate_storyboard()
    save_outputs(storyboard)
    print(f"Completed: {storyboard['title']} ({len(storyboard['scenes'])} scenes)")


if __name__ == "__main__":
    main()
