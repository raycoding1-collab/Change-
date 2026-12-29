#!/usr/bin/env python3
"""
EVOLUTION — Step 1 Pre-Production Blender Storyboard Renderer (Refined Pass)
Renders 16 cinema-widescreen (exact 1920:804 aspect ratio -> 768x322)
color-scripted Blender Cycles (AgX) storyboard panels for director review.
100% Blender Cycles + Python. Zero AI-generated imagery.
"""

import math
import os
import bpy
from mathutils import Vector


OUT_DIR = "/home/antigravity/raycoding1-collab/Change-/docs/storyboards/panels"
os.makedirs(OUT_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.resolution_x = 768
    scene.render.resolution_y = 322  # exact 1920:804 (2.388:1)
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 16
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.render.image_settings.file_format = "PNG"
    return scene


def make_mat(name, color=(0.5, 0.5, 0.5, 1.0), rough=0.6, metallic=0.0,
             emission=None, emission_strength=1.0, alpha=1.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if sss > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    return m


def make_gradient_world(scene, horizon_col, zenith_col, strength=1.0,
                        sun_dir=None, sun_col=(1.0, 0.85, 0.65, 1.0), sun_size=0.03, sun_intensity=20.0):
    w = bpy.data.worlds.new("World")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = horizon_col
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = zenith_col
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if sun_dir is not None:
        ld = bpy.data.lights.new("SunKey", type="SUN")
        ld.energy = sun_intensity
        ld.color = sun_col[:3]
        ld.angle = sun_size
        lo = bpy.data.objects.new("SunKey", ld)
        scene.collection.objects.link(lo)
        # sun_dir = direction rays travel FROM (pointing toward sun -> track -Z along -sun_dir)
        v = (-Vector(sun_dir)).normalized()
        lo.rotation_euler = v.to_track_quat("-Z", "Y").to_euler()
        return lo
    return None


def add_camera(scene, loc, target, lens=50.0, fstop=2.8, roll=0.0):
    cd = bpy.data.cameras.new("Cam")
    cd.lens = lens
    cd.sensor_width = 36.0
    cd.clip_start = 0.01
    cd.clip_end = 5000.0
    co = bpy.data.objects.new("Cam", cd)
    scene.collection.objects.link(co)
    co.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    rot_quat = direction.to_track_quat("-Z", "Y")
    eul = rot_quat.to_euler()
    eul.rotate_axis("Z", math.radians(roll))
    co.rotation_euler = eul
    cd.dof.use_dof = True
    cd.dof.focus_distance = max(0.05, direction.length)
    cd.dof.aperture_fstop = fstop
    scene.camera = co
    return co


def add_mesh(name, prim="CUBE", loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), mat=None, smooth=True, **kwargs):
    if prim == "CUBE":
        bpy.ops.mesh.primitive_cube_add(location=loc, **kwargs)
    elif prim == "SPHERE":
        bpy.ops.mesh.primitive_uv_sphere_add(location=loc, **kwargs)
    elif prim == "ICO":
        bpy.ops.mesh.primitive_ico_sphere_add(location=loc, **kwargs)
    elif prim == "CYL":
        bpy.ops.mesh.primitive_cylinder_add(location=loc, **kwargs)
    elif prim == "CONE":
        bpy.ops.mesh.primitive_cone_add(location=loc, **kwargs)
    elif prim == "PLANE":
        bpy.ops.mesh.primitive_plane_add(location=loc, **kwargs)
    elif prim == "TORUS":
        bpy.ops.mesh.primitive_torus_add(location=loc, **kwargs)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = [math.radians(a) for a in rot]
    obj.scale = scale
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def add_limb(parent, name, p1, p2, radius, mat):
    v1 = Vector(p1)
    v2 = Vector(p2)
    mid = (v1 + v2) * 0.5
    diff = v2 - v1
    length = diff.length
    bpy.ops.mesh.primitive_cylinder_add(location=mid, vertices=16)
    o = bpy.context.active_object
    o.name = name
    o.scale = (radius, radius, length * 0.5)
    o.rotation_euler = diff.normalized().to_track_quat("Z", "Y").to_euler()
    for p in o.data.polygons:
        p.use_smooth = True
    o.data.materials.append(mat)
    o.parent = parent
    # Joint sphere at p1
    bpy.ops.mesh.primitive_uv_sphere_add(location=v1, segments=12, ring_count=8, radius=radius * 1.02)
    j = bpy.context.active_object
    j.name = name + "_J"
    for p in j.data.polygons:
        p.use_smooth = True
    j.data.materials.append(mat)
    j.parent = parent
    return o


def add_pale_rock(loc, scale=1.0, rot=(10, 20, 35)):
    mat = make_mat("PaleGreyRock", (0.72, 0.71, 0.67, 1.0), rough=0.75)
    rock = add_mesh("HeroRock", "ICO", loc=loc, rot=rot,
                    scale=(0.048 * scale, 0.036 * scale, 0.029 * scale),
                    mat=mat, subdivisions=3)
    for v in rock.data.vertices:
        n = math.sin(v.co.x * 9.0 + 1.1) * math.cos(v.co.y * 8.0) * 0.14
        n += math.sin(v.co.z * 14.0) * 0.06
        v.co *= (1.0 + n)
    rock.data.update()
    return rock


def add_point_light(scene, name, loc, energy, color=(1, 1, 1), radius=0.5):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    scene.collection.objects.link(lo)
    return lo


def add_area_light(scene, name, loc, target, energy, color=(1, 1, 1), size=2.0):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.energy = energy
    ld.color = color
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(lo)
    return lo


def add_haze_band(loc, scale, color=(0.90, 0.68, 0.45, 1.0), alpha=0.18):
    m = make_mat("HazeBand", color=color, rough=1.0, emission=color, emission_strength=0.45, alpha=alpha)
    return add_mesh("Haze", "PLANE", loc=loc, rot=(90, 0, 0), scale=scale, mat=m, smooth=False)


def add_silhouette_mammoth(base_loc, scale=1.0, yaw=20.0):
    mat = make_mat("MammothSil", (0.14, 0.11, 0.10, 1.0), rough=0.9)
    p = bpy.data.objects.new("Mammoth", None)
    bpy.context.scene.collection.objects.link(p)
    p.location = base_loc
    p.rotation_euler = (0, 0, math.radians(yaw))
    p.scale = (scale, scale, scale)
    parts = [
        ("SPHERE", (0, 0, 2.3), (0, 0, 0), (1.7, 1.15, 1.35)),
        ("SPHERE", (1.2, 0, 2.9), (0, 0, 0), (0.85, 0.78, 0.95)),
        ("CYL", (1.85, 0, 1.7), (0, 18, 0), (0.22, 0.22, 1.25)),
        ("CYL", (2.15, -0.32, 1.9), (15, 62, -10), (0.09, 0.09, 1.2)),
        ("CYL", (2.15, 0.32, 1.9), (-15, 62, 10), (0.09, 0.09, 1.2)),
        ("CYL", (0.85, -0.55, 1.0), (0, 0, 0), (0.28, 0.28, 1.0)),
        ("CYL", (0.85, 0.55, 1.0), (0, 0, 0), (0.28, 0.28, 1.0)),
        ("CYL", (-0.95, -0.5, 0.95), (0, 0, 0), (0.26, 0.26, 0.95)),
        ("CYL", (-0.95, 0.5, 0.95), (0, 0, 0), (0.26, 0.26, 0.95)),
    ]
    for idx, (pr, l, r, s) in enumerate(parts):
        o = add_mesh(f"Mam_{idx}", pr, loc=l, rot=r, scale=s, mat=mat)
        o.parent = p
    return p


def render_panel(name):
    out = os.path.join(OUT_DIR, f"{name}.png")
    bpy.context.scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(f"Rendered: {out}")


# ---------------------------------------------------------------------------
# SHOT 01 & SHOT 14: Dawn Savanna Grass Macro — Rock, Reaching Hand & Mammoths
# ---------------------------------------------------------------------------
def build_savanna_macro(closed_grip=False, out_name="S01_savanna_pickup"):
    scene = reset_scene()
    make_gradient_world(scene, (0.96, 0.58, 0.28, 1.0), (0.14, 0.22, 0.38, 1.0),
                        strength=0.95, sun_dir=(-0.6, 0.75, 0.16),
                        sun_col=(1.0, 0.74, 0.42, 1.0), sun_size=0.04, sun_intensity=5.5)
    ground_m = make_mat("SavannaSoil", (0.16, 0.12, 0.07, 1.0), rough=0.92)
    grass_m = make_mat("SavannaGrass", (0.26, 0.21, 0.09, 1.0), rough=0.72)
    add_mesh("Ground", "PLANE", loc=(0, 20, 0), scale=(160, 160, 1), mat=ground_m, smooth=False)

    # Pale grey hero rock cleanly on lower-left third
    add_pale_rock(loc=(-0.06, 0.0, 0.036), scale=1.25)

    # Natural grass clusters framing edges (leaving clear sightline to rock + distant mammoths)
    for i in range(55):
        ang = (i * 137.5) % 360
        rad = 0.14 + (i % 14) * 0.055
        gx = math.cos(math.radians(ang)) * rad
        gy = math.sin(math.radians(ang)) * rad + 0.15
        if -0.18 < gx < 0.22 and -0.25 < gy < 0.40:
            continue
        h = 0.14 + (i % 6) * 0.045
        add_mesh(f"G_{i}", "CONE", loc=(gx, gy, h * 0.45),
                 rot=(12 + (i % 14), (i % 12) - 6, ang),
                 scale=(0.006, 0.003, h), mat=grass_m, vertices=4)

    # Caveman weathered forearm & fingers reaching in from right
    skin_m = make_mat("HandSkin", (0.36, 0.22, 0.15, 1.0), rough=0.50, sss=0.5)
    dx = -0.055 if closed_grip else 0.0
    hand = bpy.data.objects.new("Hand", None)
    scene.collection.objects.link(hand)
    add_limb(hand, "Forearm", (0.48 + dx, -0.05, 0.14), (0.12 + dx, -0.01, 0.075), 0.036, skin_m)
    p = add_mesh("Palm", "SPHERE", loc=(0.08 + dx, -0.01, 0.068), rot=(0, 20, -10), scale=(0.052, 0.042, 0.024), mat=skin_m)
    p.parent = hand
    for fi, fy in enumerate([-0.028, -0.009, 0.010, 0.028]):
        add_limb(hand, f"Finger_{fi}", (0.06 + dx, fy, 0.068), (-0.01 + dx, fy * 1.1, 0.044), 0.010, skin_m)
    add_limb(hand, "Thumb", (0.06 + dx, -0.042, 0.056), (0.00 + dx, -0.048, 0.032), 0.012, skin_m)

    # Distant woolly mammoths clearly readable in golden dawn mist!
    add_silhouette_mammoth((-5.0, 28, 0), scale=1.35, yaw=-22)
    add_silhouette_mammoth((3.8, 36, 0), scale=1.15, yaw=-12)
    add_silhouette_mammoth((-1.2, 44, 0), scale=0.95, yaw=18)
    add_haze_band((0, 20, 3.0), (50, 6, 1), color=(0.95, 0.68, 0.42, 1.0), alpha=0.22)

    # Slight warm front fill so hand & rock texture read cleanly
    add_area_light(scene, "KeyRim", (-0.8, -0.6, 0.6), (-0.02, 0, 0.05), 14.0, (1.0, 0.78, 0.52), size=0.6)
    add_camera(scene, loc=(0.04, -0.92, 0.145), target=(0.02, 0.08, 0.115), lens=85.0, fstop=4.0)
    render_panel(out_name)


# ---------------------------------------------------------------------------
# SHOT 02: Caveman Close-Up Portrait — Framing Whole Head, Rim & Cold Breath
# ---------------------------------------------------------------------------
def shot_02():
    scene = reset_scene()
    make_gradient_world(scene, (0.92, 0.54, 0.26, 1.0), (0.11, 0.18, 0.32, 1.0),
                        strength=0.70, sun_dir=(-0.80, 0.45, 0.22),
                        sun_col=(1.0, 0.74, 0.42, 1.0), sun_size=0.04, sun_intensity=6.0)
    skin_m = make_mat("FaceSkin", (0.38, 0.23, 0.16, 1.0), rough=0.45, sss=0.65)
    hair_m = make_mat("FaceHair", (0.06, 0.04, 0.03, 1.0), rough=0.85)
    hide_m = make_mat("FaceHide", (0.18, 0.12, 0.08, 1.0), rough=0.90)
    eye_m = make_mat("EyeWet", (0.03, 0.02, 0.015, 1.0), rough=0.05)

    # Full cinematic bust properly framed in center-left third looking toward horizon right
    add_mesh("Shoulders", "SPHERE", loc=(-0.05, 0.06, -0.29), scale=(0.30, 0.17, 0.20), mat=hide_m)
    add_mesh("Neck", "CYL", loc=(-0.05, 0.02, -0.14), scale=(0.068, 0.072, 0.11), mat=skin_m)
    add_mesh("Cranium", "SPHERE", loc=(-0.05, 0.0, 0.05), scale=(0.102, 0.122, 0.132), mat=skin_m)
    add_mesh("BrowRidge", "SPHERE", loc=(-0.04, -0.092, 0.078), scale=(0.078, 0.032, 0.022), mat=skin_m)
    add_mesh("Nose", "CONE", loc=(-0.035, -0.120, 0.028), rot=(-70, 0, -10), scale=(0.020, 0.022, 0.040), mat=skin_m)
    add_mesh("Jaw", "SPHERE", loc=(-0.045, -0.03, -0.048), scale=(0.076, 0.092, 0.065), mat=skin_m)
    add_mesh("EarL", "SPHERE", loc=(-0.152, 0.005, 0.02), scale=(0.016, 0.026, 0.040), mat=skin_m)
    add_mesh("EarR", "SPHERE", loc=(0.052, 0.005, 0.02), scale=(0.016, 0.026, 0.040), mat=skin_m)
    add_mesh("EyeL", "SPHERE", loc=(-0.082, -0.098, 0.055), scale=(0.013, 0.011, 0.009), mat=eye_m)
    add_mesh("EyeR", "SPHERE", loc=(-0.010, -0.098, 0.055), scale=(0.013, 0.011, 0.009), mat=eye_m)
    add_mesh("HairCap", "SPHERE", loc=(-0.055, 0.025, 0.105), scale=(0.115, 0.132, 0.092), mat=hair_m)
    for i in range(12):
        a = -75 + i * 13
        add_mesh(f"HairLock_{i}", "CONE",
                 loc=(-0.055 + math.sin(math.radians(a)) * 0.11, 0.025 + math.cos(math.radians(a)) * 0.085, 0.01 - (i % 3) * 0.02),
                 rot=(174, (i - 6) * 2, 0), scale=(0.024, 0.020, 0.125), mat=hair_m)
    add_mesh("BeardMass", "SPHERE", loc=(-0.04, -0.068, -0.065), scale=(0.086, 0.082, 0.080), mat=hair_m)

    # Cold breath mist plume drifting softly into sunlit space on right
    breath_m = make_mat("ColdBreath", (0.90, 0.88, 0.86, 1.0), rough=1.0,
                        emission=(0.95, 0.82, 0.65, 1.0), emission_strength=0.45, alpha=0.18)
    for bi in range(6):
        add_mesh(f"Breath_{bi}", "SPHERE",
                 loc=(0.04 + bi * 0.055, -0.10, -0.03 + bi * 0.018),
                 scale=(0.032 + bi * 0.016, 0.022 + bi * 0.01, 0.024 + bi * 0.014), mat=breath_m)

    # Warm dawn key rim + subtle face bounce
    add_area_light(scene, "FaceFill", (0.5, -1.0, 0.15), (-0.05, 0, 0.03), 24.0, (1.0, 0.72, 0.44), size=1.0)
    add_camera(scene, loc=(0.24, -1.55, 0.04), target=(0.02, 0.0, 0.035), lens=100.0, fstop=2.8)
    render_panel("S02_caveman_portrait")


# ---------------------------------------------------------------------------
# SHOT 03: Caveman Full-Body 3/4 Front Throw — Full Figure + Rock + Arc in Frame
# ---------------------------------------------------------------------------
def shot_03():
    scene = reset_scene()
    make_gradient_world(scene, (0.96, 0.60, 0.30, 1.0), (0.14, 0.24, 0.42, 1.0),
                        strength=0.92, sun_dir=(-0.65, 0.65, 0.18),
                        sun_col=(1.0, 0.76, 0.44, 1.0), sun_size=0.04, sun_intensity=5.5)
    ground_m = make_mat("SavannaGnd", (0.20, 0.16, 0.09, 1.0), rough=0.92)
    skin_m = make_mat("CavSkin", (0.38, 0.24, 0.16, 1.0), rough=0.48, sss=0.5)
    hide_m = make_mat("CavHide", (0.20, 0.13, 0.08, 1.0), rough=0.88)
    hair_m = make_mat("CavHair", (0.06, 0.04, 0.03, 1.0), rough=0.85)
    add_mesh("Ground", "PLANE", loc=(0, 20, 0), scale=(160, 160, 1), mat=ground_m, smooth=False)

    # Connected anatomical maquette in full dynamic athletic throw facing 3/4 front-right!
    root = bpy.data.objects.new("CavemanThrow", None)
    scene.collection.objects.link(root)
    root.location = (-0.85, 0.0, 0.0)
    # Torso & hide tunic
    t = add_mesh("Torso", "CYL", loc=(0.0, 0.0, 1.12), rot=(6, 14, 0), scale=(0.20, 0.14, 0.32), mat=hide_m)
    t.parent = root
    pel = add_mesh("Pelvis", "SPHERE", loc=(-0.04, 0.0, 0.84), scale=(0.19, 0.15, 0.13), mat=hide_m)
    pel.parent = root
    # Head facing right-front toward release
    hd = add_mesh("Head", "SPHERE", loc=(0.10, -0.05, 1.56), scale=(0.11, 0.125, 0.135), mat=skin_m)
    hd.parent = root
    hr = add_mesh("Hair", "SPHERE", loc=(0.06, -0.02, 1.61), scale=(0.12, 0.13, 0.10), mat=hair_m)
    hr.parent = root
    bd = add_mesh("Beard", "SPHERE", loc=(0.13, -0.09, 1.48), scale=(0.08, 0.085, 0.07), mat=hair_m)
    bd.parent = root
    # Connected limbs (stride forward right, back foot pushing off left)
    add_limb(root, "LegFrontU", (0.04, -0.06, 0.82), (0.36, -0.14, 0.45), 0.078, skin_m)
    add_limb(root, "LegFrontL", (0.36, -0.14, 0.45), (0.42, -0.18, 0.02), 0.060, skin_m)
    add_limb(root, "LegBackU", (-0.12, 0.06, 0.82), (-0.42, 0.14, 0.42), 0.078, skin_m)
    add_limb(root, "LegBackL", (-0.42, 0.14, 0.42), (-0.64, 0.22, 0.03), 0.058, skin_m)
    # Left counterbalance arm tucked forward-low
    add_limb(root, "ArmLU", (-0.16, -0.06, 1.34), (-0.42, -0.10, 1.12), 0.055, skin_m)
    add_limb(root, "ArmLL", (-0.42, -0.10, 1.12), (-0.28, -0.22, 0.96), 0.046, skin_m)
    # Right throwing arm whipped high forward-right releasing the pale grey rock!
    add_limb(root, "ArmRU", (0.18, -0.04, 1.36), (0.42, -0.12, 1.62), 0.056, skin_m)
    add_limb(root, "ArmRL", (0.42, -0.12, 1.62), (0.66, -0.18, 1.84), 0.046, skin_m)

    rock_pos = Vector((-0.85, 0.0, 0.0)) + Vector((0.76, -0.20, 1.90))
    add_pale_rock(loc=rock_pos, scale=1.65)
    # Clean storyboard motion-arc beads leading toward right frame edge
    arc_m = make_mat("ThrowArc", (1.0, 0.95, 0.82, 1.0), emission=(1.0, 0.90, 0.65, 1.0), emission_strength=2.0, alpha=0.55)
    for k in range(9):
        t = (k + 1) / 9.0
        p = rock_pos + Vector((t * 1.95, t * 0.25, t * 0.42 - 0.16 * t * t))
        add_mesh(f"Arc_{k}", "SPHERE", loc=p, scale=(0.018, 0.018, 0.018), mat=arc_m)

    add_silhouette_mammoth((2.2, 26, 0), scale=1.1, yaw=-22)
    add_silhouette_mammoth((7.5, 34, 0), scale=0.95, yaw=-15)
    add_haze_band((0, 20, 3.0), (55, 6, 1), color=(0.95, 0.68, 0.42, 1.0), alpha=0.22)
    add_area_light(scene, "FrontKey", (1.2, -3.5, 2.2), (-0.4, 0, 1.2), 180.0, (1.0, 0.80, 0.54), size=2.0)

    # Low heroic 3/4 front camera — full body, face, hand, rock & arc all cleanly framed!
    add_camera(scene, loc=(0.35, -4.35, 1.15), target=(0.05, 0.0, 1.22), lens=35.0, fstop=4.0)
    render_panel("S03_caveman_throw")


# ---------------------------------------------------------------------------
# SHOT 04: Flint Spear — Standing Stone Wipe, Campfire Smoke & Pyramids
# ---------------------------------------------------------------------------
def shot_04():
    scene = reset_scene()
    make_gradient_world(scene, (0.94, 0.66, 0.36, 1.0), (0.18, 0.32, 0.52, 1.0),
                        strength=0.95, sun_dir=(-0.6, 0.7, 0.25),
                        sun_col=(1.0, 0.80, 0.52, 1.0), sun_size=0.03, sun_intensity=6.0)
    sand_m = make_mat("OchreGround", (0.45, 0.32, 0.18, 1.0), rough=0.9)
    stone_m = make_mat("Megalith", (0.24, 0.21, 0.18, 1.0), rough=0.88)
    flint_m = make_mat("KnappedFlint", (0.62, 0.60, 0.55, 1.0), rough=0.52)
    wood_m = make_mat("AshShaft", (0.24, 0.15, 0.08, 1.0), rough=0.8)
    pyr_m = make_mat("LimestonePyr", (0.66, 0.52, 0.35, 1.0), rough=0.85)
    add_mesh("Ground", "PLANE", loc=(0, 60, -2.5), scale=(220, 220, 1), mat=sand_m, smooth=False)

    add_mesh("StandingStoneFG", "CUBE", loc=(-1.45, -1.5, 0.4), rot=(4, -6, 12), scale=(0.40, 0.30, 2.8), mat=stone_m)
    for i in range(5):
        add_mesh(f"Megalith_{i}", "CUBE", loc=(-6 + i * 3.4, 18 + (i % 2) * 3, -0.5),
                 rot=(0, 0, i * 18), scale=(0.65, 0.48, 2.5 + (i % 3) * 0.4), mat=stone_m)

    add_mesh("PyramidMain", "CONE", loc=(18, 70, 5.5), rot=(0, 0, 45), scale=(18, 18, 13), mat=pyr_m, vertices=4, smooth=False)
    add_mesh("Pyramid2", "CONE", loc=(36, 92, 3.8), rot=(0, 0, 45), scale=(13, 13, 10), mat=pyr_m, vertices=4, smooth=False)

    add_point_light(scene, "Campfire", (-4.2, 10.0, -1.2), 1400, (1.0, 0.42, 0.12), radius=0.6)
    smoke_m = make_mat("CampSmoke", (0.76, 0.66, 0.55, 1.0), rough=1.0, alpha=0.14)
    for si in range(6):
        add_mesh(f"Smoke_{si}", "SPHERE", loc=(-4.0 + si * 0.55, 10.0 + si * 0.3, -1.0 + si * 0.8),
                 scale=(0.8 + si * 0.32, 0.7 + si * 0.25, 0.6 + si * 0.22), mat=smoke_m)

    add_mesh("SpearShaft", "CYL", loc=(-0.15, 0.5, 0.42), rot=(0, 82, 14), scale=(0.022, 0.022, 0.95), mat=wood_m)
    add_mesh("SpearFlint", "CONE", loc=(0.88, 0.76, 0.56), rot=(0, 82, 14), scale=(0.052, 0.020, 0.24), mat=flint_m, vertices=6)

    add_camera(scene, loc=(0.25, -2.85, 0.48), target=(0.35, 0.65, 0.50), lens=40.0, fstop=2.8)
    render_panel("S04_flint_spear_pyramids")


# ---------------------------------------------------------------------------
# SHOT 05: Medieval Siege — Castle Keep, Windmills, Banners & Burning Arrows
# ---------------------------------------------------------------------------
def shot_05():
    scene = reset_scene()
    make_gradient_world(scene, (0.50, 0.54, 0.58, 1.0), (0.16, 0.21, 0.28, 1.0),
                        strength=0.90, sun_dir=(-0.5, 0.4, 0.40),
                        sun_col=(0.95, 0.86, 0.74, 1.0), sun_size=0.12, sun_intensity=3.8)
    hill_m = make_mat("SiegeHill", (0.14, 0.17, 0.11, 1.0), rough=0.92)
    castle_m = make_mat("CastleStone", (0.28, 0.27, 0.25, 1.0), rough=0.88)
    wood_m = make_mat("MillWood", (0.22, 0.16, 0.10, 1.0), rough=0.85)
    banner_m = make_mat("BannerRed", (0.62, 0.10, 0.08, 1.0), rough=0.75)
    fire_m = make_mat("FireArrow", (1.0, 0.50, 0.10, 1.0), emission=(1.0, 0.48, 0.08, 1.0), emission_strength=14.0)
    add_mesh("Ground", "PLANE", loc=(0, 50, -6.5), scale=(240, 240, 1), mat=hill_m, smooth=False)

    # Medieval Castle Keep & flanking towers clearly framed on right ridge
    add_mesh("Keep", "CUBE", loc=(12.5, 52, -0.5), scale=(4.0, 3.2, 6.2), mat=castle_m, smooth=False)
    for tx, ty, th in [(7.5, 49, 7.6), (17.5, 49, 7.6), (12.5, 46, 4.2)]:
        add_mesh(f"Tower_{tx}", "CYL", loc=(tx, ty, th * 0.5 - 4.8), scale=(1.35, 1.35, th), mat=castle_m)
    # Turning Windmill clearly framed on left ridge!
    add_mesh("MillBody", "CONE", loc=(-12.5, 48, -1.8), scale=(1.8, 1.8, 5.2), mat=castle_m)
    for b in range(4):
        add_mesh(f"Sail_{b}", "CUBE", loc=(-12.5, 46.0, 1.4), rot=(0, b * 90 + 28, 0), scale=(0.30, 0.06, 3.6), mat=wood_m)
    # Flapping siege banners
    for bx in [-4.5, 0.5, 5.5]:
        add_mesh(f"Pole_{bx}", "CYL", loc=(bx, 28, -3.5), scale=(0.06, 0.06, 3.2), mat=wood_m)
        add_mesh(f"Ban_{bx}", "PLANE", loc=(bx + 0.65, 28, -0.9), rot=(90, 0, 12), scale=(0.75, 0.30, 1), mat=banner_m)

    # Arcing volley of burning arrows across midground sky
    for k in range(14):
        ax = -7.5 + k * 1.45
        ay = 20.0 + (k % 4) * 3.5
        az = -0.6 + math.sin(k * 0.5) * 2.0
        add_mesh(f"BurnArr_{k}", "CYL", loc=(ax, ay, az), rot=(0, 74, 18), scale=(0.024, 0.024, 0.42), mat=fire_m)

    # Hero feathered arrow slicing across foreground-left toward castle
    shaft_m = make_mat("ArrowWood", (0.28, 0.19, 0.11, 1.0), rough=0.72)
    steel_m = make_mat("BodkinSteel", (0.55, 0.58, 0.62, 1.0), rough=0.25, metallic=0.92)
    fletch_m = make_mat("Fletch", (0.76, 0.74, 0.70, 1.0), rough=0.82)
    add_mesh("HeroArrow", "CYL", loc=(-0.22, 0.45, 0.24), rot=(0, 78, 12), scale=(0.011, 0.011, 0.58), mat=shaft_m)
    add_mesh("HeroBodkin", "CONE", loc=(0.38, 0.57, 0.36), rot=(0, 78, 12), scale=(0.022, 0.022, 0.095), mat=steel_m, vertices=4)
    add_mesh("Fletch1", "CUBE", loc=(-0.72, 0.35, 0.14), rot=(0, 78, 12), scale=(0.045, 0.004, 0.12), mat=fletch_m)
    add_mesh("Fletch2", "CUBE", loc=(-0.72, 0.35, 0.14), rot=(0, 78, 12), scale=(0.004, 0.045, 0.12), mat=fletch_m)

    add_camera(scene, loc=(-0.45, -2.05, 0.22), target=(0.20, 1.2, 0.30), lens=50.0, fstop=3.5)
    render_panel("S05_medieval_siege_arrow")


# ---------------------------------------------------------------------------
# SHOT 06: Cast-Iron Cannonball Between Two Firing Warships
# ---------------------------------------------------------------------------
def shot_06():
    scene = reset_scene()
    make_gradient_world(scene, (0.34, 0.40, 0.46, 1.0), (0.09, 0.13, 0.19, 1.0),
                        strength=0.75, sun_dir=(-0.4, 0.5, 0.3),
                        sun_col=(0.88, 0.85, 0.80, 1.0), sun_size=0.14, sun_intensity=2.8)
    sea_m = make_mat("StormSea", (0.03, 0.06, 0.09, 1.0), rough=0.16)
    hull_m = make_mat("ShipTimber", (0.14, 0.09, 0.06, 1.0), rough=0.82)
    sail_m = make_mat("WetSail", (0.64, 0.60, 0.54, 1.0), rough=0.85)
    iron_m = make_mat("CastIronBall", (0.11, 0.11, 0.12, 1.0), rough=0.42, metallic=0.85)
    smoke_m = make_mat("CannonSmoke", (0.80, 0.78, 0.76, 1.0), rough=1.0, alpha=0.20)
    add_mesh("Sea", "PLANE", loc=(0, 20, -3.5), scale=(200, 200, 1), mat=sea_m, smooth=False)

    for side, sx in [("L", -8.8), ("R", 9.6)]:
        add_mesh(f"Hull_{side}", "CUBE", loc=(sx, 14, -1.6), rot=(0, 0, -8 if side == "L" else 8), scale=(3.0, 14.0, 2.6), mat=hull_m)
        for my in [7, 14, 21]:
            add_mesh(f"Mast_{side}_{my}", "CYL", loc=(sx, my, 5.0), scale=(0.24, 0.24, 8.0), mat=hull_m)
            add_mesh(f"Sail_{side}_{my}", "CUBE", loc=(sx + (1.4 if side == "L" else -1.4), my, 5.5),
                     rot=(0, 0, -10 if side == "L" else 10), scale=(0.12, 2.8, 3.6), mat=sail_m)

    add_point_light(scene, "BroadsideFlashL", (-4.4, 9.0, 0.2), 16000, (1.0, 0.45, 0.12), radius=0.9)
    add_point_light(scene, "BroadsideFlashR", (5.2, 16.0, 0.4), 12000, (1.0, 0.48, 0.14), radius=0.9)
    for k in range(8):
        add_mesh(f"CSmoke_{k}", "SPHERE", loc=(-3.8 + (k % 3) * 1.1, 7.0 + k * 1.2, -0.4 + (k % 4) * 0.7),
                 scale=(1.4 + (k % 3) * 0.4, 1.2, 1.1), mat=smoke_m)

    add_mesh("Cannonball", "SPHERE", loc=(0.35, 0.85, 0.22), scale=(0.14, 0.14, 0.14), mat=iron_m)
    add_camera(scene, loc=(-0.15, -2.1, 0.08), target=(0.25, 1.2, 0.24), lens=32.0, fstop=2.8, roll=-5.0)
    render_panel("S06_warships_cannonball")


# ---------------------------------------------------------------------------
# SHOT 07: Extreme Macro Bullet (Left Third) + Rainy Industrial City & Steam Train
# ---------------------------------------------------------------------------
def shot_07():
    scene = reset_scene()
    make_gradient_world(scene, (0.20, 0.25, 0.32, 1.0), (0.05, 0.08, 0.12, 1.0),
                        strength=0.70, sun_dir=(-0.3, 0.4, 0.5),
                        sun_col=(0.65, 0.75, 0.88, 1.0), sun_size=0.25, sun_intensity=2.0)
    brick_m = make_mat("WetBrick", (0.15, 0.10, 0.09, 1.0), rough=0.28)
    iron_m = make_mat("ViaductIron", (0.10, 0.10, 0.12, 1.0), rough=0.35, metallic=0.8)
    brass_m = make_mat("BulletCopper", (0.78, 0.48, 0.24, 1.0), rough=0.20, metallic=0.95)
    bulb_m = make_mat("FirstBulb", (1.0, 0.68, 0.24, 1.0), emission=(1.0, 0.62, 0.18, 1.0), emission_strength=28.0)
    steam_m = make_mat("TrainSteam", (0.78, 0.82, 0.86, 1.0), rough=1.0, alpha=0.24)
    rain_m = make_mat("RainStreak", (0.75, 0.82, 0.90, 1.0), emission=(0.75, 0.82, 0.90, 1.0), emission_strength=2.5, alpha=0.35)

    # Brick viaduct + steam locomotive + smokestacks framed cleanly on center-right!
    add_mesh("Viaduct", "CUBE", loc=(2.0, 22, -2.8), scale=(34, 2.2, 1.6), mat=brick_m, smooth=False)
    add_mesh("TrainLoco", "CYL", loc=(2.8, 21.0, -0.3), rot=(0, 90, 0), scale=(0.95, 0.95, 3.2), mat=iron_m)
    add_mesh("TrainStack", "CYL", loc=(0.4, 21.0, 1.1), scale=(0.30, 0.30, 1.1), mat=iron_m)
    add_mesh("TrainCars", "CUBE", loc=(11.0, 21.0, -0.1), scale=(5.2, 1.0, 1.1), mat=iron_m, smooth=False)
    for fi, fx in enumerate([-6, 0, 5.5, 11.5, 17]):
        add_mesh(f"Fact_{fi}", "CUBE", loc=(fx, 32 + (fi % 2) * 4, 0.5), scale=(2.8, 2.5, 5.5 + (fi % 3) * 1.8), mat=brick_m, smooth=False)
        add_mesh(f"Stack_{fi}", "CYL", loc=(fx + 1.4, 33, 6.2), scale=(0.42, 0.42, 5.5), mat=brick_m)
    # Warm glowing first tungsten light bulbs in factory windows & viaduct lamps
    for lx, lz in [(-3.5, 0.4), (0.8, 0.6), (3.8, -0.3), (7.0, 0.8), (10.5, 0.4), (14.0, 1.0)]:
        add_mesh(f"Bulb_{lx}", "SPHERE", loc=(lx, 18.0, lz), scale=(0.18, 0.18, 0.18), mat=bulb_m)
        add_point_light(scene, f"BL_{lx}", (lx, 16.5, lz), 550, (1.0, 0.62, 0.22), radius=0.35)

    # Pressurized white steam wall rising from locomotive stack (Transition T5!)
    for si in range(6):
        add_mesh(f"TSteam_{si}", "SPHERE", loc=(0.6 + si * 0.45, 19.5 - si * 0.8, 1.8 + si * 0.9),
                 scale=(1.4 + si * 0.32, 1.2, 1.1), mat=steam_m)

    # Sagging telegraph wires slashing diagonally across midground
    for wz in [0.9, 1.35, 1.8]:
        add_mesh(f"Wire_{wz}", "CYL", loc=(2.0, 9.0, wz), rot=(0, 90, 5), scale=(0.014, 0.014, 16.0), mat=iron_m)
    # Rain streaks in midground
    for ri in range(18):
        add_mesh(f"Rain_{ri}", "CYL", loc=(-0.5 + ri * 0.18, 2.5 + (ri % 4), -0.4 + (ri % 5) * 0.25),
                 rot=(0, 12, 0), scale=(0.002, 0.002, 0.14), mat=rain_m)

    # GIANT-IN-FRAME Extreme Macro Bullet dominating left-lower third (leaving right 60% clear for city!)
    add_mesh("BulletBody", "CYL", loc=(-0.18, 0.0, -0.025), rot=(0, 88, 14), scale=(0.032, 0.032, 0.075), mat=brass_m)
    add_mesh("BulletNose", "CONE", loc=(-0.055, 0.032, -0.020), rot=(0, 88, 14), scale=(0.032, 0.032, 0.068), mat=brass_m)
    add_area_light(scene, "BulletRim", (0.10, -0.35, 0.28), (-0.12, 0, -0.02), 18.0, (1.0, 0.72, 0.36), size=0.35)

    add_camera(scene, loc=(0.18, -1.05, 0.05), target=(0.06, 0.10, 0.02), lens=100.0, fstop=3.2)
    render_panel("S07_macro_bullet_industrial")


# ---------------------------------------------------------------------------
# SHOT 08: Propeller Fighter Banking Out of Clouds (3/4 High Quarter + Biplane + Airship)
# ---------------------------------------------------------------------------
def shot_08():
    scene = reset_scene()
    make_gradient_world(scene, (0.76, 0.84, 0.94, 1.0), (0.11, 0.27, 0.58, 1.0),
                        strength=1.0, sun_dir=(0.65, 0.55, 0.52),
                        sun_col=(1.0, 0.92, 0.78, 1.0), sun_size=0.035, sun_intensity=6.5)
    cloud_m = make_mat("Cumulus", (0.94, 0.95, 0.97, 1.0), rough=0.95, sss=0.45)
    alu_m = make_mat("FighterAlu", (0.44, 0.48, 0.46, 1.0), rough=0.28, metallic=0.80)
    canopy_m = make_mat("Canopy", (0.10, 0.18, 0.25, 1.0), rough=0.06, metallic=0.2)
    airship_m = make_mat("AirshipSilver", (0.76, 0.78, 0.80, 1.0), rough=0.35, metallic=0.65)
    prop_m = make_mat("PropDisc", (0.12, 0.12, 0.12, 1.0), rough=0.4, alpha=0.28)

    # Bright sunlit cumulus cloud bank below
    for i in range(20):
        add_mesh(f"Cloud_{i}", "SPHERE",
                 loc=(-16 + (i % 6) * 6.5, 4 + (i // 6) * 8.0, -3.5 - (i % 3) * 0.9),
                 scale=(4.6 + (i % 3), 3.8, 2.2), mat=cloud_m)

    # Colossal silver rigid airship cruising upper-left sky!
    add_mesh("Airship", "SPHERE", loc=(-14, 42, 8.2), rot=(0, 6, -15), scale=(10.5, 2.2, 2.2), mat=airship_m)
    add_mesh("AirshipFin", "CUBE", loc=(-22, 44, 9.0), scale=(2.0, 0.15, 2.5), mat=airship_m)

    # Early wooden biplane banking right!
    add_mesh("BiplaneFus", "CYL", loc=(7.8, 18, 2.8), rot=(0, 84, 24), scale=(0.24, 0.24, 1.7), mat=alu_m)
    add_mesh("BiWing1", "CUBE", loc=(7.8, 18, 3.3), rot=(18, 0, 24), scale=(0.45, 2.4, 0.06), mat=alu_m)
    add_mesh("BiWing2", "CUBE", loc=(7.8, 18, 2.5), rot=(18, 0, 24), scale=(0.45, 2.4, 0.06), mat=alu_m)

    # Hero WWII inline propeller fighter climbing & banking cleanly 3/4 toward camera-right!
    fp = bpy.data.objects.new("PropFighter", None)
    scene.collection.objects.link(fp)
    fp.location = (-0.6, 6.2, 0.4)
    fp.rotation_euler = (math.radians(22), math.radians(-22), math.radians(-24))
    for n, pr, l, r, s, m in [
        ("Fuselage", "CYL", (0, 0, 0), (0, 90, 0), (0.38, 0.34, 2.3), alu_m),
        ("Nose", "CONE", (2.7, 0, 0), (0, 90, 0), (0.34, 0.34, 0.65), alu_m),
        ("Canopy", "SPHERE", (0.2, 0, 0.36), (0, 0, 0), (0.75, 0.24, 0.22), canopy_m),
        ("Wings", "CUBE", (0.5, 0, -0.06), (0, 0, 0), (0.82, 3.9, 0.08), alu_m),
        ("TailH", "CUBE", (-2.1, 0, 0.14), (0, 0, 0), (0.36, 1.35, 0.06), alu_m),
        ("TailV", "CUBE", (-2.15, 0, 0.62), (0, 0, 0), (0.45, 0.06, 0.68), alu_m),
        ("Prop", "CYL", (3.15, 0, 0), (0, 90, 0), (1.05, 1.05, 0.02), prop_m),
    ]:
        o = add_mesh(n, pr, loc=l, rot=r, scale=s, mat=m)
        o.parent = fp

    add_camera(scene, loc=(2.6, -1.8, 1.8), target=(-0.2, 6.5, 0.8), lens=28.0, fstop=4.0, roll=6.0)
    render_panel("S08_prop_fighter_clouds")


# ---------------------------------------------------------------------------
# SHOT 09A: Climbing Liquid-Fuel Rocket — Full Fuselage + Mach-Diamond Plume + Sun Glare
# ---------------------------------------------------------------------------
def shot_09a():
    scene = reset_scene()
    make_gradient_world(scene, (0.36, 0.56, 0.80, 1.0), (0.02, 0.05, 0.15, 1.0),
                        strength=0.90, sun_dir=(0.45, 0.75, 0.42),
                        sun_col=(1.0, 0.94, 0.82, 1.0), sun_size=0.05, sun_intensity=7.5)
    body_m = make_mat("RocketSkin", (0.84, 0.85, 0.87, 1.0), rough=0.28, metallic=0.4)
    fin_m = make_mat("RocketFin", (0.14, 0.15, 0.17, 1.0), rough=0.4, metallic=0.7)
    plume_m = make_mat("MachPlume", (1.0, 0.72, 0.28, 1.0), emission=(1.0, 0.65, 0.22, 1.0), emission_strength=28.0, alpha=0.82)
    sun_disc_m = make_mat("SunGlare", (1.0, 0.94, 0.80, 1.0), emission=(1.0, 0.90, 0.72, 1.0), emission_strength=20.0)

    add_mesh("SunGlare", "SPHERE", loc=(5.5, 42, 9.5), scale=(2.2, 2.2, 2.2), mat=sun_disc_m)

    rp = bpy.data.objects.new("ClimbRocket", None)
    scene.collection.objects.link(rp)
    rp.location = (0.0, 7.0, 0.8)
    rp.rotation_euler = (math.radians(-10), math.radians(34), 0)
    for n, pr, l, r, s, m in [
        ("Body", "CYL", (0, 0, 0), (0, 0, 0), (0.34, 0.34, 2.2), body_m),
        ("Nose", "CONE", (0, 0, 2.8), (0, 0, 0), (0.34, 0.34, 0.82), body_m),
        ("Fin1", "CUBE", (0.52, 0, -1.7), (0, 18, 0), (0.42, 0.04, 0.62), fin_m),
        ("Fin2", "CUBE", (-0.52, 0, -1.7), (0, -18, 0), (0.42, 0.04, 0.62), fin_m),
        ("Plume", "CONE", (0, 0, -4.1), (180, 0, 0), (0.38, 0.38, 2.3), plume_m),
    ]:
        o = add_mesh(n, pr, loc=l, rot=r, scale=s, mat=m)
        o.parent = rp

    add_point_light(scene, "PlumeGlow", (-1.8, 6.0, -2.5), 7500, (1.0, 0.65, 0.25), radius=0.8)
    add_camera(scene, loc=(-2.8, -4.8, -1.2), target=(0.4, 7.0, 0.6), lens=35.0, fstop=4.0)
    render_panel("S09A_climbing_rocket")


# ---------------------------------------------------------------------------
# SHOT 09B: Supersonic Jet Racing Low Through Rain-Slicked Neon Night City
# ---------------------------------------------------------------------------
def shot_09b():
    scene = reset_scene()
    make_gradient_world(scene, (0.04, 0.07, 0.13, 1.0), (0.01, 0.02, 0.04, 1.0), strength=0.6)
    tower_m = make_mat("TowerDark", (0.06, 0.07, 0.10, 1.0), rough=0.20, metallic=0.65)
    jet_m = make_mat("StealthJet", (0.14, 0.16, 0.19, 1.0), rough=0.24, metallic=0.82)
    cyan_m = make_mat("ScreenCyan", (0.08, 0.72, 0.95, 1.0), emission=(0.08, 0.75, 1.0, 1.0), emission_strength=6.5)
    amber_m = make_mat("ScreenAmber", (1.0, 0.42, 0.10, 1.0), emission=(1.0, 0.42, 0.10, 1.0), emission_strength=6.5)
    mag_m = make_mat("ScreenMag", (0.95, 0.18, 0.48, 1.0), emission=(0.95, 0.18, 0.48, 1.0), emission_strength=6.0)
    ab_m = make_mat("Afterburner", (1.0, 0.55, 0.18, 1.0), emission=(1.0, 0.58, 0.18, 1.0), emission_strength=32.0)

    mats = [cyan_m, amber_m, mag_m]
    for side in [-1, 1]:
        for iy in range(7):
            bx = side * (9.5 + (iy % 2) * 2.5)
            by = 4.0 + iy * 8.5
            bh = 16.0 + (iy % 3) * 6.0
            add_mesh(f"Bldg_{side}_{iy}", "CUBE", loc=(bx, by, bh * 0.3 - 8.0), scale=(3.5, 3.2, bh), mat=tower_m, smooth=False)
            scr_m = mats[(iy + (1 if side > 0 else 0)) % 3]
            add_mesh(f"Scr_{side}_{iy}", "PLANE", loc=(bx - side * 3.58, by, -1.0 + (iy % 3) * 2.8),
                     rot=(90, 0, 90 if side > 0 else -90), scale=(2.0, 3.6, 1), mat=scr_m)
    for tx in [-3.2, -1.2, 1.2, 3.2]:
        tm = amber_m if tx < 0 else cyan_m
        add_mesh(f"Traffic_{tx}", "CYL", loc=(tx, 26, -8.5), rot=(90, 0, 0), scale=(0.08, 0.08, 28.0), mat=tm)
    for dx, dy, dz in [(-3.8, 11, 2.2), (4.2, 15, 1.4), (-2.5, 19, 3.5)]:
        add_mesh(f"Drone_{dx}", "SPHERE", loc=(dx, dy, dz), scale=(0.28, 0.28, 0.12), mat=jet_m)
        add_mesh(f"DLight_{dx}", "SPHERE", loc=(dx, dy, dz - 0.12), scale=(0.08, 0.08, 0.08), mat=cyan_m)

    jp = bpy.data.objects.new("NightJet", None)
    scene.collection.objects.link(jp)
    jp.location = (0.3, 5.8, -0.1)
    jp.rotation_euler = (math.radians(-4), math.radians(-18), math.radians(-6))
    for n, pr, l, r, s, m in [
        ("Fus", "CONE", (0, 0, 0), (-90, 0, 0), (0.55, 0.35, 3.2), jet_m),
        ("DeltaW", "CONE", (0, -0.4, -0.05), (-90, 0, 0), (2.4, 0.08, 1.8), jet_m),
        ("TailL", "CUBE", (-0.55, -2.2, 0.45), (0, -22, 0), (0.06, 0.65, 0.55), jet_m),
        ("TailR", "CUBE", (0.55, -2.2, 0.45), (0, 22, 0), (0.06, 0.65, 0.55), jet_m),
        ("AB_L", "CONE", (-0.30, -3.5, 0.0), (90, 0, 0), (0.20, 0.20, 1.0), ab_m),
        ("AB_R", "CONE", (0.30, -3.5, 0.0), (90, 0, 0), (0.20, 0.20, 1.0), ab_m),
    ]:
        o = add_mesh(n, pr, loc=l, rot=r, scale=s, mat=m)
        o.parent = jp

    add_point_light(scene, "ABLight", (0.3, 1.5, -0.1), 9000, (1.0, 0.55, 0.18), radius=0.6)
    add_point_light(scene, "NeonFill", (-5.5, 6.0, 2.0), 5000, (0.15, 0.78, 1.0), radius=1.5)
    add_camera(scene, loc=(-1.2, -2.0, -0.5), target=(0.4, 6.8, 0.1), lens=24.0, fstop=2.8, roll=10.0)
    render_panel("S09B_night_city_jet")


# ---------------------------------------------------------------------------
# SHOT 10: Colossal Saturn V — Stage Separation, ISS & Black Marble Earth Lights
# ---------------------------------------------------------------------------
def shot_10():
    scene = reset_scene()
    make_gradient_world(scene, (0.002, 0.004, 0.008, 1.0), (0.001, 0.001, 0.003, 1.0),
                        strength=0.35, sun_dir=(-0.75, -0.45, 0.45),
                        sun_col=(1.0, 0.98, 0.95, 1.0), sun_size=0.01, sun_intensity=7.5)
    white_m = make_mat("SaturnWhite", (0.86, 0.86, 0.84, 1.0), rough=0.35)
    black_m = make_mat("SaturnBlack", (0.05, 0.05, 0.06, 1.0), rough=0.45)
    earth_m = make_mat("EarthNight", (0.012, 0.025, 0.06, 1.0), rough=0.65)
    limb_m = make_mat("AtmoLimb", (0.18, 0.55, 1.0, 1.0), emission=(0.18, 0.55, 1.0, 1.0), emission_strength=3.5, alpha=0.22)
    city_m = make_mat("CityGlow", (1.0, 0.72, 0.28, 1.0), emission=(1.0, 0.70, 0.25, 1.0), emission_strength=16.0)
    solar_m = make_mat("ISSSolar", (0.62, 0.42, 0.14, 1.0), rough=0.2, metallic=0.88)
    fire_m = make_mat("StageSep", (1.0, 0.60, 0.20, 1.0), emission=(1.0, 0.58, 0.18, 1.0), emission_strength=28.0)

    # Dark curved Earth night-side limb with glowing gold city-light webs
    add_mesh("Earth", "SPHERE", loc=(0, 82, -78), scale=(84, 84, 84), mat=earth_m, segments=64, ring_count=32)
    add_mesh("AtmoHalo", "SPHERE", loc=(0, 82, -78), scale=(84.9, 84.9, 84.9), mat=limb_m, segments=64, ring_count=32)
    for ci in range(36):
        cx = -28 + (ci * 6.7) % 56
        cz = 3.2 - (cx * cx) * 0.008 - (ci % 4) * 1.4
        add_mesh(f"City_{ci}", "SPHERE", loc=(cx, 42, cz), scale=(0.35 + (ci % 3) * 0.2, 0.2, 0.10), mat=city_m)

    # Saturn V upper stages ascending + S-IC lower stage detaching & tumbling toward FG left!
    add_mesh("S_II", "CYL", loc=(2.8, 12.0, 2.8), rot=(0, 52, 8), scale=(0.90, 0.90, 3.0), mat=white_m)
    add_mesh("S_II_Band", "CYL", loc=(1.3, 11.7, 1.6), rot=(0, 52, 8), scale=(0.93, 0.93, 0.52), mat=black_m)
    add_mesh("ApolloCM", "CONE", loc=(5.7, 12.5, 5.1), rot=(0, 52, 8), scale=(0.60, 0.60, 1.10), mat=white_m)
    add_mesh("S_IC_Sep", "CYL", loc=(-2.2, 7.2, -0.6), rot=(8, 42, -12), scale=(0.96, 0.96, 2.6), mat=white_m)
    add_mesh("SepFlash", "SPHERE", loc=(0.2, 9.8, 0.9), scale=(0.45, 0.45, 0.45), mat=fire_m)

    # ISS in left orbit
    add_mesh("ISS_Truss", "CYL", loc=(-9.5, 26, 4.8), rot=(0, 90, 12), scale=(0.12, 0.12, 4.0), mat=white_m)
    for sx in [-12.2, -11.2, -7.8, -6.8]:
        add_mesh(f"ISS_Sol_{sx}", "CUBE", loc=(sx, 26, 4.8), rot=(20, 0, 12), scale=(0.38, 0.04, 1.8), mat=solar_m)

    add_point_light(scene, "SepLight", (0.2, 9.0, 0.9), 8000, (1.0, 0.62, 0.25), radius=0.8)
    add_camera(scene, loc=(-1.8, -4.5, -0.6), target=(0.8, 12.0, 1.8), lens=35.0, fstop=5.6)
    render_panel("S10_saturnv_stage_sep")


# ---------------------------------------------------------------------------
# SHOT 11: Interstellar Starship — Sleek Ion Rings & Relativistic 3D Light-Speed
# ---------------------------------------------------------------------------
def shot_11():
    scene = reset_scene()
    make_gradient_world(scene, (0.001, 0.002, 0.006, 1.0), (0.0, 0.001, 0.003, 1.0),
                        strength=0.3, sun_dir=(-0.6, -0.5, 0.6),
                        sun_col=(0.82, 0.92, 1.0, 1.0), sun_size=0.02, sun_intensity=5.0)
    hull_m = make_mat("StarshipHull", (0.16, 0.18, 0.22, 1.0), rough=0.22, metallic=0.88)
    ring_m = make_mat("IonRing", (0.25, 0.78, 1.0, 1.0), emission=(0.25, 0.80, 1.0, 1.0), emission_strength=14.0)
    streak_m = make_mat("StarStreak", (0.78, 0.90, 1.0, 1.0), emission=(0.82, 0.92, 1.0, 1.0), emission_strength=18.0)

    # Radial 3D relativistic star-streaks rushing past starship!
    for i in range(110):
        ang = i * 2.39996
        rad = 2.8 + (i % 12) * 1.3
        sx = math.cos(ang) * rad
        sz = math.sin(ang) * rad
        sy = 7.0 + (i % 7) * 5.2
        add_mesh(f"Streak_{i}", "CYL", loc=(sx, sy, sz), rot=(90, 0, 0),
                 scale=(0.015, 0.015, 2.2 + (i % 5) * 1.5), mat=streak_m)

    # Sleek hard-sci-fi interstellar starship with razor-thin glowing cyan drive rings
    sp = bpy.data.objects.new("Starship", None)
    scene.collection.objects.link(sp)
    sp.location = (0.0, 7.2, 0.0)
    sp.rotation_euler = (math.radians(5), math.radians(-16), math.radians(12))
    for n, pr, l, r, s, m, kw in [
        ("Spine", "CYL", (0, 0, 0), (90, 0, 0), (0.34, 0.26, 3.8), hull_m, {}),
        ("Bow", "CONE", (0, 4.4, 0), (-90, 0, 0), (0.50, 0.24, 1.4), hull_m, {}),
        ("RadiatorL", "CUBE", (-1.45, -0.6, 0), (0, 0, 0), (1.05, 1.8, 0.05), hull_m, {}),
        ("RadiatorR", "CUBE", (1.45, -0.6, 0), (0, 0, 0), (1.05, 1.8, 0.05), hull_m, {}),
        ("Ring1", "TORUS", (0, -1.6, 0), (90, 0, 0), (1.0, 1.0, 1.0), ring_m, {"major_radius": 1.35, "minor_radius": 0.045}),
        ("Ring2", "TORUS", (0, -2.7, 0), (90, 0, 0), (1.0, 1.0, 1.0), ring_m, {"major_radius": 1.08, "minor_radius": 0.040}),
    ]:
        o = add_mesh(n, pr, loc=l, rot=r, scale=s, mat=m, **kw)
        o.parent = sp

    add_point_light(scene, "DriveGlow", (0, 3.5, 0), 8000, (0.30, 0.80, 1.0), radius=1.0)
    add_camera(scene, loc=(-1.6, -2.2, -0.5), target=(0.0, 7.5, 0.1), lens=24.0, fstop=2.8)
    render_panel("S11_starship_lightspeed")


# ---------------------------------------------------------------------------
# SHOT 12: Silent Ringed Exoplanet — Crisp Side-Lit Astronaut + Giant Ringed Planet
# ---------------------------------------------------------------------------
def shot_12():
    scene = reset_scene()
    # Sun from camera-left-front so BOTH ringed gas giant AND astronaut's front/visor/rock are crisply lit!
    make_gradient_world(scene, (0.002, 0.002, 0.005, 1.0), (0.0, 0.0, 0.001, 1.0),
                        strength=0.12, sun_dir=(0.62, -0.68, 0.38),
                        sun_col=(1.0, 0.96, 0.90, 1.0), sun_size=0.015, sun_intensity=8.0)
    regolith_m = make_mat("AlienRegolith", (0.24, 0.23, 0.24, 1.0), rough=0.94)
    planet_m = make_mat("RingedGiant", (0.62, 0.52, 0.40, 1.0), rough=0.82)
    ring_m = make_mat("PlanetRings", (0.80, 0.74, 0.64, 1.0), rough=0.72, alpha=0.68)
    star_m = make_mat("StarPt", (1, 1, 1, 1), emission=(1, 1, 1, 1), emission_strength=15.0)
    suit_w = make_mat("SuitWhite", (0.82, 0.81, 0.78, 1.0), rough=0.52)
    suit_g = make_mat("SuitJoint", (0.26, 0.28, 0.30, 1.0), rough=0.62)
    visor_m = make_mat("GoldVisor", (0.90, 0.62, 0.18, 1.0), rough=0.05, metallic=0.96)

    add_mesh("Ground", "PLANE", loc=(0, 30, 0), scale=(180, 180, 1), mat=regolith_m, smooth=False)
    for rx, ry, rs in [(-4.0, 6.5, 0.75), (4.5, 11, 1.15), (-8, 22, 2.2), (10, 26, 2.6)]:
        add_mesh(f"ARock_{rx}", "ICO", loc=(rx, ry, rs * 0.38), scale=(rs, rs * 0.8, rs * 0.55), mat=regolith_m, subdivisions=2)

    # Colossal sunlit ringed gas giant hanging in upper-right black starfield sky!
    add_mesh("GasGiant", "SPHERE", loc=(24, 145, 28), scale=(24, 24, 24), mat=planet_m, segments=64, ring_count=32)
    add_mesh("GasRings", "TORUS", loc=(24, 145, 28), rot=(72, -22, 0), scale=(1.0, 1.0, 0.08),
             mat=ring_m, major_radius=44, minor_radius=8.0)
    for i in range(48):
        sx = -90 + (i * 23.7) % 180
        sz = 14 + (i * 11.3) % 60
        add_mesh(f"Star_{i}", "SPHERE", loc=(sx, 200, sz), scale=(0.14, 0.14, 0.14), mat=star_m)

    # Astronaut kneeling 3/4 front-facing on left third — gold visor, gloved hand & pale grey rock clearly visible!
    root = bpy.data.objects.new("Astronaut", None)
    scene.collection.objects.link(root)
    root.location = (-0.95, 2.6, 0.0)
    root.rotation_euler = (0, 0, math.radians(26))
    for n, pr, l, r, s, m in [
        ("PLSS", "CUBE", (-0.16, 0.18, 0.96), (14, 0, 8), (0.24, 0.16, 0.34), suit_w),
        ("Torso", "CYL", (0.0, 0.0, 0.94), (14, 4, 8), (0.26, 0.22, 0.30), suit_w),
        ("Helmet", "SPHERE", (0.06, -0.09, 1.38), (10, 0, -10), (0.175, 0.185, 0.185), suit_w),
        ("Visor", "SPHERE", (0.10, -0.17, 1.38), (10, 0, -10), (0.145, 0.11, 0.125), visor_m),
    ]:
        o = add_mesh(n, pr, loc=l, rot=r, scale=s, mat=m)
        o.parent = root
    add_limb(root, "LegLU", (-0.14, 0.04, 0.68), (-0.16, 0.04, 0.14), 0.105, suit_w)
    add_limb(root, "LegLL", (-0.16, 0.04, 0.14), (-0.20, 0.44, 0.12), 0.092, suit_w)
    add_limb(root, "LegRU", (0.15, -0.04, 0.68), (0.22, -0.36, 0.46), 0.105, suit_w)
    add_limb(root, "LegRL", (0.22, -0.36, 0.46), (0.22, -0.38, 0.02), 0.092, suit_w)
    add_limb(root, "ArmLU", (-0.26, -0.04, 1.12), (-0.30, -0.20, 0.80), 0.085, suit_w)
    add_limb(root, "ArmLL", (-0.30, -0.20, 0.80), (-0.22, -0.36, 0.56), 0.075, suit_g)
    # Right arm lifted holding the pale grey rock right in front of the gold visor!
    add_limb(root, "ArmRU", (0.26, -0.04, 1.12), (0.44, -0.24, 1.16), 0.085, suit_w)
    add_limb(root, "ArmRL", (0.44, -0.24, 1.16), (0.50, -0.44, 1.38), 0.075, suit_g)
    rock_world = root.matrix_world @ Vector((0.52, -0.48, 1.44))
    add_pale_rock(loc=rock_world, scale=1.45)

    add_area_light(scene, "PlanetBounce", (8.0, 8.0, 6.0), (-0.95, 2.6, 1.1), 180.0, (0.90, 0.82, 0.68), size=5.0)
    add_camera(scene, loc=(0.35, -1.75, 1.16), target=(-0.15, 3.2, 1.30), lens=50.0, fstop=3.5)
    render_panel("S12_astronaut_ringed_world")


# ---------------------------------------------------------------------------
# SHOT 13: Space Drift -> Crisp Incandescent Shooting Star Over Dawn Earth Limb
# ---------------------------------------------------------------------------
def shot_13():
    scene = reset_scene()
    make_gradient_world(scene, (0.002, 0.004, 0.010, 1.0), (0.0, 0.001, 0.003, 1.0),
                        strength=0.22, sun_dir=(-0.6, -0.4, 0.4),
                        sun_col=(1.0, 0.85, 0.62, 1.0), sun_size=0.02, sun_intensity=5.0)
    earth_m = make_mat("EarthDawn", (0.02, 0.04, 0.09, 1.0), rough=0.7)
    atmo_m = make_mat("DawnLimb", (0.95, 0.48, 0.18, 1.0), emission=(0.95, 0.45, 0.16, 1.0), emission_strength=2.2, alpha=0.18)
    plasma_core = make_mat("PlasmaCore", (1.0, 0.85, 0.50, 1.0), emission=(1.0, 0.82, 0.42, 1.0), emission_strength=18.0, alpha=0.65)
    plasma_tail = make_mat("PlasmaTail", (1.0, 0.48, 0.12, 1.0), emission=(1.0, 0.42, 0.10, 1.0), emission_strength=9.0, alpha=0.32)
    star_m = make_mat("StarPt", (1, 1, 1, 1), emission=(1, 1, 1, 1), emission_strength=14.0)

    add_mesh("Earth", "SPHERE", loc=(0, 72, -73), scale=(74, 74, 74), mat=earth_m, segments=64, ring_count=32)
    add_mesh("Atmo", "SPHERE", loc=(0, 72, -73), scale=(74.8, 74.8, 74.8), mat=atmo_m, segments=64, ring_count=32)
    for i in range(40):
        sx = -45 + (i * 11.7) % 90
        sz = 4.0 + (i * 5.3) % 24
        add_mesh(f"Star_{i}", "SPHERE", loc=(sx, 95, sz), scale=(0.07, 0.07, 0.07), mat=star_m)

    # Same pale grey rock plunging diagonally down-right wrapped in tight glowing plasma shock + delicate fiery tail!
    add_pale_rock(loc=(0.45, 0.8, 0.08), scale=1.45)
    add_mesh("BowShock", "SPHERE", loc=(0.50, 0.80, 0.05), scale=(0.085, 0.065, 0.065), mat=plasma_core)
    add_mesh("PlasmaTail", "CONE", loc=(-0.55, 1.25, 0.62), rot=(0, -60, -24), scale=(0.065, 0.065, 1.25), mat=plasma_tail)
    for k in range(10):
        add_mesh(f"Spark_{k}", "SPHERE",
                 loc=(0.25 - k * 0.14, 0.90 + k * 0.05, 0.18 + k * 0.07 + ((k % 3) - 1) * 0.04),
                 scale=(0.012, 0.012, 0.012), mat=plasma_core)
    add_point_light(scene, "PlasmaLight", (0.55, 0.55, 0.04), 45, (1.0, 0.62, 0.22), radius=0.10)

    add_camera(scene, loc=(0.05, -2.15, 0.18), target=(0.08, 0.85, 0.20), lens=65.0, fstop=2.8)
    render_panel("S13_shooting_star_reentry")


# ---------------------------------------------------------------------------
# SHOT 15: Minimalist Title Card (EVOLUTION — Clean Widescreen Margins)
# ---------------------------------------------------------------------------
def shot_15_title():
    scene = reset_scene()
    make_gradient_world(scene, (0.0, 0.0, 0.0, 1.0), (0.0, 0.0, 0.0, 1.0), strength=0.0)
    txt_m = make_mat("TitleWhite", (0.94, 0.93, 0.90, 1.0), emission=(0.94, 0.93, 0.90, 1.0), emission_strength=1.15)
    bpy.ops.object.text_add(location=(0, 0, 0))
    t = bpy.context.active_object
    t.data.body = "E V O L U T I O N"
    t.data.align_x = "CENTER"
    t.data.align_y = "CENTER"
    t.data.size = 0.34
    t.data.space_character = 1.12
    t.rotation_euler = (math.radians(90), 0, 0)
    t.data.materials.append(txt_m)
    add_camera(scene, loc=(0, -6.5, 0), target=(0, 0, 0), lens=50.0, fstop=8.0)
    render_panel("S15_title_evolution")


SHOTS = [
    ("S01", lambda: build_savanna_macro(False, "S01_savanna_pickup")),
    ("S02", shot_02),
    ("S03", shot_03),
    ("S04", shot_04),
    ("S05", shot_05),
    ("S06", shot_06),
    ("S07", shot_07),
    ("S08", shot_08),
    ("S09A", shot_09a),
    ("S09B", shot_09b),
    ("S10", shot_10),
    ("S11", shot_11),
    ("S12", shot_12),
    ("S13", shot_13),
    ("S14", lambda: build_savanna_macro(True, "S14_savanna_loop_match")),
    ("S15", shot_15_title),
]

if __name__ == "__main__":
    for code, fn in SHOTS:
        print(f"=== Refining {code} ===")
        fn()
    print("ALL 16 REFINED STORYBOARD PANELS COMPLETE.")
