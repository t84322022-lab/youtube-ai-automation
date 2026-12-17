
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


def get_scene_index():
    args = sys.argv
    if "--" in args:
        return int(args[args.index("--") + 1])
    return 1


def load_storyboard(index):
    path = OUTPUT / "storyboard.json"

    if not path.exists():
        raise FileNotFoundError("storyboard.json not found")

    data = json.loads(path.read_text(encoding="utf-8"))
    scenes = data.get("scenes", [])

    if index < 1 or index > len(scenes):
        raise ValueError(f"Invalid scene index: {index}")

    return scenes[index - 1]


def material(name, color, metallic=0.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True

    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = 0.35

    if emission > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emission

    return mat


def create_sphere(name, location, radius, mat, segments=32, rings=20):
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


def create_ring(name, location, major_radius, minor_radius, mat):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=64,
        minor_segments=12,
        location=location,
        major_radius=major_radius,
        minor_radius=minor_radius
    )

    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


def animate_rotation(obj, start, end, frame_start, frame_end):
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


def create_stars(count=100):
    star_mat = material(
        "StarMaterial",
        (0.65, 0.8, 1.0),
        emission=2.0
    )

    random.seed(17)

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=6,
        ring_count=4,
        radius=1
    )

    base = bpy.context.object
    base_mesh = base.data

    base_vertices = [
        vertex.co.copy()
        for vertex in base_mesh.vertices
    ]

    base_faces = [
        list(polygon.vertices)
        for polygon in base_mesh.polygons
    ]

    vertices = []
    faces = []

    for i in range(count):
        x = random.uniform(-18, 18)
        y = random.uniform(3, 24)
        z = random.uniform(-10, 10)

        radius = random.uniform(0.012, 0.035)
        offset = len(vertices)

        for vertex in base_vertices:
            vertices.append((
                x + vertex.x * radius,
                y + vertex.y * radius,
                z + vertex.z * radius
            ))

        for face in base_faces:
            faces.append([
                index + offset
                for index in face
            ])

    mesh = bpy.data.meshes.new("StarFieldMesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(star_mat)
    mesh.update()

    stars = bpy.data.objects.new("StarField", mesh)
    bpy.context.collection.objects.link(stars)

    bpy.data.objects.remove(base, do_unlink=True)
    bpy.data.meshes.remove(base_mesh)


def setup_world():
    world = bpy.data.worlds.new("DeepSpace")
    bpy.context.scene.world = world
    world.use_nodes = True

    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (
        0.001, 0.003, 0.015, 1
    )
    background.inputs["Strength"].default_value = 0.15


def setup_camera(frame_end):
    bpy.ops.object.camera_add(
        location=(0, -13, 4)
    )

    camera = bpy.context.object
    camera.name = "DocumentaryCamera"

    target = Vector((0, 0, 0))
    direction = target - camera.location

    camera.rotation_euler = direction.to_track_quat(
        "-Z", "Y"
    ).to_euler()

    camera.data.lens = 45
    bpy.context.scene.camera = camera

    camera.location = (0, -15, 5)
    camera.keyframe_insert(
        data_path="location",
        frame=1
    )

    camera.location = (0, -10, 3)
    camera.keyframe_insert(
        data_path="location",
        frame=frame_end
    )

    return camera


def setup_lighting():
    bpy.ops.object.light_add(
        type="AREA",
        location=(0, -7, 7)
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


def black_hole_scene(frame_end):
    black = material(
        "BlackHole",
        (0.001, 0.001, 0.002),
        metallic=0.2
    )

    orange = material(
        "AccretionDisk",
        (1.0, 0.16, 0.015),
        emission=2.5
    )

    gold = material(
        "InnerDisk",
        (1.0, 0.65, 0.08),
        emission=3.0
    )

    create_sphere(
        "BlackHole",
        (0, 0, 0),
        1.5,
        black
    )

    disk = create_ring(
        "AccretionDisk",
        (0, 0, 0),
        3.0,
        0.22,
        orange
    )

    disk.rotation_euler.x = math.radians(72)

    inner = create_ring(
        "InnerDisk",
        (0, 0, 0),
        2.2,
        0.12,
        gold
    )

    inner.rotation_euler.x = math.radians(72)

    animate_rotation(
        disk, 0, math.tau, 1, frame_end
    )

    animate_rotation(
        inner, 0, -math.tau, 1, frame_end
    )


def star_scene(frame_end):
    blue = material(
        "StarBlue",
        (0.08, 0.35, 1.0),
        emission=1.5
    )

    white = material(
        "StarWhite",
        (1.0, 0.8, 0.5),
        emission=2.0
    )

    star = create_sphere(
        "MassiveStar",
        (0, 0, 0),
        2.0,
        blue
    )

    create_sphere(
        "CompanionStar",
        (4, 0, 0),
        0.65,
        white
    )

    star.scale = (1, 1, 1)
    star.keyframe_insert(
        data_path="scale",
        frame=1
    )

    star.scale = (1.12, 1.12, 1.12)
    star.keyframe_insert(
        data_path="scale",
        frame=frame_end
    )


def collapse_scene(frame_end):
    red = material(
        "CollapsingStar",
        (1.0, 0.12, 0.015),
        emission=1.5
    )

    core = create_sphere(
        "CollapsingCore",
        (0, 0, 0),
        2.0,
        red
    )

    core.scale = (1, 1, 1)
    core.keyframe_insert(
        data_path="scale",
        frame=1
    )

    core.scale = (0.3, 0.3, 0.3)
    core.keyframe_insert(
        data_path="scale",
        frame=frame_end
    )


def supernova_scene(frame_end):
    orange = material(
        "SupernovaOrange",
        (1.0, 0.2, 0.015),
        emission=3.0
    )

    white = material(
        "SupernovaWhite",
        (1.0, 0.85, 0.55),
        emission=4.0
    )

    create_sphere(
        "ExplosionCore",
        (0, 0, 0),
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
            f"Ejecta_{i}",
            direction * 0.8,
            0.12,
            orange,
            segments=12,
            rings=8
        )

        obj.location = direction * 0.8
        obj.keyframe_insert(
            data_path="location",
            frame=1
        )

        obj.location = direction * random.uniform(3, 6)
        obj.keyframe_insert(
            data_path="location",
            frame=frame_end
        )


def disk_scene(frame_end):
    blue = material(
        "GasBlue",
        (0.08, 0.3, 0.9),
        emission=1.0
    )

    orange = material(
        "GasOrange",
        (1.0, 0.3, 0.04),
        emission=1.8
    )

    create_sphere(
        "CentralObject",
        (0, 0, 0),
        1.0,
        blue
    )

    disk = create_ring(
        "GasDisk",
        (0, 0, 0),
        2.6,
        0.3,
        orange
    )

    disk.rotation_euler.x = math.radians(65)

    animate_rotation(
        disk, 0, math.tau, 1, frame_end
    )


def choose_scene(scene_data, frame_end):
    text = (
        scene_data.get("title", "") + " " +
        scene_data.get("visual_description", "") + " " +
        " ".join(scene_data.get("objects", [])) + " " +
        " ".join(scene_data.get("actions", []))
    ).lower()

    if any(word in text for word in [
        "supernova", "انفجار ابرنواختری", "ابرنواختر"
    ]):
        supernova_scene(frame_end)

    elif any(word in text for word in [
        "collapse", "فروپاشی", "رمبش"
    ]):
        collapse_scene(frame_end)

    elif any(word in text for word in [
        "black hole", "سیاه‌چاله", "سیاه چاله"
    ]):
        black_hole_scene(frame_end)

    elif any(word in text for word in [
        "disk", "قرص برافزایشی", "قرص گازی"
    ]):
        disk_scene(frame_end)

    else:
        star_scene(frame_end)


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
        "scale=1920:1080:flags=lanczos,fps=24",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "ultrafast",
        "-movflags", "+faststart",
        str(output_path)
    ]

    print("Encoding Full HD MP4 video...")

    subprocess.run(
        command,
        check=True
    )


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

    duration = max(8, min(duration, 45))

    frame_end = duration * RENDER_FPS

    setup_camera(frame_end)
    setup_lighting()
    create_stars()

    choose_scene(scene_data, frame_end)

    scene = bpy.context.scene

    scene.render.engine = "BLENDER_EEVEE"

    scene.render.resolution_x = RENDER_WIDTH
    scene.render.resolution_y = RENDER_HEIGHT
    scene.render.resolution_percentage = 100

    scene.render.fps = RENDER_FPS

    scene.frame_start = 1
    scene.frame_end = frame_end

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    scene.render.filepath = str(
        frame_path / "frame_"
    )

    scene.render.use_file_extension = True

    # تنظیم کیفیت و کاهش هزینه پردازش
    scene.render.resolution_percentage = 100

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
        f"Frames: {frame_end} | "
        f"Resolution: {RENDER_WIDTH}x{RENDER_HEIGHT} | "
        f"FPS: {RENDER_FPS}"
    )

    bpy.ops.render.render(animation=True)

    print("PNG frames rendered.")

    encode_video(
        frame_path,
        output_path
    )

    shutil.rmtree(frame_path)

    print("Rendered:", output_path)


if __name__ == "__main__":
    index = get_scene_index()
    render_scene(index)
