
import asyncio
import json
from pathlib import Path
import edge_tts

from moviepy import AudioFileClip, concatenate_audioclips

VOICE = "fa-IR-FaridNeural"

OUTPUT = Path("output")
AUDIO_DIR = OUTPUT / "audio"

async def generate_scene_voice(scene, index):
    text = scene["narration"].strip()

    if not text:
        raise ValueError(f"Scene {index} has empty narration")

    output_path = AUDIO_DIR / f"scene_{index}.mp3"

    communicate = edge_tts.Communicate(
        text=text,
        voice=VOICE,
        rate="-8%",
        volume="+0%",
        pitch="-2Hz"
    )

    await communicate.save(str(output_path))

    print("Voice generated:", output_path)


async def generate_all_voices():
    storyboard_path = OUTPUT / "storyboard.json"

    if not storyboard_path.exists():
        raise FileNotFoundError("storyboard.json not found")

    storyboard = json.loads(
        storyboard_path.read_text(encoding="utf-8")
    )

    scenes = storyboard.get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found in storyboard")

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    for index, scene in enumerate(scenes, start=1):
        await generate_scene_voice(scene, index)


def combine_voices():
    audio_files = sorted(AUDIO_DIR.glob("scene_*.mp3"))

    if not audio_files:
        raise FileNotFoundError("No scene audio files found")

    clips = []

    for path in audio_files:
        clips.append(AudioFileClip(str(path)))

    combined = concatenate_audioclips(clips)

    combined.write_audiofile(
        str(OUTPUT / "voice.mp3"),
        codec="libmp3lame",
        bitrate="192k"
    )

    combined.close()

    for clip in clips:
        clip.close()

    print("Combined narration created.")


def main():
    asyncio.run(generate_all_voices())
    combine_voices()


if __name__ == "__main__":
    main()
