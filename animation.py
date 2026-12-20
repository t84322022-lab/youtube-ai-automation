import bpy
import json
import math
import random
import shutil
import subprocess
import sys
from pathlib import Path
from mathutils import Vector

OUTPUT = Path("output")
VIDEO_DIR = OUTPUT / "videos"
FRAME_DIR = OUTPUT / "frames"

RENDER_FPS = 15
FINAL_FPS = 24
RENDER_WIDTH = 1280
RENDER_HEIGHT = 720
SCENE_GAP = 18.0


def arg_scene_index():
    args = sys.argv
    return int(args[args.index("--") + 1]) if "--" in args else 1


def load_data(index):
    path = OUTPUT / "storyboard.json"

    if not path.exists():
        raise FileNotFoundError("output/storyboard.json not found")

    data = json.loads(path.read_text(encoding="utf-8"))
    scenes = data.get("scenes") or []

    if index < 1 or index > len(scenes):
        raise ValueError(f"Invalid scene index {index}")

    scene = scenes[index - 1]
    durations_path = OUTPUT / "audio_durations.json"

    if durations_path.exists():
        durations = json.loads(
            durations_path.read_text(encoding="utf-8")
        )

        actual = (
            durations.get(str(index), durations.get(index))
            if isinstance(durations, dict)
            else None
        )

        if actual:
            scene["_audio_duration"] = float(actual)

    return data, scene


def clean_text(value):
    if isinstance(value, list):
        return " ".join(str(x) for x in value)

    if isinstance(value, dict):
        return " ".join(str(x) for x in value.values())

    return str(value or "")


def beat_text(beat):
    return " ".join([
        clean_text(beat.get("description")),
        clean_text(beat.get("objects")),
        clean_text(beat.get("movement")),
        clean_text(beat.get("camera"))
    ]).lower()


def get_beats(scene):
    beats = scene.get("visual_beats") or []

    if not beats:
        beats = [{
            "description": scene.get(
                "visual_description",
                "deep space nebula"
            ),
            "duration": scene.get("duration", 25)
        }]

    result = []
    dialogue = scene.get("dialogue") or []

    for i, raw in enumerate(beats):
        if not isinstance(raw, dict):
            continue

        beat = dict(raw)

        if i < len(dialogue):
            beat["description"] = (
                clean_text(beat.get("description"))
                + " "
                + clean_text(dialogue[i].get("visual_action"))
            )

        result.append(beat)

    return result or [{
        "description": "colorful nebula cloud in deep space",
        "duration": 20
    }]


def beat_durations(beats, total):
    weights = [
        max(0.1, float(b.get("duration", 1) or 1))
        for b in beats
    ]

    scale = total / sum(weights)
    values = [w * scale for w in weights]

    if len(values) > 1:
        minimum = min(1.5, total / (len(values) * 1.25))

        for _ in range(3):
            short = [
                i for i, v in enumerate(values)
                if v < minimum
            ]

            if not short:
                break

            deficit = sum(
                minimum - values[i]
                for i in short
            )

            for i in short:
                values[i] = minimum

            long_ids = [
                i for i, v in enumerate(values)
                if v > minimum
            ]

            available = sum(
                values[i] - minimum
                for i in long_ids
            )

            if available <= 0:
                break

            for i in long_ids:
                values[i] -= (
                    deficit
                    * (values[i] - minimum)
                    / available
                )

    factor = total / sum(values)

    return [v * factor for v in values]


def make_material(
    name,
    color,
    metallic=0.0,
    roughness=0.4,
    emission=0.0,
    procedural=False
):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True

    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")

    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*color, 1)
        bsdf.inputs["Emission Strength"].default_value = emission

    elif "Emission" in bsdf.inputs:
        bsdf.inputs["Emission"].default_value = (*color, 1)

    if procedural:
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 5.0
        tex.inputs["Detail"].default_value = 5.0
        tex.inputs["Roughness"].default_value = 0.72

        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.28
        bump.inputs["Distance"].default_value = 0.16

        links.new(tex.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def uv_sphere(
    name,
    location,
    radius,
    mat,
    segments=48,
    rings=32
):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments,
        ring_count=rings,
        radius=radius,
        location=location
    )

    obj = bpy.context.object
    obj.name = name

    if mat:
        obj.data.materials.append(mat)

    for poly in obj.data.polygons:
        poly.use_smooth = True

    return obj


def torus(
    name,
    location,
    major,
    minor,
    mat,
    rotation=(0, 0, 0)
):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=96,
        minor_segments=16,
        major_radius=major,
        minor_radius=minor,
        location=location,
        rotation=rotation
    )

    obj = bpy.context.object
    obj.name = name

    if mat:
        obj.data.materials.append(mat)

    for poly in obj.data.polygons:
        poly.use_smooth = True

    return obj


def animate_scale(obj, start, end, final=1.0):
    obj.scale = (0.001, 0.001, 0.001)
    obj.keyframe_insert(data_path="scale", frame=start)

    obj.scale = (final, final, final)

    obj.keyframe_insert(
        data_path="scale",
        frame=min(
            end,
            start + max(8, int((end - start) * 0.18))
        )
    )


def animate_rotation(obj, start, end, turns=1):
    obj.rotation_euler.z = 0
    obj.keyframe_insert(data_path="rotation_euler", frame=start)

    obj.rotation_euler.z = math.tau * turns
    obj.keyframe_insert(data_path="rotation_euler", frame=end)


def animate_location(obj, start, end, p0, p1):
    obj.location = p0
    obj.keyframe_insert(data_path="location", frame=start)

    obj.location = p1
    obj.keyframe_insert(data_path="location", frame=end)


def setup_world():
    """Configure world without version-specific compositor APIs."""

    scene = bpy.context.scene

    world = (
        bpy.data.worlds.new("DeepSpaceWorld")
        if not scene.world
        else scene.world
    )

    scene.world = world
    world.use_nodes = True

    background = (
        world.node_tree.nodes.get("Background")
        if world.node_tree
        else None
    )

    if background is not None:
        background.inputs["Color"].default_value = (
            0.002, 0.004, 0.018, 1
        )

        background.inputs["Strength"].default_value = 0.12

    try:
        scene.view_settings.view_transform = "AgX"

    except Exception:
        try:
            scene.view_settings.view_transform = "Standard"

        except Exception:
            pass

    scene.render.film_transparent = False


def add_starfield(seed, center_x, count=170):
    random.seed(seed)

    mat = make_material(
        f"StarGlow_{seed}",
        (0.55, 0.72, 1.0),
        emission=2.2
    )

    verts = []
    faces = []

    for _ in range(count):
        x = center_x + random.uniform(-12, 12)
        y = random.uniform(4, 18)
        z = random.uniform(-8, 8)
        r = random.uniform(0.012, 0.045)

        base = len(verts)

        verts.extend([
            (x-r, y, z),
            (x+r, y, z),
            (x, y, z-r),
            (x, y, z+r)
        ])

        faces.append((
            base,
            base + 2,
            base + 1,
            base + 3
        ))

    mesh = bpy.data.meshes.new(f"StarfieldMesh_{seed}")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(mat)

    obj = bpy.data.objects.new(
        f"Starfield_{seed}",
        mesh
    )

    bpy.context.collection.objects.link(obj)


def lighting(center_x, seed):
    bpy.ops.object.light_add(
        type="AREA",
        location=(center_x - 4, -7, 7)
    )

    key = bpy.context.object
    key.name = f"KeyLight_{seed}"
    key.data.energy = 1700
    key.data.shape = "DISK"
    key.data.size = 7
    key.rotation_euler = (
        math.radians(28),
        0,
        math.radians(-18)
    )

    bpy.ops.object.light_add(
        type="AREA",
        location=(center_x + 5, 3, 1)
    )

    rim = bpy.context.object
    rim.name = f"RimLight_{seed}"
    rim.data.energy = 950
    rim.data.color = (0.12, 0.32, 1.0)
    rim.data.size = 5
    rim.rotation_euler = (
        math.radians(65),
        0,
        math.radians(160)
    )


def build_black_hole(cx, start, end, seed):
    core = make_material(
        f"EventHorizon_{seed}",
        (0.001, 0.001, 0.003),
        metallic=0.1,
        roughness=0.18
    )

    hot = make_material(
        f"HotDisk_{seed}",
        (1.0, 0.22, 0.025),
        emission=2.4,
        procedural=True
    )

    gold = make_material(
        f"InnerDisk_{seed}",
        (1.0, 0.68, 0.12),
        emission=3.0
    )

    blue = make_material(
        f"OuterDisk_{seed}",
        (0.08, 0.32, 1.0),
        emission=1.5
    )

    uv_sphere(
        f"EventHorizon_{seed}",
        (cx, 0, 0),
        1.65,
        core
    )

    for radius, thick, mat in [
        (2.25, 0.18, gold),
        (3.05, 0.22, hot),
        (4.0, 0.12, blue)
    ]:
        ring = torus(
            f"AccretionRing_{seed}_{radius}",
            (cx, 0, 0),
            radius,
            thick,
            mat,
            (math.radians(70), 0, 0)
        )

        animate_rotation(
            ring,
            start,
            end,
            2 if radius < 3 else -1
        )

        animate_scale(ring, start, end)

    lens = torus(
        f"GravitationalLens_{seed}",
        (cx, 1.1, 0),
        2.0,
        0.025,
        blue,
        (math.radians(90), 0, 0)
    )

    animate_rotation(lens, start, end, 1)


def build_star(cx, start, end, seed):
    surface = make_material(
        f"StarSurface_{seed}",
        (1.0, 0.42, 0.08),
        emission=0.8,
        procedural=True
    )

    glow = make_material(
        f"StarCorona_{seed}",
        (1.0, 0.18, 0.025),
        emission=2.2
    )

    star = uv_sphere(
        f"StellarPhotosphere_{seed}",
        (cx, 0, 0),
        2.15,
        surface,
        64,
        48
    )

    corona = torus(
        f"StellarCorona_{seed}",
        (cx, 0, 0),
        2.45,
        0.045,
        glow,
        (math.radians(72), 0, 0)
    )

    animate_rotation(star, start, end, 0.5)
    animate_rotation(corona, start, end, 1)

    for i in range(12):
        a = i * math.tau / 12

        flare = uv_sphere(
            f"SolarProminence_{seed}_{i}",
            (
                cx + math.cos(a) * 2.1,
                0,
                math.sin(a) * 2.1
            ),
            0.22,
            glow,
            20,
            12
        )

        animate_scale(flare, start, end, 1.0)


def build_supernova(cx, start, end, seed):
    coremat = make_material(
        f"SupernovaCore_{seed}",
        (1, 0.78, 0.42),
        emission=3.5
    )

    ejecta = make_material(
        f"SupernovaEjecta_{seed}",
        (1, 0.16, 0.025),
        emission=2.1,
        procedural=True
    )

    uv_sphere(
        f"SupernovaCore_{seed}",
        (cx, 0, 0),
        0.8,
        coremat
    )

    random.seed(seed)

    for i in range(52):
        direction = Vector((
            random.uniform(-1, 1),
            random.uniform(-0.5, 0.5),
            random.uniform(-1, 1)
        )).normalized()

        p0 = Vector((cx, 0, 0)) + direction * 0.8

        p1 = (
            Vector((cx, 0, 0))
            + direction * random.uniform(3.0, 6.0)
        )

        fragment = uv_sphere(
            f"Ejecta_{seed}_{i}",
            p0,
            random.uniform(0.045, 0.15),
            ejecta,
            16,
            10
        )

        animate_location(fragment, start, end, p0, p1)
        animate_scale(fragment, start, end)


def build_collapse(cx, start, end, seed):
    outer_mat = make_material(
        f"CollapsingStarOuter_{seed}",
        (0.95, 0.12, 0.025),
        emission=1.2,
        procedural=True
    )

    core_mat = make_material(
        f"CollapsingCore_{seed}",
        (0.9, 0.72, 0.48),
        emission=2.5
    )

    shock_mat = make_material(
        f"CollapseShock_{seed}",
        (1.0, 0.28, 0.06),
        emission=1.5
    )

    star = uv_sphere(
        f"PreCollapseStar_{seed}",
        (cx, 0, 0),
        2.0,
        outer_mat,
        64,
        40
    )

    star.scale = (1, 1, 1)
    star.keyframe_insert(data_path="scale", frame=start)

    star.scale = (0.22, 0.22, 0.22)
    star.keyframe_insert(data_path="scale", frame=end)

    core = uv_sphere(
        f"DenseStellarCore_{seed}",
        (cx, 0, 0),
        0.48,
        core_mat
    )

    animate_scale(core, start, end)

    shock = torus(
        f"OutgoingShockwave_{seed}",
        (cx, 0, 0),
        1.0,
        0.045,
        shock_mat,
        (math.radians(90), 0, 0)
    )

    shock.scale = (0.15, 0.15, 0.15)
    shock.keyframe_insert(data_path="scale", frame=start)

    shock.scale = (4.0, 4.0, 4.0)
    shock.keyframe_insert(data_path="scale", frame=end)


def build_planet(cx, start, end, seed, moon=True):
    ocean = make_material(
        f"PlanetSurface_{seed}",
        (0.035, 0.22, 0.62),
        metallic=0.08,
        roughness=0.34,
        procedural=True
    )

    cloud = make_material(
        f"CloudLayer_{seed}",
        (0.72, 0.82, 0.95),
        roughness=0.55,
        procedural=True
    )

    atmosphere = make_material(
        f"AtmosphereGlow_{seed}",
        (0.06, 0.42, 1.0),
        emission=0.55
    )

    planet = uv_sphere(
        f"Planet_{seed}",
        (cx, 0, 0),
        2.5,
        ocean,
        72,
        48
    )

    clouds = uv_sphere(
        f"Clouds_{seed}",
        (cx, 0, 0),
        2.54,
        cloud,
        72,
        48
    )

    clouds.scale = (1, 1, 0.985)
    clouds.data.materials.clear()
    clouds.data.materials.append(cloud)

    halo = torus(
        f"AtmosphereRim_{seed}",
        (cx, 0, 0),
        2.62,
        0.035,
        atmosphere,
        (math.radians(90), 0, 0)
    )

    animate_rotation(planet, start, end, 0.35)
    animate_rotation(clouds, start, end, 0.22)
    animate_rotation(halo, start, end, 0.1)

    if moon:
        moonmat = make_material(
            f"MoonRock_{seed}",
            (0.48, 0.48, 0.52),
            roughness=0.9,
            procedural=True
        )

        satellite = uv_sphere(
            f"NaturalSatellite_{seed}",
            (cx + 4.0, 0, 0.8),
            0.48,
            moonmat
        )

        p0 = Vector((cx + 4, 0, 0.8))
        p1 = Vector((cx - 4, 0, 0.8))

        animate_location(satellite, start, end, p0, p1)


def build_solar_system(cx, start, end, seed):
    sunmat = make_material(
        f"SunMaterial_{seed}",
        (1, 0.52, 0.06),
        emission=2.8,
        procedural=True
    )

    planetmats = [
        make_material(
            f"OrbitPlanetMat_{seed}_{i}",
            c,
            roughness=0.55,
            procedural=True
        )
        for i, c in enumerate([
            (0.12, 0.4, 0.9),
            (0.7, 0.22, 0.08),
            (0.25, 0.65, 0.42)
        ])
    ]

    uv_sphere(
        f"Sun_{seed}",
        (cx, 0, 0),
        0.95,
        sunmat
    )

    for i, radius in enumerate((2.1, 3.3, 4.7)):
        orbitmat = make_material(
            f"OrbitLine_{seed}_{i}",
            (0.18, 0.38, 0.8),
            emission=0.35
        )

        orbit = torus(
            f"Orbit_{seed}_{i}",
            (cx, 0, 0),
            radius,
            0.012,
            orbitmat,
            (math.radians(90), 0, 0)
        )

        planet = uv_sphere(
            f"Planet_{seed}_{i}",
            (cx + radius, 0, 0),
            (0.2, 0.32, 0.43)[i],
            planetmats[i]
        )

        animate_rotation(planet, start, end, 1)

        planet.location = (cx + radius, 0, 0)
        planet.keyframe_insert(data_path="location", frame=start)

        planet.location = (cx - radius, 0, 0)
        planet.keyframe_insert(data_path="location", frame=end)

        animate_rotation(orbit, start, end, 0.08)


def build_galaxy(cx, start, end, seed):
    coremat = make_material(
        f"GalaxyCoreMat_{seed}",
        (1, 0.66, 0.3),
        emission=2.5
    )

    arm_mat = make_material(
        f"GalaxyArmMat_{seed}",
        (0.24, 0.48, 1),
        emission=1.25
    )

    dust_mat = make_material(
        f"GalaxyDustMat_{seed}",
        (0.95, 0.35, 0.16),
        emission=0.6
    )

    uv_sphere(
        f"GalacticBulge_{seed}",
        (cx, 0, 0),
        0.9,
        coremat
    )

    random.seed(seed)

    for arm in range(3):
        for j in range(42):
            t = j / 42
            radius = 0.65 + t * 4.8

            angle = (
                arm * math.tau / 3
                + t * math.tau * 1.25
                + random.uniform(-0.16, 0.16)
            )

            pos = (
                cx + math.cos(angle) * radius,
                random.uniform(-0.24, 0.24),
                math.sin(angle) * radius * 0.62
            )

            star = uv_sphere(
                f"GalaxyStar_{seed}_{arm}_{j}",
                pos,
                random.uniform(0.025, 0.085),
                arm_mat if j % 4 else dust_mat,
                12,
                8
            )

            animate_rotation(star, start, end, 0.12)


def build_nebula(cx, start, end, seed):
    colors = [
        (0.12, 0.22, 0.95),
        (0.65, 0.08, 0.52),
        (0.05, 0.65, 0.8),
        (1.0, 0.22, 0.12)
    ]

    random.seed(seed)

    for i in range(36):
        color = colors[i % len(colors)]

        mat = make_material(
            f"NebulaGlow_{seed}_{i}",
            color,
            emission=random.uniform(0.35, 1.1),
            roughness=1
        )

        pos = (
            cx + random.uniform(-4.8, 4.8),
            random.uniform(0.2, 3.5),
            random.uniform(-2.7, 2.7)
        )

        cloud = uv_sphere(
            f"NebulaCloud_{seed}_{i}",
            pos,
            random.uniform(0.35, 1.15),
            mat,
            20,
            12
        )

        cloud.scale = (
            random.uniform(0.7, 1.7),
            0.38,
            random.uniform(0.5, 1.2)
        )

        cloud.keyframe_insert(data_path="scale", frame=start)

        cloud.scale.x *= 1.18
        cloud.scale.z *= 0.92

        cloud.keyframe_insert(data_path="scale", frame=end)


def build_comet(cx, start, end, seed):
    coremat = make_material(
        f"CometCore_{seed}",
        (0.72, 0.78, 0.88),
        emission=0.25,
        procedural=True
    )

    tailmat = make_material(
        f"CometTail_{seed}",
        (0.18, 0.58, 1),
        emission=1.1
    )

    comet = uv_sphere(
        f"CometNucleus_{seed}",
        (cx - 3, 0, 1.5),
        0.48,
        coremat
    )

    tail = torus(
        f"CometTailArc_{seed}",
        (cx - 4.1, 0, 1.5),
        1.25,
        0.055,
        tailmat,
        (0, math.radians(78), 0)
    )

    animate_location(
        comet,
        start,
        end,
        Vector((cx - 3, 0, 1.5)),
        Vector((cx + 3, 0, 0.1))
    )

    animate_location(
        tail,
        start,
        end,
        Vector((cx - 4.1, 0, 1.5)),
        Vector((cx + 1.9, 0, 0.1))
    )

    animate_rotation(tail, start, end, 0.35)


def build_generic(cx, start, end, seed):
    build_nebula(cx, start, end, seed)

    ringmat = make_material(
        f"ScienceOrbit_{seed}",
        (0.2, 0.62, 1),
        emission=0.75
    )

    ring = torus(
        f"ScienceOrbitRing_{seed}",
        (cx, 0, 0),
        2.4,
        0.025,
        ringmat,
        (math.radians(66), 0, 0)
    )

    animate_rotation(ring, start, end, 0.3)


def classify(text):
    checks = [
        ("black_hole", [
            "black hole",
            "blackhole",
            "سیاه‌چاله",
            "سیاه چاله",
            "افق رویداد",
            "عدسی گرانشی"
        ]),
        ("supernova", [
            "supernova",
            "ابرنواختر",
            "ابرنواختری",
            "انفجار ستاره"
        ]),
        ("collapse", [
            "collapse",
            "فروپاشی",
            "رمبش گرانشی",
            "ستاره نوترونی"
        ]),
        ("galaxy", [
            "galaxy",
            "کهکشان",
            "راه شیری",
            "milky way"
        ]),
        ("solar", [
            "solar system",
            "منظومه شمسی",
            "مدار سیارات"
        ]),
        ("comet", [
            "comet",
            "دنباله‌دار",
            "شهاب‌سنگ",
            "سیارک"
        ]),
        ("nebula", [
            "nebula",
            "سحابی",
            "ابر گاز",
            "غبار کیهانی",
            "ستاره‌زایی"
        ]),
        ("planet", [
            "planet",
            "سیاره",
            "زمین",
            "مریخ",
            "مشتری",
            "زحل",
            "ماه",
            "قمر",
            "جو سیاره"
        ]),
        ("star", [
            "star",
            "ستاره",
            "خورشید",
            "stellar",
            "فوتوسفر"
        ]),
        ("disk", [
            "accretion disk",
            "قرص برافزایشی",
            "قرص گازی"
        ])
    ]

    for kind, words in checks:
        if any(w in text for w in words):
            return kind

    return "generic"


def build_beat(beat, index, start, end, scene_seed):
    text = beat_text(beat)
    kind = classify(text)

    cx = index * SCENE_GAP

    lighting(cx, scene_seed * 100 + index)
    add_starfield(scene_seed * 100 + index, cx)

    print(f"Beat {index + 1}: {kind}", flush=True)

    if kind == "black_hole":
        build_black_hole(cx, start, end, scene_seed * 100 + index)

    elif kind == "supernova":
        build_supernova(cx, start, end, scene_seed * 100 + index)

    elif kind == "collapse":
        build_collapse(cx, start, end, scene_seed * 100 + index)

    elif kind == "galaxy":
        build_galaxy(cx, start, end, scene_seed * 100 + index)

    elif kind == "solar":
        build_solar_system(cx, start, end, scene_seed * 100 + index)

    elif kind == "comet":
        build_comet(cx, start, end, scene_seed * 100 + index)

    elif kind == "nebula":
        build_nebula(cx, start, end, scene_seed * 100 + index)

    elif kind == "planet":
        build_planet(cx, start, end, scene_seed * 100 + index)

    elif kind == "star":
        build_star(cx, start, end, scene_seed * 100 + index)

    elif kind == "disk":
        build_black_hole(cx, start, end, scene_seed * 100 + index)

    else:
        build_generic(cx, start, end, scene_seed * 100 + index)


def setup_camera(beats, durations):
    bpy.ops.object.camera_add(location=(0, -18, 5))

    camera = bpy.context.object
    camera.name = "CinematicDocumentaryCamera"
    camera.data.lens = 48
    camera.data.dof.use_dof = True
    camera.data.dof.focus_distance = 18
    camera.data.dof.aperture_fstop = 8.0

    bpy.context.scene.camera = camera

    frame = 1

    for i, duration in enumerate(durations):
        cx = i * SCENE_GAP

        loc = Vector((cx, -18, 5.0))
        target = Vector((cx, 0, 0))

        camera.location = loc
        camera.rotation_euler = (
            target - loc
        ).to_track_quat("-Z", "Y").to_euler()

        camera.keyframe_insert(
            data_path="location",
            frame=frame
        )

        camera.keyframe_insert(
            data_path="rotation_euler",
            frame=frame
        )

        frame += max(
            1,
            int(round(duration * RENDER_FPS))
        )

    return camera


def encode_video(frames_dir, output_path):
    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:
        raise RuntimeError("FFmpeg is not installed")

    command = [
        ffmpeg,
        "-y",
        "-framerate",
        str(RENDER_FPS),
        "-i",
        str(frames_dir / "frame_%04d.png"),
        "-vf",
        f"scale={RENDER_WIDTH}:{RENDER_HEIGHT}:flags=lanczos,fps={FINAL_FPS}",
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-preset",
        "medium",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output_path)
    ]

    subprocess.run(command, check=True)


def render_scene(index):
    _, scene_data = load_data(index)

    VIDEO_DIR.mkdir(parents=True, exist_ok=True)

    frames_dir = FRAME_DIR / f"scene_{index}"

    if frames_dir.exists():
        shutil.rmtree(frames_dir)

    frames_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    for datablocks in (
        bpy.data.materials,
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.cameras,
        bpy.data.lights
    ):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)

    setup_world()

    beats = get_beats(scene_data)

    duration = float(
        scene_data.get("_audio_duration")
        or scene_data.get("duration", 25)
    )

    duration = max(5.0, min(duration, 180.0))

    durations = beat_durations(beats, duration)

    frame_counts = [
        max(1, int(round(d * RENDER_FPS)))
        for d in durations
    ]

    total_frames = max(
        1,
        int(round(duration * RENDER_FPS))
    )

    frame_counts[-1] += total_frames - sum(frame_counts)

    setup_camera(beats, durations)

    cursor = 1

    for i, beat in enumerate(beats):
        count = frame_counts[i]
        start = cursor
        end = max(start + 1, cursor + count - 1)

        build_beat(
            beat,
            i,
            start,
            end,
            index
        )

        cursor += count

    scene = bpy.context.scene

    scene.render.engine = (
        "BLENDER_EEVEE_NEXT"
        if bpy.app.version >= (4, 2, 0)
        else "BLENDER_EEVEE"
    )

    scene.render.resolution_x = RENDER_WIDTH
    scene.render.resolution_y = RENDER_HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = RENDER_FPS

    scene.frame_start = 1
    scene.frame_end = total_frames

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    scene.render.filepath = str(frames_dir / "frame_")
    scene.render.use_file_extension = True
    scene.render.film_transparent = False

    try:
        scene.eevee.taa_render_samples = 32
    except Exception:
        pass

    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4

    output_path = VIDEO_DIR / f"scene_{index}.mp4"

    scene.frame_set(1)

    print(
        f"Rendering scene {index}: "
        f"{scene_data.get('title', '')} | "
        f"{duration:.2f}s | "
        f"{total_frames} frames | "
        f"{RENDER_WIDTH}x{RENDER_HEIGHT}",
        flush=True
    )

    bpy.ops.render.render(animation=True)

    encode_video(frames_dir, output_path)

    shutil.rmtree(frames_dir)

    print(f"Rendered: {output_path}", flush=True)


if __name__ == "__main__":
    try:
        print("ANIMATION SCRIPT STARTED", flush=True)

        render_scene(arg_scene_index())

        print("ANIMATION SCRIPT FINISHED", flush=True)

    except BaseException:
        import traceback
        traceback.print_exc()
        raise