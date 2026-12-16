
from pathlib import Path
import subprocess
import shutil

OUTPUT = Path("output/videos")
OUTPUT.mkdir(parents=True, exist_ok=True)

if not shutil.which("blender"):
    raise RuntimeError("Blender is not installed")

output_file = str((OUTPUT / "scene_1.mp4").resolve())

BLENDER_SCRIPT = r'''
import bpy
import math
import random

from mathutils import Vector

# Clear scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"

# HD settings
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.fps = 24

scene.frame_start = 1
scene.frame_end = 144

# World background
world = bpy.data.worlds.new("Deep Space")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (
    0.001, 0.002, 0.012, 1
)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.15

# Material helper
def emission_material(name, color, strength):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")

    emission.inputs["Color"].default_value = (*color, 1)
    emission.inputs["Strength"].default_value = strength

    mat.node_tree.links.new(
        emission.outputs[0],
        output.inputs["Surface"]
    )

    return mat

orange = emission_material(
    "Hot Accretion Gas", (1.0, 0.20, 0.025), 4
)

gold = emission_material(
    "Inner Hot Ring", (1.0, 0.65, 0.12), 7
)

blue = emission_material(
    "Outer Plasma", (0.12, 0.35, 1.0), 2
)

white = emission_material(
    "Distant Stars", (0.65, 0.78, 1.0), 3
)

black = bpy.data.materials.new("Black Hole")
black.diffuse_color = (0.001, 0.001, 0.002, 1)

# Central black hole
bpy.ops.mesh.primitive_uv_sphere_add(
    segments=96,
    ring_count=48,
    radius=1.15,
    location=(0, 0, 0)
)

hole = bpy.context.object
hole.name = "Black Hole"
hole.data.materials.append(black)

for polygon in hole.data.polygons:
    polygon.use_smooth = True

# Accretion disk
def make_ring(name, major, minor, material, z):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=160,
        minor_segments=24,
        location=(0, 0, z),
        major_radius=major,
        minor_radius=minor
    )

    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(material)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

    obj.rotation_euler[0] = math.radians(8)

    return obj

rings = [
    make_ring("Outer Accretion Disk", 2.15, 0.34, orange, 0),
    make_ring("Middle Plasma Ring", 1.75, 0.19, gold, 0.04),
    make_ring("Inner Light Ring", 1.43, 0.09, gold, 0.07),
    make_ring("Outer Blue Ring", 2.55, 0.035, blue, -0.03)
]

# Animate disk rotation
for index, ring in enumerate(rings):
    ring.rotation_euler[2] = 0
    ring.keyframe_insert(
        data_path="rotation_euler",
        frame=1
    )

    ring.rotation_euler[2] = math.radians(
        100 if index < 3 else -35
    )

    ring.keyframe_insert(
        data_path="rotation_euler",
        frame=144
    )

# Star field
random.seed(42)

vertices = []
faces = []

for i in range(650):
    x = random.uniform(-14, 14)
    y = random.uniform(-14, 14)
    z = random.uniform(-8, 8)

    radius = random.uniform(0.008, 0.025)

    base = len(vertices)

    vertices.extend([
        (x, y, z + radius),
        (x, y, z - radius),
        (x + radius, y, z),
        (x - radius, y, z),
        (x, y + radius, z),
        (x, y - radius, z)
    ])

    faces.extend([
        (base, base+2, base+4),
        (base, base+4, base+3),
        (base, base+3, base+5),
        (base, base+5, base+2),
        (base+1, base+4, base+2),
        (base+1, base+3, base+4),
        (base+1, base+5, base+3),
        (base+1, base+2, base+5)
    ])

mesh = bpy.data.meshes.new("Star Field Mesh")
mesh.from_pydata(vertices, [], faces)
mesh.update()

stars = bpy.data.objects.new("Stars", mesh)
scene.collection.objects.link(stars)
stars.data.materials.append(white)

# Lighting
bpy.ops.object.light_add(
    type="AREA",
    location=(0, -4, 6)
)

light = bpy.context.object
light.data.energy = 1800
light.data.shape = "DISK"
light.data.size = 8

# Camera
bpy.ops.object.camera_add(
    location=(0, -11, 5)
)

camera = bpy.context.object
scene.camera = camera

direction = Vector((0, 0, 0)) - camera.location
camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
camera.data.lens = 48

camera.keyframe_insert(
    data_path="location",
    frame=1
)

camera.location = (0, -8.5, 3.7)
camera.keyframe_insert(
    data_path="location",
    frame=144
)

# Render quality
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.filepath = "__OUTPUT__"

scene.view_settings.view_transform = "Standard"

# Render animation
bpy.ops.render.render(animation=True)
'''

BLENDER_SCRIPT = BLENDER_SCRIPT.replace(
    "__OUTPUT__", output_file
)

script_path = Path("/tmp/create_blackhole.py")
script_path.write_text(BLENDER_SCRIPT, encoding="utf-8")

print("Starting Blender animation render...")

subprocess.run(
    [
        "blender",
        "-b",
        "--python",
        str(script_path)
    ],
    check=True
)

print("Animation created:", output_file)
