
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

FINAL_WIDTH = 1920
FINAL_HEIGHT = 1080
FINAL_FPS = 24

VIDEO_BITRATE = "12000k"
AUDIO_BITRATE = "192k"


def prepare_scene(index):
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

    print(f"Loading scene {index}...")

    video = VideoFileClip(str(video_path))
    audio = AudioFileClip(str(audio_path))

    try:
        if video.duration <= 0 or audio.duration <= 0:
            raise ValueError(
                f"Invalid duration in scene {index}"
            )

        # Match video duration to narration.
        if video.duration < audio.duration:
            video = video.with_effects([
                vfx.Loop(duration=audio.duration)
            ])

        video = video.subclipped(
            0,
            audio.duration
        )

        # Resize while preserving aspect ratio.
        video = video.resized(
            height=FINAL_HEIGHT
        )

        if video.w < FINAL_WIDTH:
            video = video.resized(
                width=FINAL_WIDTH
            )

        # Center crop to 16:9 Full HD.
        video = video.cropped(
            x_center=video.w / 2,
            y_center=video.h / 2,
            width=FINAL_WIDTH,
            height=FINAL_HEIGHT
        )

        # Set final frame rate.
        video = video.with_fps(FINAL_FPS)

        # Attach scene narration.
        video = video.with_audio(audio)

        print(
            f"Scene {index} ready | "
            f"Video: {video.duration:.2f}s | "
            f"Audio: {audio.duration:.2f}s"
        )

        return video, audio

    except Exception:
        video.close()
        audio.close()
        raise


def create_video():
    scene_clips = []
    audio_clips = []

    OUTPUT.mkdir(
        parents=True,
        exist_ok=True
    )

    try:
        for index in range(1, 7):
            video, audio = prepare_scene(index)

            scene_clips.append(video)
            audio_clips.append(audio)

        print("Combining all scenes...")

        final_video = concatenate_videoclips(
            scene_clips,
            method="compose"
        )

        output_path = OUTPUT / "final_video.mp4"

        print("Rendering final documentary...")

        final_video.write_videofile(
            str(output_path),
            fps=FINAL_FPS,
            codec="libx264",
            audio_codec="aac",
            audio_bitrate=AUDIO_BITRATE,
            preset="medium",
            bitrate=VIDEO_BITRATE,
            threads=4,
            ffmpeg_params=[
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart"
            ],
            logger="bar"
        )

        final_video.close()

        print(
            "Final documentary created:",
            output_path
        )

    finally:
        for clip in scene_clips:
            try:
                clip.close()
            except Exception:
                pass

        for audio in audio_clips:
            try:
                audio.close()
            except Exception:
                pass


if __name__ == "__main__":
    create_video()
