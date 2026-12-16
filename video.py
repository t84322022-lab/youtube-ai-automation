
from pathlib import Path
from moviepy import (
    AudioFileClip,
    VideoFileClip,
    concatenate_videoclips,
    vfx
)

OUTPUT = Path("output")
VIDEO_DIR = OUTPUT / "videos"

def prepare_clip(path, duration):
    clip = VideoFileClip(str(path)).without_audio()

    # Repeat short clips until they fill their assigned duration
    clip = clip.with_effects([
        vfx.Loop(duration=duration)
    ])

    # Fit the video to a 16:9 frame
    if clip.w / clip.h > 16 / 9:
        clip = clip.resized(height=720)
    else:
        clip = clip.resized(width=1280)

    clip = clip.cropped(
        x_center=clip.w / 2,
        y_center=clip.h / 2,
        width=1280,
        height=720
    )

    return clip.with_duration(duration)


def create_video():
    audio_path = OUTPUT / "voice.wav"

    if not audio_path.exists():
        raise FileNotFoundError("voice.wav not found")

    video_files = sorted(VIDEO_DIR.glob("*.mp4"))

    if not video_files:
        raise FileNotFoundError("No NASA videos found")

    print("Found videos:", len(video_files))

    audio = AudioFileClip(str(audio_path))

    segment_duration = audio.duration / len(video_files)

    clips = []

    for path in video_files:
        print("Processing:", path.name)

        clip = prepare_clip(path, segment_duration)
        clips.append(clip)

    final_video = concatenate_videoclips(
        clips,
        method="compose"
    )

    final_video = final_video.with_audio(audio)

    output_path = OUTPUT / "final_video.mp4"

    final_video.write_videofile(
        str(output_path),
        fps=24,
        codec="libx264",
        audio_codec="aac",
        preset="ultrafast"
    )

    final_video.close()
    audio.close()

    for clip in clips:
        clip.close()

    print("Final NASA video created successfully!")


if __name__ == "__main__":
    create_video()
