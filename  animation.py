
import bpy
import json
import math
import random
import sys
from pathlib import Path
from mathutils import Vector

# --------------------------------
# INPUT
# --------------------------------

args = sys.argv
scene_index = int(args[args.index("--") + 1])

ROOT = Path.cwd()
OUTPUT = ROOT / "output"
VIDEO_DIR = OUTPUT / "videos"

storyboard = json.loads(
    (OUTPUT / "storyboard.json").read_text(encoding="utf-8")
)

scenes = storyboard["scenes"]

if scene_index < 1 or scene_index > len(scenes):
    raise ValueError("Invalid scene number")

scene_data = scenes[scene_index - 1]

SCENE_TITLE = scene_data.get("title", "")
VISUAL_DESCRIPTION = scene_data.get("visual_description", "")
OBJECTS = scene_data.get("objects", [])
ACTIONS = scene_data.get("actions", [])
CAMERA_DESCRIPTION = scene_data.get("camera", "")

VIDEO_DIR.mkdir(parents=True, exist_ok=True)

print("Scene:", SCENE_TITLE)
print("Visual:", VISUAL_DESCRIPTION)
print("Objects:", OBJECTS)
print("Actions:", ACTIONS)
print("Camera:", CAMERA_DESCRIPTION)

# --------------------------------
# RESET
# --------------------------------

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.fps = 24

duration = max(
    8,
    min(int(scene_data.get("duration", 20)), 45)
)

scene.frame_start = 1
scene.frame_end = duration * 24

# --------------------------------
# MATERIALS
# --------------------------------

def make_material(name, color, strength=1):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeEmission")

    shader.inputs["Color"].default_value = (*color, 1)
    shader.inputs["Strength"].default_value = strength

    mat.node_tree.links.new(
        shader.outputs[0],
        output.inputs["Surface"]
    )

    return mat


MAT_BLACK = make_material(
    "Deep Black",
    (0.001, 0.001, 0.003)
)

MAT_ORANGE = make_material(
    "Hot Plasma",
    (1.0, 0.15, 0.015),
    4
)

MAT_GOLD = make_material(
    "Golden Gas",
    (1.0, 0.55, 0.08),
    5
)

MAT_BLUE = make_material(
    "Blue Plasma",
    (0.04, 0.22, 1.0),
    3
)

MAT_WHITE = make_material(
    "Stars",
    (0.7, 0.85, 1.0),
    3
)

MAT_RED = make_material(
    "Supernova",
    (1.0, 0.04, 0.01),
    4
)

MAT_YELLOW = make_material(
    "Star Surface",
    (1.0, 0.72, 0.16),
    3
)

# --------------------------------
# WORLD
# --------------------------------

world = bpy.data.worlds.new("Deep Space")
scene.world = world
world.use_nodes = True

world.node_tree.nodes["Background"].inputs[0].default_value = (
    0.001, 0.002, 0.015, 1
)

world.node_tree.nodes["Background"].inputs[1].default_value = 0.2

# --------------------------------
# CAMERA
# --------------------------------

bpy.ops.object.camera_add(
    location=(0, -11, 4)
)

camera = bpy.context.object
scene.camera = camera

camera.data.lens = 45

def point_camera(target):
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat(
        "-Z", "Y"
    ).to_euler()

point_camera((0, 0, 0))

# --------------------------------
# LIGHTING
# --------------------------------

bpy.ops.object.light_add(
    type="AREA",
    location=(0, -4, 6)
)

light = bpy.context.object
light.data.energy = 1800
light.data.shape = "DISK"
light.data.size = 8

# --------------------------------
# OBJECT HELPERS
# --------------------------------

def create_sphere(name, location, radius, material):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=64,
        ring_count=32,
        radius=radius,
        location=location
    )

    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


def create_ring(name, radius, thickness, material):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=128,
        minor_segments=24,
        major_radius=radius,
        minor_radius=thickness
    )

    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    return obj


# --------------------------------
# STAR FIELD
# --------------------------------

random.seed(100 + scene_index)

for i in range(250):
    location = (
        random.uniform(-15, 15),
        random.uniform(2, 15),
        random.uniform(-8, 8)
    )

    create_sphere(
        "Star",
        location,
        random.uniform(0.008, 0.025),
        MAT_WHITE
    )

# --------------------------------
# BLACK HOLE SCENE
# --------------------------------

def black_hole_scene():
    hole = create_sphere(
        "Black Hole",
        (0, 0, 0),
        1.15,
        MAT_BLACK
    )

    rings = [
        create_ring("Accretion Ring 1", 1.55, 0.18, MAT_GOLD),
        create_ring("Accretion Ring 2", 1.95, 0.12, MAT_ORANGE),
        create_ring("Accretion Ring 3", 2.4, 0.07, MAT_BLUE)
    ]

    for i, ring in enumerate(rings):
        ring.rotation_euler[2] = 0
        ring.keyframe_insert(
            data_path="rotation_euler",
            frame=1
        )

        ring.rotation_euler[2] = math.radians(
            90 if i != 2 else -35
        )

        ring.keyframe_insert(
            data_path="rotation_euler",
            frame=scene.frame_end
        )

    return hole


# --------------------------------
# STAR SCENE
# --------------------------------

def star_scene():
    star = create_sphere(
        "Massive Star",
        (0, 0, 0),
        2.0,
        MAT_YELLOW
    )

    for i in range(3):
        ring = create_ring(
            "Stellar Plasma",
            2.4 + i * 0.25,
            0.06,
            MAT_ORANGE
        )

        ring.rotation_euler[0] = math.radians(15)

    return star


# --------------------------------
# COLLAPSE SCENE
# --------------------------------

def collapse_scene():
    particles = []

    for i in range(36):
        angle = math.tau * i / 36
        radius = random.uniform(2.5, 4.5)

        particle = create_sphere(
            "Collapsing Matter",
            (
                math.cos(angle) * radius,
                0,
                math.sin(angle) * radius
            ),
            0.08,
            MAT_ORANGE
        )

        particle.keyframe_insert(
            data_path="location",
            frame=1
        )

        particle.location = (
            math.cos(angle) * 1.2,
            0,
            math.sin(angle) * 1.2
        )

        particle.keyframe_insert(
            data_path="location",
            frame=scene.frame_end
        )

        particles.append(particle)

    return particles


# --------------------------------
# SUPERNOVA SCENE
# --------------------------------

def supernova_scene():
    core = create_sphere(
        "Supernova Core",
        (0, 0, 0),
        0.8,
        MAT_RED
    )

    for i in range(120):
        angle = random.uniform(0, math.tau)
        z = random.uniform(-1, 1)

        direction = Vector((
            math.sqrt(1-z*z) * math.cos(angle),
            0,
            z
        ))

        particle = create_sphere(
            "Explosion Particle",
            direction * 0.9,
            random.uniform(0.025, 0.07),
            MAT_ORANGE
        )

        particle.keyframe_insert(
            data_path="location",
            frame=1
        )

        particle.location = direction * random.uniform(2, 5)

        particle.keyframe_insert(
            data_path="location",
            frame=scene.frame_end
        )

    return core


# --------------------------------
# ACCRETION DISK SCENE
# --------------------------------

def disk_scene():
    create_sphere(
        "Black Hole Center",
        (0, 0, 0),
        1,
        MAT_BLACK
    )

    for i, radius in enumerate([1.5, 2, 2.5, 3]):
        ring = create_ring(
            "Accretion Disk",
            radius,
            0.09,
            MAT_ORANGE if i < 3 else MAT_BLUE
        )

        ring.keyframe_insert(
            data_path="rotation_euler",
            frame=1
        )

        ring.rotation_euler[2] = math.radians(110)
        ring.keyframe_insert(
            data_path="rotation_euler",
            frame=scene.frame_end
        )


# --------------------------------
# SCENE SELECTION
# --------------------------------

description = (
    SCENE_TITLE + " " +
    VISUAL_DESCRIPTION + " " +
    " ".join(str(x) for x in OBJECTS) + " " +
    " ".join(str(x) for x in ACTIONS)
).lower()

if any(word in description for word in [
    "انفجار", "ابرنواختر", "supernova", "انفجاری"
]):
    supernova_scene()

elif any(word in description for word in [
    "فروپاش", "collapse", "رمبش"
]):
    collapse_scene()

elif any(word in description for word in [
    "ستاره", "star"
]):
    star_scene()

elif any(word in description for word in [
    "قرص", "برافزایشی", "accretion", "گاز"
]):
    disk_scene()

else:
    black_hole_scene()

# --------------------------------
# CAMERA ANIMATION
# --------------------------------

camera.location = (0, -11, 4)
camera.keyframe_insert(
    data_path="location",
    frame=1
)

camera.location = (0, -8, 3)
camera.keyframe_insert(
    data_path="location",
    frame=scene.frame_end
)

point_camera((0, 0, 0))

# --------------------------------
# RENDER SETTINGS
# --------------------------------

scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"

scene.render.filepath = str(
    (VIDEO_DIR / f"scene_{scene_index}.mp4").resolve()
)

scene.view_settings.view_transform = "Standard"

# --------------------------------
# RENDER
# --------------------------------

print("Rendering scene:", scene_index)
print("Duration:", duration)

bpy.ops.render.render(animation=True)

print("Completed:", scene_index)
