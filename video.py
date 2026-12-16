
from pathlib import Path
from moviepy import VideoFileClip, AudioFileClip

OUTPUT = Path("output")

def create_video():
    animation_path = OUTPUT / "videos" / "scene_1.mp4"
    audio_path = OUTPUT / "voice.mp3"
    final_path = OUTPUT / "final_video.mp4"

    if not animation_path.exists():
        raise FileNotFoundError("3D animation not found")

    if not audio_path.exists():
        raise FileNotFoundError("Persian narration not found")

    video = VideoFileClip(str(animation_path))
    audio = AudioFileClip(str(audio_path))

    # Match animation duration to narration
    if video.duration < audio.duration:
        raise ValueError(
            "Animation is shorter than narration. "
            "More animated scenes are required."
        )

    video = video.subclipped(0, audio.duration)
    video = video.with_audio(audio)

    video.write_videofile(
        str(final_path),
        fps=24,
        codec="libx264",
        audio_codec="aac",
        preset="ultrafast",
        bitrate="8000k"
    )

    video.close()
    audio.close()

    print("Final video created:", final_path)

if __name__ == "__main__":
    create_video()
