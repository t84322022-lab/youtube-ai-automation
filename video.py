
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy import AudioFileClip, ImageClip, concatenate_videoclips

def create_scene(text, index, duration, size=(1280, 720)):
    width, height = size
    image = Image.new("RGB", size, (4, 8, 28))
    draw = ImageDraw.Draw(image)

    # Star field
    import random
    random.seed(index)
    for _ in range(180):
        x = random.randint(0, width)
        y = random.randint(0, height)
        r = random.choice([1, 1, 2])
        draw.ellipse((x-r, y-r, x+r, y+r), fill=(180, 195, 230))

    # Glowing central object
    cx, cy = width // 2, height // 2
    for radius in range(180, 20, -8):
        shade = max(15, 100 - radius // 2)
        draw.ellipse(
            (cx-radius, cy-radius, cx+radius, cy+radius),
            outline=(shade // 2, shade, min(255, shade * 2)),
            width=5
        )

    # Persian scene title
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36
        )
    except OSError:
        font = ImageFont.load_default()

    draw.text((width // 2, height - 90), text[:65],
              fill="white", font=font, anchor="mm", direction="rtl")

    return np.array(image)

def create_video():
    output = Path("output")
    audio_path = output / "voice.wav"
    script_path = output / "script.txt"

    if not audio_path.exists() or not script_path.exists():
        raise FileNotFoundError("script.txt or voice.wav not found")

    audio = AudioFileClip(str(audio_path))
    script = script_path.read_text(encoding="utf-8")
    sentences = [s.strip() for s in script.replace("؟", ".").split(".") if s.strip()]

    if not sentences:
        sentences = ["سفری شگفت‌انگیز به دنیای علم"]

    scenes = []
    scene_duration = audio.duration / len(sentences)

    for i, sentence in enumerate(sentences):
        frame = create_scene(sentence, i, scene_duration)
        clip = ImageClip(frame).with_duration(scene_duration)

        # Slow zoom effect
        clip = clip.resized(lambda t: 1 + 0.04 * t / scene_duration)
        clip = clip.with_position("center")
        scenes.append(clip)

    video = concatenate_videoclips(scenes, method="compose")
    video = video.with_audio(audio)

    video.write_videofile(
        str(output / "final_video.mp4"),
        fps=24,
        codec="libx264",
        audio_codec="aac"
    )

    audio.close()
    print("Animated video generated!")

if __name__ == "__main__":
    create_video()
