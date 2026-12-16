
import bpy
import json
import math
import random
import sys
from pathlib import Path
from mathutils import Vector

args = sys.argv
scene_index = int(args[args.index("--") + 1])

ROOT = Path.cwd()
OUTPUT = ROOT / "output"
VIDEO_DIR = OUTPUT / "videos"

storyboard = json.loads(
    (OUTPUT / "storyboard.json").read_text(encoding="utf-8")
)

scenes = storyboard["scenes"]
scene_data = scenes[scene_index - 1]

VIDEO_DIR.mkdir(parents=True, exist_ok=True)

# Reset scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.fps = 24

duration = int(scene_data.get("duration", 20))
scene.frame_start = 1
scene.frame_end = duration * 24

# Materials
def material(name, color, strength=1):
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

black = material("Space Black", (0.001, 0.002, 0.008))
orange = material("Hot Gas", (1.0, 0.16, 0.02), 3)
blue = material("Blue Plasma", (0.05, 0.25, 1.0), 2)
white = material("Stars", (0.8, 0.9, 1.0), 2)
gold = material("Golden Light", (1.0, 0.55, 0.08), 4)

# Background
world = bpy.data.worlds.new("Deep Space")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (
    0.001, 0.002, 0.015, 1
)

# Camera
bpy.ops.object.camera_add(location=(0, -10, 4))
camera = bpy.context.object
scene.camera = camera

def point_camera(target):
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

point_camera((0, 0, 0))
camera.data.lens = 45

# Star field
random.seed(20 + scene_index)

for i in range(120):
    location = (
        random.uniform(-12, 12),
        random.uniform(2, 12),
        random.uniform(-7, 7)
    )

    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=8,
        ring_count=4,
        radius=random.uniform(0.015, 0.04),
        location=location
    )

    star = bpy.context.object
    star.data.materials.append(white)

# Main scientific object
if scene_index == 1:
    # Black hole formation visualization
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=64,
        ring_count=32,
        radius=1.2
    )
    obj = bpy.context.object
    obj.name = "Black Hole"
    obj.data.materials.append(black)

    for i, radius in enumerate([1.5, 1.9, 2.4]):
        bpy.ops.mesh.primitive_torus_add(
            major_radius=radius,
            minor_radius=0.12 if i == 0 else 0.07
        )
        ring = bpy.context.object
        ring.data.materials.append(orange if i < 2 else blue)

        ring.keyframe_insert(
            data_path="rotation_euler",
            frame=1
        )
        ring.rotation_euler[2] = math.radians(100)
        ring.keyframe_insert(
            data_path="rotation_euler",
            frame=scene.frame_end
        )

elif scene_index == 2:
    # Massive star
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=64,
        ring_count=32,
        radius=2
    )
    obj = bpy.context.object
    obj.name = "Massive Star"
    obj.data.materials.append(gold)

    for polygon in obj.data.polygons:
        polygon.use_smooth = True

elif scene_index == 3:
    # Gravitational collapse visualization
    for i in range(12):
        angle = i * math.tau / 12
        radius = 3

        bpy.ops.mesh.primitive_uv_sphere_add(
            radius=0.18,
            location=(
                math.cos(angle) * radius,
                0,
                math.sin(angle) * radius
            )
        )

        obj = bpy.context.object
        obj.data.materials.append(orange)

        obj.keyframe_insert(
            data_path="location",
            frame=1
        )

        obj.location = (
            math.cos(angle) * 0.8,
            0,
            math.sin(angle) * 0.8
        )

        obj.keyframe_insert(
            data_path="location",
            frame=scene.frame_end
        )

elif scene_index == 4:
    # Supernova visualization
    for i in range(80):
        angle = random.uniform(0, math.tau)
        z = random.uniform(-1, 1)
        radius = random.uniform(0.1, 0.7)

        bpy.ops.mesh.primitive_uv_sphere_add(
            radius=0.06,
            location=(
                math.cos(angle) * radius,
                0,
                math.sin(angle) * radius
            )
        )

        obj = bpy.context.object
        obj.data.materials.append(orange)

        obj.keyframe_insert(
            data_path="location",
            frame=1
        )

        obj.location = (
            math.cos(angle) * random.uniform(2, 5),
            0,
            math.sin(angle) * random.uniform(2, 5)
        )

        obj.keyframe_insert(
            data_path="location",
            frame=scene.frame_end
        )

else:
    # Accretion disk visualization
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1)
    obj = bpy.context.object
    obj.data.materials.append(black)

    for radius in [1.5, 2, 2.5, 3]:
        bpy.ops.mesh.primitive_torus_add(
            major_radius=radius,
            minor_radius=0.08
        )
        ring = bpy.context.object
        ring.data.materials.append(orange)

        ring.keyframe_insert(
            data_path="rotation_euler",
            frame=1
        )

        ring.rotation_euler[2] = math.radians(120)
        ring.keyframe_insert(
            data_path="rotation_euler",
            frame=scene.frame_end
        )

# Camera movement
camera.location = (0, -10, 4)
camera.keyframe_insert(data_path="location", frame=1)

camera.location = (0, -8, 3)
camera.keyframe_insert(
    data_path="location",
    frame=scene.frame_end
)

# Lighting
bpy.ops.object.light_add(type="AREA", location=(0, -4, 6))
light = bpy.context.object
light.data.energy = 1500
light.data.shape = "DISK"
light.data.size = 8

# Render
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.filepath = str(
    (VIDEO_DIR / f"scene_{scene_index}.mp4").resolve()
)

scene.render.image_settings.color_mode = "RGB"
scene.render.filepath = str(
    (VIDEO_DIR / f"scene_{scene_index}.mp4").resolve()
)

bpy.ops.render.render(animation=True)

print("Rendered scene:", scene_index)
