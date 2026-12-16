
import asyncio
from pathlib import Path
import edge_tts

VOICE = "fa-IR-FaridNeural"
RATE = "-8%"
VOLUME = "+0%"
PITCH = "-2Hz"

async def create_voice():
    script_path = Path("output/script.txt")
    output_path = Path("output/voice.mp3")

    if not script_path.exists():
        raise FileNotFoundError("script.txt not found")

    text = script_path.read_text(encoding="utf-8").strip()

    if not text:
        raise ValueError("Script is empty")

    communicate = edge_tts.Communicate(
        text,
        VOICE,
        rate=RATE,
        volume=VOLUME,
        pitch=PITCH
    )

    await communicate.save(str(output_path))

    print("FaridNeural Persian narration generated!")
    print("Output:", output_path)

if __name__ == "__main__":
    asyncio.run(create_voice())
