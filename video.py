
from pathlib import Path
from moviepy import (
    AudioFileClip,
    VideoFileClip,
    concatenate_videoclips
)

OUTPUT = Path("output")
VIDEO_DIR = OUTPUT / "videos"

def create_video():
    audio_path = OUTPUT / "voice.mp3"

    if not audio_path.exists():
        raise FileNotFoundError("voice.mp3 not found")

    video_files = sorted(VIDEO_DIR.glob("*.mp4"))

    if not video_files:
        raise FileNotFoundError("No video files found")

    audio = AudioFileClip(str(audio_path))
    clips = []

    segment_duration = audio.duration / len(video_files)

    for path in video_files:
        print("Processing:", path.name)

        clip = VideoFileClip(str(path)).without_audio()

        if clip.duration < segment_duration:
            loops = int(segment_duration / clip.duration) + 1
            clip = concatenate_videoclips([clip] * loops)

        clip = clip.subclipped(0, segment_duration)
        clip = clip.resized(height=720)

        if clip.w < 1280:
            clip = clip.resized(width=1280)

        clip = clip.cropped(
            x_center=clip.w / 2,
            y_center=clip.h / 2,
            width=1280,
            height=720
        )

        clips.append(clip)

    final_video = concatenate_videoclips(clips, method="compose")
    final_video = final_video.with_audio(audio)

    final_video.write_videofile(
        str(OUTPUT / "final_video.mp4"),
        fps=24,
        codec="libx264",
        audio_codec="aac",
        preset="ultrafast"
    )

    final_video.close()
    audio.close()

    for clip in clips:
        clip.close()

if __name__ == "__main__":
    create_video()
