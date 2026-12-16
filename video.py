
from pathlib import Path
from moviepy import AudioFileClip, ImageClip

def create_video():
    output = Path("output")
    audio_path = output / "voice.wav"
    image_path = output / "background.png"
    video_path = output / "final_video.mp4"

    if not audio_path.exists():
        raise FileNotFoundError("voice.wav not found")

    if not image_path.exists():
        raise FileNotFoundError("background.png not found")

    audio = AudioFileClip(str(audio_path))
    image = ImageClip(str(image_path)).with_duration(audio.duration)

    video = image.with_audio(audio)
    video.write_videofile(
        str(video_path),
        fps=24,
        codec="libx264",
        audio_codec="aac"
    )

    audio.close()
    video.close()
    print("Video generated successfully!")

if __name__ == "__main__":
    create_video()
