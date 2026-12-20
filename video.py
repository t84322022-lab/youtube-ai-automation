import json
from pathlib import Path

from moviepy import VideoFileClip, AudioFileClip, concatenate_videoclips, vfx

OUTPUT = Path("output")
VIDEO_DIR = OUTPUT / "videos"
AUDIO_DIR = OUTPUT / "audio"
FINAL_WIDTH = 1920
FINAL_HEIGHT = 1080
FINAL_FPS = 24
VIDEO_BITRATE = "12000k"
AUDIO_BITRATE = "192k"


def load_scene_count():
    storyboard_path = OUTPUT / "storyboard.json"
    if not storyboard_path.exists():
        raise FileNotFoundError("output/storyboard.json not found")
    data = json.loads(storyboard_path.read_text(encoding="utf-8"))
    scenes = data.get("scenes") or []
    if not scenes:
        raise ValueError("Storyboard contains no scenes")
    return len(scenes)


def prepare_scene(index):
    video_path = VIDEO_DIR / f"scene_{index}.mp4"
    audio_path = AUDIO_DIR / f"scene_{index}.mp3"
    if not video_path.is_file():
        raise FileNotFoundError(f"Animation missing: {video_path}")
    if not audio_path.is_file():
        raise FileNotFoundError(f"Narration missing: {audio_path}")

    video = VideoFileClip(str(video_path))
    audio = AudioFileClip(str(audio_path))
    try:
        if video.duration <= 0 or audio.duration <= 0:
            raise ValueError(f"Invalid media duration in scene {index}")

        # Retiming avoids freezing the last frame or looping unrelated visuals.
        speed_factor = video.duration / audio.duration
        if not 0.75 <= speed_factor <= 1.33:
            print(
                f"WARNING scene {index}: animation/audio duration ratio "
                f"requires noticeable retiming ({speed_factor:.2f}x). "
                "The Blender render should be regenerated to match the narration."
            )
        video = video.with_effects([vfx.MultiplySpeed(factor=speed_factor)])
        video = video.subclipped(0, audio.duration)

        # Fit 16:9 without stretching. The generated renders are expected to be 16:9.
        video = video.resized(height=FINAL_HEIGHT)
        if video.w < FINAL_WIDTH:
            video = video.resized(width=FINAL_WIDTH)
        video = video.cropped(
            x_center=video.w / 2,
            y_center=video.h / 2,
            width=FINAL_WIDTH,
            height=FINAL_HEIGHT,
        )
        video = video.with_fps(FINAL_FPS).with_audio(audio)
        print(
            f"Scene {index}: {video.duration:.2f}s video matched to "
            f"{audio.duration:.2f}s narration"
        )
        return video, audio
    except Exception:
        video.close()
        audio.close()
        raise


def create_video():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    scene_clips = []
    audio_clips = []
    final_video = None
    try:
        for index in range(1, load_scene_count() + 1):
            video, audio = prepare_scene(index)
            scene_clips.append(video)
            audio_clips.append(audio)

        final_video = concatenate_videoclips(scene_clips, method="compose")
        output_path = OUTPUT / "final_video.mp4"
        final_video.write_videofile(
            str(output_path),
            fps=FINAL_FPS,
            codec="libx264",
            audio_codec="aac",
            audio_bitrate=AUDIO_BITRATE,
            preset="medium",
            bitrate=VIDEO_BITRATE,
            threads=4,
            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"],
            logger="bar",
        )
        print(f"Final documentary created: {output_path}")
    finally:
        if final_video is not None:
            final_video.close()
        for clip in scene_clips:
            clip.close()
        for clip in audio_clips:
            clip.close()


if __name__ == "__main__":
    create_video()
