
import bpy
import json
import math
import random
import sys
import shutil
import subprocess

from pathlib import Path
from mathutils import Vector

OUTPUT = Path("output")
VIDEO_DIR = OUTPUT / "videos"
FRAME_DIR = OUTPUT / "frames"

RENDER_FPS = 12
FINAL_FPS = 24
RENDER_WIDTH = 960
RENDER_HEIGHT = 540

SCENE_GAP = 15
MIN_BEAT_DURATION = 3


# --------------------------------------------------
# ARGUMENTS AND STORYBOARD
# --------------------------------------------------

def get_scene_index():
    args = sys.argv

    if "--" in args:
        return int(args[args.index("--") + 1])

    return 1


def load_storyboard(index):
    path = OUTPUT / "storyboard.json"

    if not path.exists():
        raise FileNotFoundError("storyboard.json not found")

    data = json.loads(
        path.read_text(encoding="utf-8")
    )

    scenes = data.get("scenes", [])

    if index < 1 or index > len(scenes):
        raise ValueError(f"Invalid scene index: {index}")

    return scenes[index - 1]


def clean_text(value):
    if isinstance(value, list):
        return " ".join(
            str(item) for item in value
        )

    if isinstance(value, dict):
        return " ".join(
            str(item) for item in value.values()
        )

    return str(value or "")


def get_visual_beats(scene_data):
    beats = scene_data.get("visual_beats", [])

    if not isinstance(beats, list) or not beats:
        beats = [{
            "description": scene_data.get(
                "visual_description", ""
            ),
            "objects": scene_data.get("objects", []),
            "movement": scene_data.get("actions", []),
            "camera": "slow cinematic movement",
            "duration": scene_data.get("duration", 20)
        }]

    dialogue = scene_data.get("dialogue", [])

    if isinstance(dialogue, list):
        for i, line in enumerate(dialogue):
            if i < len(beats) and isinstance(line, dict):
                action = clean_text(
                    line.get("visual_action", "")
                )

                if action:
                    beats[i]["description"] = (
                        clean_text(beats[i].get("description", ""))
                        + " "
                        + action
                    )

    valid_beats = []

    for beat in beats:
        if isinstance(beat, dict):
            valid_beats.append(beat)

    return valid_beats or [{
        "description": "A star in deep space",
        "duration": scene_data.get("duration", 20)
    }]


def beat_text(beat):
    parts = [
        clean_text(beat.get("description", "")),
        clean_text(beat.get("objects", [])),
        clean_text(beat.get("movement", "")),
        clean_text(beat.get("camera", ""))
    ]

    return " ".join(parts).lower()


def get_beat_durations(beats, total_duration):
    requested = []

    for beat in beats:
        try:
            value = float(
                beat.get("duration", 0)
            )
        except (TypeError, ValueError):
            value = 0

        requested.append(max(0, value))

    if sum(requested) <= 0:
        requested = [1] * len(beats)

    total_requested = sum(requested)

    durations = [
        total_duration * value / total_requested
        for value in requested
    ]

    return durations


# --------------------------------------------------
# MATERIALS
# --------------------------------------------------

def material(name, color, metallic=0.0, emission=0.0):
    mat = bpy.data.materials.new(name)

    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True

    bsdf = mat.node_tree.nodes.get("Principled BSDF")

    if bsdf:
        bsdf.inputs["Base Color"].default_value = (
            *color, 1
        )

        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = 0.35

        if emission > 0:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs[
                    "Emission Color"
                ].default_value = (*color, 1)

            elif "Emission" in bsdf.inputs:
                bsdf.inputs[
                    "Emission"
                ].default_value = (*color, 1)

            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs[
                    "Emission Strength"
                ].default_value = emission

    return mat


# --------------------------------------------------
# OBJECT CREATION
# --------------------------------------------------

def create_sphere(
    name,
    location,
    radius,
    mat,
    segments=32,
    rings=20
):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments,
        ring_count=rings,
        radius=radius,
        location=location
    )

    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


def create_ring(
    name,
    location,
    major_radius,
    minor_radius,
    mat,
    rotation=(0, 0, 0)
):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=48,
        minor_segments=10,
        location=location,
        major_radius=major_radius,
        minor_radius=minor_radius
    )

    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = rotation
    obj.data.materials.append(mat)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


def animate_rotation(
    obj,
    start,
    end,
    frame_start,
    frame_end
):
    obj.rotation_euler.z = start

    obj.keyframe_insert(
        data_path="rotation_euler",
        frame=frame_start
    )

    obj.rotation_euler.z = end

    obj.keyframe_insert(
        data_path="rotation_euler",
        frame=frame_end
    )


def animate_appearance(
    obj,
    frame_start,
    frame_end,
    final_scale=1.0
):
    obj.scale = (0.001, 0.001, 0.001)

    obj.keyframe_insert(
        data_path="scale",
        frame=frame_start
    )

    appear_frame = min(
        frame_start + 8,
        frame_end
    )

    obj.scale = (
        final_scale,
        final_scale,
        final_scale
    )

    obj.keyframe_insert(
        data_path="scale",
        frame=appear_frame
    )


def animate_location(
    obj,
    start_location,
    end_location,
    frame_start,
    frame_end
):
    obj.location = start_location

    obj.keyframe_insert(
        data_path="location",
        frame=frame_start
    )

    obj.location = end_location

    obj.keyframe_insert(
        data_path="location",
        frame=frame_end
    )


# --------------------------------------------------
# ENVIRONMENT
# --------------------------------------------------

def setup_world():
    world = bpy.data.worlds.new("DeepSpace")

    bpy.context.scene.world = world
    world.use_nodes = True

    background = world.node_tree.nodes.get(
        "Background"
    )

    background.inputs["Color"].default_value = (
        0.001,
        0.003,
        0.015,
        1
    )

    background.inputs["Strength"].default_value = 0.15


def create_stars(count=220, max_x=50):
    star_mat = material(
        "StarMaterial",
        (0.65, 0.8, 1.0),
        emission=2.0
    )

    random.seed(17)

    vertices = []
    faces = []

    for i in range(count):
        x = random.uniform(-20, max_x)
        y = random.uniform(12, 25)
        z = random.uniform(-10, 12)

        radius = random.uniform(0.015, 0.04)

        vertices.extend([
            (x - radius, y, z),
            (x + radius, y, z),
            (x, y, z - radius),
            (x, y, z + radius)
        ])

        base = i * 4

        faces.append((
            base,
            base + 1,
            base + 3,
            base + 2
        ))

    mesh = bpy.data.meshes.new("StarFieldMesh")

    mesh.from_pydata(
        vertices,
        [],
        faces
    )

    mesh.materials.append(star_mat)
    mesh.update()

    stars = bpy.data.objects.new(
        "StarField",
        mesh
    )

    bpy.context.collection.objects.link(stars)


def setup_lighting(center_x):
    bpy.ops.object.light_add(
        type="AREA",
        location=(center_x, -7, 7)
    )

    light = bpy.context.object
    light.data.energy = 1800
    light.data.shape = "DISK"
    light.data.size = 8

    light.rotation_euler = (
        math.radians(25),
        0,
        0
    )


# --------------------------------------------------
# CAMERA
# --------------------------------------------------

def setup_camera(beats, durations):
    bpy.ops.object.camera_add(
        location=(0, -15, 5)
    )

    camera = bpy.context.object
    camera.name = "DocumentaryCamera"

    camera.data.lens = 45

    bpy.context.scene.camera = camera

    current_frame = 1

    for i, duration in enumerate(durations):
        center_x = i * SCENE_GAP

        target = Vector((
            center_x,
            0,
            0
        ))

        camera_location = Vector((
            center_x,
            -15,
            5
        ))

        direction = target - camera_location

        rotation = direction.to_track_quat(
            "-Z",
            "Y"
        ).to_euler()

        camera.location = camera_location
        camera.rotation_euler = rotation

        camera.keyframe_insert(
            data_path="location",
            frame=current_frame
        )

        camera.keyframe_insert(
            data_path="rotation_euler",
            frame=current_frame
        )

        current_frame += max(
            1,
            int(duration * RENDER_FPS)
        )

    return camera


# --------------------------------------------------
# ANIMATION TYPES
# --------------------------------------------------

def black_hole_scene(
    center_x,
    frame_start,
    frame_end,
    suffix
):
    black = material(
        f"BlackHole_{suffix}",
        (0.001, 0.001, 0.002),
        metallic=0.2
    )

    orange = material(
        f"AccretionDisk_{suffix}",
        (1.0, 0.16, 0.015),
        emission=2.5
    )

    gold = material(
        f"InnerDisk_{suffix}",
        (1.0, 0.65, 0.08),
        emission=3.0
    )

    core = create_sphere(
        f"BlackHole_{suffix}",
        (center_x, 0, 0),
        1.5,
        black
    )

    disk = create_ring(
        f"AccretionDisk_{suffix}",
        (center_x, 0, 0),
        3.0,
        0.22,
        orange,
        rotation=(math.radians(72), 0, 0)
    )

    inner = create_ring(
        f"InnerDisk_{suffix}",
        (center_x, 0, 0),
        2.2,
        0.12,
        gold,
        rotation=(math.radians(72), 0, 0)
    )

    for obj in [core, disk, inner]:
        animate_appearance(
            obj,
            frame_start,
            frame_end
        )

    animate_rotation(
        disk,
        0,
        math.tau,
        frame_start,
        frame_end
    )

    animate_rotation(
        inner,
        0,
        -math.tau,
        frame_start,
        frame_end
    )


def star_scene(
    center_x,
    frame_start,
    frame_end,
    suffix
):
    blue = material(
        f"StarBlue_{suffix}",
        (0.08, 0.35, 1.0),
        emission=1.8
    )

    white = material(
        f"StarWhite_{suffix}",
        (1.0, 0.8, 0.5),
        emission=2.5
    )

    star = create_sphere(
        f"MassiveStar_{suffix}",
        (center_x, 0, 0),
        2.0,
        blue
    )

    companion = create_sphere(
        f"CompanionStar_{suffix}",
        (center_x + 4, 0, 0),
        0.65,
        white
    )

    animate_appearance(
        star,
        frame_start,
        frame_end
    )

    animate_appearance(
        companion,
        frame_start,
        frame_end
    )

    star.scale = (1, 1, 1)

    star.keyframe_insert(
        data_path="scale",
        frame=frame_start + 8
    )

    star.scale = (1.12, 1.12, 1.12)

    star.keyframe_insert(
        data_path="scale",
        frame=frame_end
    )


def collapse_scene(
    center_x,
    frame_start,
    frame_end,
    suffix
):
    red = material(
        f"CollapsingStar_{suffix}",
        (1.0, 0.12, 0.015),
        emission=1.8
    )

    core = create_sphere(
        f"CollapsingCore_{suffix}",
        (center_x, 0, 0),
        2.0,
        red
    )

    animate_appearance(
        core,
        frame_start,
        frame_start + 10
    )

    core.scale = (1, 1, 1)

    core.keyframe_insert(
        data_path="scale",
        frame=frame_start + 10
    )

    core.scale = (0.3, 0.3, 0.3)

    core.keyframe_insert(
        data_path="scale",
        frame=frame_end
    )

    glow = create_sphere(
        f"CollapseGlow_{suffix}",
        (center_x, 0, 0),
        2.3,
        red
    )

    animate_appearance(
        glow,
        frame_start,
        frame_end,
        final_scale=1.0
    )


def supernova_scene(
    center_x,
    frame_start,
    frame_end,
    suffix
):
    orange = material(
        f"SupernovaOrange_{suffix}",
        (1.0, 0.2, 0.015),
        emission=3.0
    )

    white = material(
        f"SupernovaWhite_{suffix}",
        (1.0, 0.85, 0.55),
        emission=4.0
    )

    create_sphere(
        f"ExplosionCore_{suffix}",
        (center_x, 0, 0),
        0.7,
        white
    )

    random.seed(17)

    for i in range(24):
        angle = math.tau * i / 24

        direction = Vector((
            math.cos(angle),
            0,
            math.sin(angle)
        ))

        obj = create_sphere(
            f"Ejecta_{suffix}_{i}",
            (
                center_x + direction.x * 0.8,
                direction.y * 0.8,
                direction.z * 0.8
            ),
            0.12,
            orange,
            segments=12,
            rings=8
        )

        start = Vector((
            center_x + direction.x * 0.8,
            direction.y * 0.8,
            direction.z * 0.8
        ))

        end = Vector((
            center_x + direction.x * random.uniform(3, 6),
            direction.y * random.uniform(3, 6),
            direction.z * random.uniform(3, 6)
        ))

        animate_location(
            obj,
            start,
            end,
            frame_start,
            frame_end
        )

        animate_appearance(
            obj,
            frame_start,
            frame_end
        )


def disk_scene(
    center_x,
    frame_start,
    frame_end,
    suffix
):
    blue = material(
        f"GasBlue_{suffix}",
        (0.08, 0.3, 0.9),
        emission=1.2
    )

    orange = material(
        f"GasOrange_{suffix}",
        (1.0, 0.3, 0.04),
        emission=2.0
    )

    create_sphere(
        f"CentralObject_{suffix}",
        (center_x, 0, 0),
        1.0,
        blue
    )

    disk = create_ring(
        f"GasDisk_{suffix}",
        (center_x, 0, 0),
        2.6,
        0.3,
        orange,
        rotation=(math.radians(65), 0, 0)
    )

    animate_appearance(
        disk,
        frame_start,
        frame_end
    )

    animate_rotation(
        disk,
        0,
        math.tau,
        frame_start,
        frame_end
    )


def planet_scene(
    center_x,
    frame_start,
    frame_end,
    suffix
):
    planet_mat = material(
        f"PlanetMaterial_{suffix}",
        (0.05, 0.35, 0.8),
        metallic=0.15
    )

    atmosphere_mat = material(
        f"Atmosphere_{suffix}",
        (0.1, 0.5, 1.0),
        emission=0.8
    )

    planet = create_sphere(
        f"Planet_{suffix}",
        (center_x, 0, 0),
        2.0,
        planet_mat
    )

    atmosphere = create_ring(
        f"PlanetAtmosphere_{suffix}",
        (center_x, 0, 0),
        2.1,
        0.04,
        atmosphere_mat
    )

    atmosphere.rotation_euler.x = math.radians(72)

    moon_mat = material(
        f"MoonMaterial_{suffix}",
        (0.7, 0.7, 0.75),
        metallic=0.1
    )

    moon = create_sphere(
        f"Moon_{suffix}",
        (center_x + 3.5, 0, 0),
        0.4,
        moon_mat
    )

    animate_appearance(
        planet,
        frame_start,
        frame_end
    )

    animate_appearance(
        atmosphere,
        frame_start,
        frame_end
    )

    animate_appearance(
        moon,
        frame_start,
        frame_end
    )

    animate_rotation(
        planet,
        0,
        math.tau,
        frame_start,
        frame_end
    )

    moon.location = (center_x + 3.5, 0, 0)

    moon.keyframe_insert(
        data_path="location",
        frame=frame_start
    )

    moon.location = (center_x - 3.5, 0, 0)

    moon.keyframe_insert(
        data_path="location",
        frame=frame_end
    )


def solar_system_scene(
    center_x,
    frame_start,
    frame_end,
    suffix
):
    sun_mat = material(
        f"Sun_{suffix}",
        (1.0, 0.55, 0.05),
        emission=3.0
    )

    planet_mat = material(
        f"OrbitPlanet_{suffix}",
        (0.1, 0.4, 1.0),
        emission=0.6
    )

    sun = create_sphere(
        f"SolarSystemSun_{suffix}",
        (center_x, 0, 0),
        1.2,
        sun_mat
    )

    animate_appearance(
        sun,
        frame_start,
        frame_end
    )

    for i, radius in enumerate([2.3, 3.5, 4.8]):
        ring = create_ring(
            f"Orbit_{suffix}_{i}",
            (center_x, 0, 0),
            radius,
            0.015,
            planet_mat
        )

        ring.rotation_euler.x = math.radians(72)

        planet = create_sphere(
            f"OrbitPlanet_{suffix}_{i}",
            (center_x + radius, 0, 0),
            0.22 + i * 0.08,
            planet_mat
        )

        animate_appearance(
            ring,
            frame_start,
            frame_end
        )

        animate_appearance(
            planet,
            frame_start,
            frame_end
        )

        animate_rotation(
            planet,
            0,
            math.tau,
            frame_start,
            frame_end
        )


def galaxy_scene(
    center_x,
    frame_start,
    frame_end,
    suffix
):
    core_mat = material(
        f"GalaxyCore_{suffix}",
        (1.0, 0.65, 0.3),
        emission=2.5
    )

    arm_mat = material(
        f"GalaxyArm_{suffix}",
        (0.2, 0.5, 1.0),
        emission=1.5
    )

    create_sphere(
        f"GalaxyCore_{suffix}",
        (center_x, 0, 0),
        0.9,
        core_mat
    )

    random.seed(40)

    for arm in range(3):
        for i in range(16):
            t = i / 16

            radius = 0.8 + t * 4.0
            angle = (
                arm * math.tau / 3
                + t * math.tau * 1.3
            )

            x = center_x + math.cos(angle) * radius
            z = math.sin(angle) * radius

            y = random.uniform(-0.25, 0.25)

            star = create_sphere(
                f"GalaxyStar_{suffix}_{arm}_{i}",
                (x, y, z),
                random.uniform(0.04, 0.1),
                arm_mat,
                segments=8,
                rings=6
            )

            animate_appearance(
                star,
                frame_start,
                frame_end
            )

    core = bpy.context.scene.objects.get(
        f"GalaxyCore_{suffix}"
    )

    if core:
        animate_appearance(
            core,
            frame_start,
            frame_end
        )


# --------------------------------------------------
# VISUAL BEAT CLASSIFICATION
# --------------------------------------------------

def choose_visual_type(text):
    text = text.lower()

    if any(word in text for word in [
        "supernova",
        "انفجار ابرنواختری",
        "ابرنواختر"
    ]):
        return "supernova"

    if any(word in text for word in [
        "collapse",
        "فروپاشی",
        "رمبش"
    ]):
        return "collapse"

    if any(word in text for word in [
        "black hole",
        "blackhole",
        "سیاه‌چاله",
        "سیاه چاله"
    ]):
        return "black_hole"

    if any(word in text for word in [
        "accretion disk",
        "قرص برافزایشی",
        "قرص گازی",
        "gas disk"
    ]):
        return "disk"

    if any(word in text for word in [
        "solar system",
        "منظومه شمسی",
        "سیارات منظومه"
    ]):
        return "solar_system"

    if any(word in text for word in [
        "galaxy",
        "کهکشان",
        "milky way",
        "راه شیری"
    ]):
        return "galaxy"

    if any(word in text for word in [
        "planet",
        "سیاره",
        "زمین",
        "مریخ",
        "مشتری",
        "زحل"
    ]):
        return "planet"

    if any(word in text for word in [
        "star",
        "ستاره",
        "خورشید",
        "stellar"
    ]):
        return "star"

    return "star"


def build_visual_beat(
    beat,
    index,
    frame_start,
    frame_end
):
    text = beat_text(beat)

    visual_type = choose_visual_type(text)

    center_x = index * SCENE_GAP

    suffix = f"beat_{index}"

    setup_lighting(center_x)

    print(
        f"Visual beat {index}: {visual_type}"
    )

    if visual_type == "black_hole":
        black_hole_scene(
            center_x,
            frame_start,
            frame_end,
            suffix
        )

    elif visual_type == "supernova":
        supernova_scene(
            center_x,
            frame_start,
            frame_end,
            suffix
        )

    elif visual_type == "collapse":
        collapse_scene(
            center_x,
            frame_start,
            frame_end,
            suffix
        )

    elif visual_type == "disk":
        disk_scene(
            center_x,
            frame_start,
            frame_end,
            suffix
        )

    elif visual_type == "solar_system":
        solar_system_scene(
            center_x,
            frame_start,
            frame_end,
            suffix
        )

    elif visual_type == "galaxy":
        galaxy_scene(
            center_x,
            frame_start,
            frame_end,
            suffix
        )

    elif visual_type == "planet":
        planet_scene(
            center_x,
            frame_start,
            frame_end,
            suffix
        )

    else:
        star_scene(
            center_x,
            frame_start,
            frame_end,
            suffix
        )


# --------------------------------------------------
# VIDEO ENCODING
# --------------------------------------------------

def encode_video(frame_path, output_path):
    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:
        raise RuntimeError(
            "FFmpeg is not installed on this runner."
        )

    command = [
        ffmpeg,
        "-y",
        "-framerate", str(RENDER_FPS),
        "-i", str(frame_path / "frame_%04d.png"),
        "-vf",
        f"scale={RENDER_WIDTH * 2}:{RENDER_HEIGHT * 2}:flags=lanczos,fps={FINAL_FPS}",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "ultrafast",
        "-movflags", "+faststart",
        str(output_path)
    ]

    print("Encoding video...")

    subprocess.run(
        command,
        check=True
    )


# --------------------------------------------------
# RENDER PIPELINE
# --------------------------------------------------

def render_scene(index):
    scene_data = load_storyboard(index)

    VIDEO_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    frame_path = FRAME_DIR / f"scene_{index}"

    if frame_path.exists():
        shutil.rmtree(frame_path)

    frame_path.mkdir(
        parents=True,
        exist_ok=True
    )

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    setup_world()

    duration = int(
        scene_data.get("duration", 20)
    )

    duration = max(
        8,
        min(duration, 45)
    )

    beats = get_visual_beats(scene_data)

    durations = get_beat_durations(
        beats,
        duration
    )

    total_frames = duration * RENDER_FPS

    setup_camera(
        beats,
        durations
    )

    create_stars(
        count=220,
        max_x=max(50, len(beats) * SCENE_GAP + 15)
    )

    current_frame = 1

    for i, beat in enumerate(beats):
        beat_frames = max(
            MIN_BEAT_DURATION * RENDER_FPS,
            int(durations[i] * RENDER_FPS)
        )

        frame_start = current_frame

        frame_end = min(
            total_frames,
            frame_start + beat_frames
        )

        if frame_end <= frame_start:
            frame_end = frame_start + 1

        build_visual_beat(
            beat,
            i,
            frame_start,
            frame_end
        )

        current_frame = frame_end

    scene = bpy.context.scene

    scene.render.engine = "BLENDER_EEVEE"

    scene.render.resolution_x = RENDER_WIDTH
    scene.render.resolution_y = RENDER_HEIGHT
    scene.render.resolution_percentage = 100

    scene.render.fps = RENDER_FPS

    scene.frame_start = 1
    scene.frame_end = total_frames

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    scene.render.filepath = str(
        frame_path / "frame_"
    )

    scene.render.use_file_extension = True

    scene.eevee.taa_render_samples = 8

    output_path = (
        VIDEO_DIR / f"scene_{index}.mp4"
    )

    scene.frame_set(1)

    print(
        f"Rendering scene {index}: "
        f"{scene_data.get('title', '')}"
    )

    print(
        f"Visual beats: {len(beats)} | "
        f"Frames: {total_frames} | "
        f"Resolution: {RENDER_WIDTH}x{RENDER_HEIGHT}"
    )

    bpy.ops.render.render(animation=True)

    print("PNG frames rendered.")

    encode_video(
        frame_path,
        output_path
    )

    shutil.rmtree(frame_path)

    print("Rendered:", output_path)


# --------------------------------------------------
# MAIN
# --------------------------------------------------

if __name__ == "__main__":
    index = get_scene_index()
    render_scene(index)
