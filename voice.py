import asyncio
import json
import re
from pathlib import Path

import edge_tts
import numpy as np
from moviepy import AudioClip, AudioFileClip, concatenate_audioclips

OUTPUT = Path("output")
AUDIO_DIR = OUTPUT / "audio"
DIALOGUE_DIR = AUDIO_DIR / "dialogue"
PAUSE_BETWEEN_LINES_MS = 450
AUDIO_FPS = 44100

# Edge currently offers one native Persian male voice in this configuration.
# Both characters therefore use Farid; rate/pitch distinguish delivery, not identity.
VOICES = {
    "arad": {"voice": "fa-IR-FaridNeural", "rate": "+5%", "pitch": "+2Hz", "volume": "+0%"},
    "doctor_rad": {"voice": "fa-IR-FaridNeural", "rate": "-12%", "pitch": "-8Hz", "volume": "+0%"},
}


def clean_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


async def synthesize(text, speaker, output_path):
    settings = VOICES.get(speaker)
    if settings is None:
        raise ValueError(f"Unknown speaker: {speaker}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    await edge_tts.Communicate(
        text=text,
        voice=settings["voice"],
        rate=settings["rate"],
        pitch=settings["pitch"],
        volume=settings["volume"],
    ).save(str(output_path))


def silence(duration):
    duration = max(0.0, float(duration))
    return AudioClip(
        lambda t: (
            np.zeros(2, dtype=np.float32) if np.isscalar(t)
            else np.zeros((len(t), 2), dtype=np.float32)
        ),
        duration=duration,
        fps=AUDIO_FPS,
    )


async def generate_scene_voice(scene, index):
    lines = scene.get("dialogue") or []
    if not lines:
        text = clean_text(scene.get("narration"))
        if not text:
            raise ValueError(f"Scene {index} has no dialogue or narration")
        path = AUDIO_DIR / f"scene_{index}.mp3"
        await synthesize(text, "doctor_rad", path)
        with AudioFileClip(str(path)) as clip:
            return float(clip.duration)

    clips = []
    owned_clips = []
    try:
        for line_no, line in enumerate(lines, start=1):
            speaker = line.get("speaker")
            text = clean_text(line.get("text"))
            if not text:
                continue
            if speaker not in VOICES:
                raise ValueError(f"Unknown speaker {speaker!r} in scene {index}, line {line_no}")
            path = DIALOGUE_DIR / f"scene_{index}_line_{line_no}_{speaker}.mp3"
            await synthesize(text, speaker, path)
            clip = AudioFileClip(str(path))
            owned_clips.append(clip)
            clips.append(clip)
            if line_no != len(lines):
                gap = silence(PAUSE_BETWEEN_LINES_MS / 1000)
                owned_clips.append(gap)
                clips.append(gap)

        if not clips:
            raise ValueError(f"Scene {index} contains no usable dialogue")

        combined = concatenate_audioclips(clips)
        try:
            output_path = AUDIO_DIR / f"scene_{index}.mp3"
            combined.write_audiofile(
                str(output_path), fps=AUDIO_FPS, codec="libmp3lame",
                bitrate="192k", logger=None,
            )
            return float(combined.duration)
        finally:
            combined.close()
    finally:
        for clip in owned_clips:
            clip.close()


async def generate_all_voices():
    storyboard_path = OUTPUT / "storyboard.json"
    if not storyboard_path.exists():
        raise FileNotFoundError("output/storyboard.json not found")
    storyboard = json.loads(storyboard_path.read_text(encoding="utf-8"))
    scenes = storyboard.get("scenes") or []
    if not scenes:
        raise ValueError("No scenes found in storyboard")

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    DIALOGUE_DIR.mkdir(parents=True, exist_ok=True)
    durations = {}
    for index, scene in enumerate(scenes, start=1):
        durations[str(index)] = await generate_scene_voice(scene, index)
        print(f"Scene {index}: audio {durations[str(index)]:.2f}s")

    (OUTPUT / "audio_durations.json").write_text(
        json.dumps(durations, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return len(scenes)


def combine_voices(scene_count):
    clips = []
    try:
        for index in range(1, scene_count + 1):
            path = AUDIO_DIR / f"scene_{index}.mp3"
            if not path.exists():
                raise FileNotFoundError(f"Missing scene audio: {path}")
            clips.append(AudioFileClip(str(path)))
        combined = concatenate_audioclips(clips)
        try:
            final_path = OUTPUT / "voice.mp3"
            combined.write_audiofile(
                str(final_path), fps=AUDIO_FPS, codec="libmp3lame",
                bitrate="192k", logger=None,
            )
        finally:
            combined.close()
    finally:
        for clip in clips:
            clip.close()
    print("Complete voice track created: output/voice.mp3")


def main():
    scene_count = asyncio.run(generate_all_voices())
    combine_voices(scene_count)


if __name__ == "__main__":
    main()
