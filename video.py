
from pathlib import Path
from moviepy import (
    VideoFileClip,
    AudioFileClip,
    concatenate_videoclips,
    vfx
)

OUTPUT = Path("output")
VIDEO_DIR = OUTPUT / "videos"
AUDIO_DIR = OUTPUT / "audio"

def create_video():
    scene_clips = []

    for index in range(1, 7):
        video_path = VIDEO_DIR / f"scene_{index}.mp4"
        audio_path = AUDIO_DIR / f"scene_{index}.mp3"

        if not video_path.exists():
            raise FileNotFoundError(
                f"Animation missing: {video_path}"
            )

        if not audio_path.exists():
            raise FileNotFoundError(
                f"Narration missing: {audio_path}"
            )

        print(f"Combining scene {index}...")

        video = VideoFileClip(str(video_path))
        audio = AudioFileClip(str(audio_path))

        # Match scene duration to its narration
        if video.duration < audio.duration:
            video = video.with_effects([
                vfx.Loop(duration=audio.duration)
            ])

        video = video.subclipped(0, audio.duration)

        # Fit to Full HD 16:9
        video = video.resized(height=1080)

        if video.w < 1920:
            video = video.resized(width=1920)

        video = video.cropped(
            x_center=video.w / 2,
            y_center=video.h / 2,
            width=1920,
            height=1080
        )

        video = video.with_audio(audio)

        scene_clips.append(video)

    final_video = concatenate_videoclips(
        scene_clips,
        method="compose"
    )

    output_path = OUTPUT / "final_video.mp4"

    final_video.write_videofile(
        str(output_path),
        fps=24,
        codec="libx264",
        audio_codec="aac",
        preset="medium",
        bitrate="12000k"
    )

    final_video.close()

    for clip in scene_clips:
        clip.close()

    print("Final Full HD documentary created:", output_path)


if __name__ == "__main__":
    create_video()
