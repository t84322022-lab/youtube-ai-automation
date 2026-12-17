
import asyncio
import json
import re
from pathlib import Path

import edge_tts
from moviepy import AudioFileClip, concatenate_audioclips

OUTPUT = Path("output")
AUDIO_DIR = OUTPUT / "audio"
DIALOGUE_DIR = AUDIO_DIR / "dialogue"

VOICES = {
    "arad": {
        "voice": "fa-IR-FaridNeural",
        "rate": "+5%",
        "pitch": "+2Hz",
        "volume": "+0%"
    },
    "doctor_rad": {
        "voice": "fa-IR-FaridNeural",
        "rate": "-12%",
        "pitch": "-8Hz",
        "volume": "+0%"
    }
}

PAUSE_BETWEEN_LINES_MS = 450


def clean_text(text):
    text = str(text or "").strip()
    text = re.sub(r"\s+", " ", text)
    return text


async def generate_dialogue(text, speaker, output_path):
    settings = VOICES.get(speaker)

    if settings is None:
        raise ValueError(f"Unknown speaker: {speaker}")

    communicate = edge_tts.Communicate(
        text=text,
        voice=settings["voice"],
        rate=settings["rate"],
        pitch=settings["pitch"],
        volume=settings["volume"]
    )

    await communicate.save(str(output_path))


async def generate_scene_voice(scene, index):
    dialogue = scene.get("dialogue", [])

    if not dialogue:
        narration = clean_text(scene.get("narration", ""))

        if not narration:
            raise ValueError(f"Scene {index} has no dialogue or narration")

        output_path = AUDIO_DIR / f"scene_{index}.mp3"

        await generate_dialogue(
            narration,
            "doctor_rad",
            output_path
        )

        print(f"Scene {index} voice generated.")
        return

    clips = []

    try:
        for line_number, line in enumerate(dialogue, start=1):
            speaker = line.get("speaker", "")
            text = clean_text(line.get("text", ""))

            if not text:
                continue

            if speaker not in VOICES:
                raise ValueError(
                    f"Unknown speaker '{speaker}' "
                    f"in scene {index}, line {line_number}"
                )

            dialogue_path = (
                DIALOGUE_DIR /
                f"scene_{index}_line_{line_number}_{speaker}.mp3"
            )

            await generate_dialogue(
                text,
                speaker,
                dialogue_path
            )

            clip = AudioFileClip(str(dialogue_path))
            clips.append(clip)

            print(
                f"Scene {index}, line {line_number}: "
                f"{speaker}"
            )

        if not clips:
            raise ValueError(f"Scene {index} contains no usable dialogue")

        combined = concatenate_audioclips(clips)

        scene_path = AUDIO_DIR / f"scene_{index}.mp3"

        combined.write_audiofile(
            str(scene_path),
            fps=44100,
            codec="libmp3lame",
            bitrate="192k",
            logger=None
        )

        combined.close()

        print(f"Scene {index} audio created: {scene_path}")

    finally:
        for clip in clips:
            clip.close()


async def generate_all_voices():
    storyboard_path = OUTPUT / "storyboard.json"

    if not storyboard_path.exists():
        raise FileNotFoundError("output/storyboard.json not found")

    storyboard = json.loads(
        storyboard_path.read_text(encoding="utf-8")
    )

    scenes = storyboard.get("scenes", [])

    if not scenes:
        raise ValueError("No scenes found in storyboard")

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    DIALOGUE_DIR.mkdir(parents=True, exist_ok=True)

    for index, scene in enumerate(scenes, start=1):
        await generate_scene_voice(scene, index)


def combine_voices():
    audio_files = sorted(
        AUDIO_DIR.glob("scene_*.mp3"),
        key=lambda path: int(
            re.search(r"scene_(\d+)", path.name).group(1)
        )
    )

    if not audio_files:
        raise FileNotFoundError("No scene audio files found")

    clips = []

    try:
        for path in audio_files:
            clips.append(AudioFileClip(str(path)))

        combined = concatenate_audioclips(clips)

        final_path = OUTPUT / "voice.mp3"

        combined.write_audiofile(
            str(final_path),
            fps=44100,
            codec="libmp3lame",
            bitrate="192k",
            logger=None
        )

        combined.close()

        print(f"Complete voice track created: {final_path}")

    finally:
        for clip in clips:
            clip.close()


def main():
    asyncio.run(generate_all_voices())
    combine_voices()


if __name__ == "__main__":
    main()
