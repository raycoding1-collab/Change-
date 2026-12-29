#!/usr/bin/env python3
"""
EVOLUTION — Step 2 Proof 1: Shot S02 — Caveman Close-Up (72 frames = 3.0s @ 24 fps)
1920x804 native CinemaScope, 100mm f/2.0, Cycles CPU AgX, 180-deg motion blur.

Builds the complete animated .blend scene and optionally renders test frames or a frame range.
"""

import argparse
import math
import os
import sys
import time
import resource
import bpy
from mathutils import Vector, Euler

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.characters.build_caveman import build_caveman

ASSETS_ROOT = os.path.join(REPO_ROOT, "assets", "downloads")


def configure_cycles_film(scene, samples=96, res_scale=100, start_f=1, end_f=72):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.fps = 24
    scene.frame_start = start_f
    scene.frame_end = end_f
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 804
    scene.render.resolution_percentage = res_scale

    # Cycles quality & CPU optimization (tuned with OIDN Albedo+Normal for crisp 1920x804 <90m chunks!)
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.035
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 3.5
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.use_persistent_data = True

    # Smooth 3D Hair Curves in Cycles (Blender 4.2)
    scene.render.hair_type = "STRIP"
    scene.render.hair_subdiv = 1

    # 180-degree cinematic shutter motion blur
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5

    # AgX Filmic color management
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.15
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "16"


def setup_compositor_film_grain(scene):
    """Subtle filmic highlight glow & fine 35mm organic grain in Blender Compositor."""
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.6
    glare.size = 7
    glare.mix = -0.82  # very subtle soft halation on bright sunrise rim & wet catchlights

    # Subtle 35mm fine luminance grain (animated per frame via driver/noise)
    # Using a procedural Texture node in compositor
    tex = bpy.data.textures.new("FilmGrain35mm", type="NOISE")
    tex_node = nt.nodes.new("CompositorNodeTexture")
    tex_node.texture = tex

    ramp = nt.nodes.new("CompositorNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.94, 0.94, 0.94, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (1.06, 1.06, 1.06, 1.0)
    nt.links.new(tex_node.outputs["Value"], ramp.inputs["Fac"])

    mix_grain = nt.nodes.new("CompositorNodeMixRGB")
    mix_grain.blend_type = "MULTIPLY"
    mix_grain.inputs["Fac"].default_value = 1.0

    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(rl.outputs["Image"], glare.inputs["Image"])
    nt.links.new(glare.outputs["Image"], mix_grain.inputs[1])
    nt.links.new(ramp.outputs["Image"], mix_grain.inputs[2])
    nt.links.new(mix_grain.outputs["Image"], comp.inputs["Image"])


def setup_dawn_savanna_world(scene):
    """
    Photographed CC0 HDRI ('spruit_dawn_4k.exr') + ONE aligned low golden sunrise sun disc
    positioned 3/4 behind-left to ignite SSS through ears & nostrils and rim-light hair/breath.
    """
    hdri_path = os.path.join(ASSETS_ROOT, "hdris", "qwantani_dawn_puresky_4k.exr")
    w = bpy.data.worlds.new("DawnSavannaWorld")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    # Rotate HDRI so bright golden sunrise sits 3/4 back-left of caveman (facing -Y)
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(125.0))
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri_path, check_existing=True)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    out = nt.nodes.new("ShaderNodeOutputWorld")

    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Single motivated low golden dawn sun key (3/4 back-left grazing cheek, ear SSS & nostrils!)
    sun_d = bpy.data.lights.new("DawnSunKey", type="SUN")
    sun_d.energy = 6.2
    sun_d.color = (1.0, 0.68, 0.38)
    sun_d.angle = math.radians(2.2)  # realistic low-horizon solar disc softness through morning mist
    sun_o = bpy.data.objects.new("DawnSunKey", sun_d)
    scene.collection.objects.link(sun_o)
    # Rays travel from (+X back-left, +Y behind, slightly above) toward face
    sun_dir = Vector((-0.72, -0.58, -0.24)).normalized()
    sun_o.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()

    # Distant savanna ground plane (provides natural warm bounced fill under chin — NOT a studio lamp!)
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 10, 0))
    gnd = bpy.context.active_object
    gnd.name = "SavannaGround"
    gm = bpy.data.materials.new("MAT_Savanna_Ground")
    gm.use_nodes = True
    bsdf = gm.node_tree.nodes["Principled BSDF"]
    diff_p = os.path.join(ASSETS_ROOT, "textures", "aerial_grass_rock", "aerial_grass_rock_Diffuse.jpg")
    img = gm.node_tree.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(diff_p, check_existing=True)
    gm.node_tree.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    gnd.data.materials.append(gm)


def add_cold_breath_plume(scene, rig, nose_y, eye_z):
    """
    Localized heterogeneous Principled Volume cold-air breath plume emerging from mouth/nostrils
    during exhale frames (f28..f66), catching warm dawn rim-light via forward scattering!
    """
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=24, ring_count=16, radius=0.075,
        location=(0.01, nose_y - 0.065, eye_z - 0.052),
    )
    plume = bpy.context.active_object
    plume.name = "ColdBreathPlume"
    plume.scale = (0.7, 1.35, 0.7)

    mat = bpy.data.materials.new("MAT_Cold_Breath_Volume")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.94, 0.90, 0.86, 1.0)
    pv.inputs["Anisotropy"].default_value = 0.68  # strong sunrise rim forward-scattering!

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Spherical gradient falloff so plume has soft feathered edges (never a hard sphere!)
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    mp_grad = nt.nodes.new("ShaderNodeMapping")
    mp_grad.inputs["Location"].default_value = (-0.5, -0.5, -0.5)
    mp_grad.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
    nt.links.new(tc.outputs["Generated"], mp_grad.inputs["Vector"])
    nt.links.new(mp_grad.outputs["Vector"], grad.inputs["Vector"])

    # Billowing wispy turbulence animated across frames
    mp_noise = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["Object"], mp_noise.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(mp_noise.outputs["Vector"], noise.inputs["Vector"])

    nramp = nt.nodes.new("ShaderNodeMapRange")
    nramp.inputs["From Min"].default_value = 0.34
    nramp.inputs["From Max"].default_value = 0.76
    nramp.inputs["To Min"].default_value = 0.0
    nramp.inputs["To Max"].default_value = 1.0
    nt.links.new(noise.outputs["Fac"], nramp.inputs["Value"])

    mul1 = nt.nodes.new("ShaderNodeMath")
    mul1.operation = "MULTIPLY"
    nt.links.new(grad.outputs["Fac"], mul1.inputs[0])
    nt.links.new(nramp.outputs["Result"], mul1.inputs[1])

    # Master density multiplier animated cleanly across exhale cycle!
    dens_mul = nt.nodes.new("ShaderNodeMath")
    dens_mul.operation = "MULTIPLY"
    dens_mul.inputs[1].default_value = 0.0
    nt.links.new(mul1.outputs["Value"], dens_mul.inputs[0])
    nt.links.new(dens_mul.outputs["Value"], pv.inputs["Density"])
    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    plume.data.materials.append(mat)

    # Animate exhale puff: f1..24 invisible -> f26..44 emerges & peaks -> f45..68 drifts & dissipates
    base_loc = Vector((0.008, nose_y - 0.042, eye_z - 0.048))
    keyframes = [
        (1,  0.0,  base_loc,                                  (0.25, 0.35, 0.25)),
        (24, 0.0,  base_loc,                                  (0.32, 0.42, 0.30)),
        (31, 5.2,  base_loc + Vector((0.03, -0.045, -0.004)), (0.85, 1.25, 0.80)),
        (40, 6.8,  base_loc + Vector((0.075, -0.095, 0.018)), (1.45, 1.95, 1.30)),
        (54, 3.4,  base_loc + Vector((0.14, -0.14,  0.052)),  (1.95, 2.45, 1.70)),
        (68, 0.0,  base_loc + Vector((0.22, -0.18,  0.095)),  (2.40, 2.80, 2.05)),
    ]
    for f, dens, loc, scl in keyframes:
        dens_mul.inputs[1].default_value = dens
        dens_mul.inputs[1].keyframe_insert("default_value", frame=f)
        plume.location = loc
        plume.keyframe_insert("location", frame=f)
        plume.scale = scl
        plume.keyframe_insert("scale", frame=f)
        mp_noise.inputs["Location"].default_value = (f * 0.018, -f * 0.025, f * 0.012)
        mp_noise.inputs["Location"].keyframe_insert("default_value", frame=f)

    return plume


def animate_living_caveman_face(caveman, start_f=1, end_f=72):
    """
    Alive, subtle human performance across 72 frames (3.0s):
    - Asymmetric natural blinks (f16-21, f54-59)
    - Saccadic eye darts (down-right at rock -> sharp glance to horizon -> focused lock)
    - Brow furrow & subtle squint as the thought forms (f34..72)
    - Subtle jaw tension & breathing exhale (f28..64)
    - Organic neck/head micro-drift + chest breathing rise/fall
    """
    rig = caveman["rig"]
    body = caveman["body"]
    sks = body.data.shape_keys.key_blocks

    # Ensure pose bones use XYZ Euler for clean smooth curves
    pb = rig.pose.bones
    anim_bones = ["head", "neck01", "neck02", "jaw", "eye.L", "eye.R", "spine03", "clavicle.L", "clavicle.R"]
    for bn in anim_bones:
        if bn in pb:
            pb[bn].rotation_mode = "XYZ"

    def kf_sk(name, frame, val):
        if name in sks:
            sks[name].value = val
            sks[name].keyframe_insert("value", frame=frame)

    def kf_rot(bn, frame, deg_xyz):
        if bn in pb:
            pb[bn].rotation_euler = Euler([math.radians(a) for a in deg_xyz], "XYZ")
            pb[bn].keyframe_insert("rotation_euler", frame=frame)

    # 1. Asymmetric Natural Blinks (2-frame drop, 3-frame lift, 1-frame L/R micro-offset)
    for b_start in [16, 53]:
        kf_sk("blink_L", b_start - 1, 0.0)
        kf_sk("blink_L", b_start + 1, 0.96)
        kf_sk("blink_L", b_start + 4, 0.0)
        kf_sk("blink_R", b_start, 0.0)
        kf_sk("blink_R", b_start + 2, 0.94)
        kf_sk("blink_R", b_start + 5, 0.0)

    # 2. Brow tension, subtle squint & jaw/lip set ("a thought forming")
    for f, bd, bi, sq, mc in [
        (1,  0.12, 0.05, 0.05, 0.04),
        (22, 0.16, 0.08, 0.08, 0.06),
        (36, 0.42, 0.24, 0.18, 0.14),
        (52, 0.62, 0.18, 0.28, 0.26),
        (72, 0.70, 0.12, 0.34, 0.32),
    ]:
        kf_sk("brow_down_L", f, bd)
        kf_sk("brow_down_R", f, bd * 0.92)  # slight natural asymmetry!
        kf_sk("brow_inner_L", f, bi)
        kf_sk("brow_inner_R", f, bi * 0.85)
        kf_sk("squint_L", f, sq)
        kf_sk("squint_R", f, sq * 0.95)
        kf_sk("mouth_compress", f, mc)

    # 3. Saccadic Eye Darts (fast 2-frame eye flicks, held steady between saccades — real human oculomotor behavior!)
    eye_saccades = [
        (1,  ( 4.0, 0.0,  6.0)),   # gazing down-right at the rock in his hand
        (14, ( 4.2, 0.0,  5.5)),
        (17, (-1.0, 0.0, -5.0)),   # fast saccade during blink up-left toward distant savanna mammoths!
        (34, (-1.2, 0.0, -5.2)),
        (37, ( 0.5, 0.0,  2.5)),   # quick dart back toward camera-right horizon
        (49, ( 0.4, 0.0,  2.2)),
        (52, (-0.8, 0.0, -1.8)),   # focused intense lock as idea crystallizes
        (72, (-1.0, 0.0, -1.5)),
    ]
    for f, rot in eye_saccades:
        kf_rot("eye.L", f, rot)
        kf_rot("eye.R", f, (rot[0], rot[1], rot[2] - 0.8))  # natural convergence

    # 4. Head turn, jaw tension & rhythmic cold-morning chest breathing
    for f in range(start_f, end_f + 1, 6):
        t = (f - 1) / float(end_f - 1)
        breath = math.sin(t * math.pi * 1.45)  # inhale peak ~f25, exhale trough ~f62
        # Head subtly lifts from looking down toward the rock -> turning slightly toward sunrise horizon
        head_pitch = 5.5 * (1.0 - t) - 2.2 * t + 0.5 * math.sin(t * 5.0)
        head_yaw = -11.0 + 9.5 * (t ** 1.1)
        head_roll = 1.8 - 3.2 * t
        kf_rot("head", f, (head_pitch, head_roll, head_yaw))
        kf_rot("neck02", f, (1.5 * (1.0 - t), 0.0, -4.0 + 3.5 * t))
        # Subtle jaw part during exhale (f28..48), then firm resolute clench (f54..72)
        jaw_open = 2.6 * math.exp(-((f - 36.0) / 10.0) ** 2) - 0.8 * max(0.0, (f - 50.0) / 22.0)
        kf_rot("jaw", f, (jaw_open, 0.0, 0.0))
        # Chest & shoulders breathing rise/fall
        kf_rot("spine03", f, (-1.6 * breath, 0.0, 0.0))
        kf_rot("clavicle.L", f, (0.0, 0.0, 1.4 * breath))
        kf_rot("clavicle.R", f, (0.0, 0.0, -1.4 * breath))


def setup_camera_s02(scene, caveman, start_f=1, end_f=72):
    """100mm f/2.0 cinema telephoto portrait with slow intimate push-in & subtle handheld breath."""
    eye_l = caveman["eye_l"]
    eye_r = caveman["eye_r"]
    eye_mid = (eye_l + eye_r) * 0.5

    # Track target empty locked right on the leading eye/bridge so DoF is razor-sharp!
    target = bpy.data.objects.new("CamTarget_Eye", None)
    scene.collection.objects.link(target)
    target.location = eye_mid + Vector((0.015, -0.015, -0.028))

    cd = bpy.data.cameras.new("Cam_S02_100mm")
    cd.lens = 100.0
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 500.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = 2.8
    cd.dof.aperture_blades = 7  # cinema iris bokeh

    co = bpy.data.objects.new("Cam_S02_100mm", cd)
    scene.collection.objects.link(co)
    scene.camera = co

    # Subtle 3/4 front-right camera looking past nose/cheek toward backlit golden ear rim & cold breath!
    c_start = eye_mid + Vector((-0.38, -1.46, -0.010))
    c_end = eye_mid + Vector((-0.30, -1.32, -0.018))

    tt = co.constraints.new("TRACK_TO")
    tt.target = target
    tt.track_axis = "TRACK_NEGATIVE_Z"
    tt.up_axis = "UP_Y"

    for f in range(start_f, end_f + 1, 6):
        u = (f - start_f) / max(1.0, float(end_f - start_f))
        smooth_u = u * u * (3.0 - 2.0 * u)
        pos = c_start.lerp(c_end, smooth_u)
        # Organic handheld telephoto micro-drift (smooth low-frequency cinema weight, never twitchy)
        pos.x += 0.0035 * math.sin(u * math.pi * 2.3)
        pos.z += 0.0028 * math.cos(u * math.pi * 1.9)
        co.location = pos
        co.keyframe_insert("location", frame=f)

    return co


def build_scene(samples=96, res_scale=100, hair_detail=1.0, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=84)
    setup_compositor_film_grain(scene)
    setup_dawn_savanna_world(scene)

    caveman = build_caveman(hair_detail=hair_detail, enable_cloth=False, rig_type="default")
    add_cold_breath_plume(scene, caveman["rig"], caveman["nose_y"], caveman["eye_z"])
    animate_living_caveman_face(caveman, start_f=1, end_f=84)
    setup_camera_s02(scene, caveman, start_f=1, end_f=84)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
        print(f"Saved S02 scene: {save_blend}")
    return scene


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res-scale", type=int, default=100)
    ap.add_argument("--hair-detail", type=float, default=1.0)
    ap.add_argument("--frames", type=str, default="38", help="Comma-separated frame numbers or start-end range")
    ap.add_argument("--out-dir", type=str, default="/home/antigravity/raycoding1-collab/Change-/renders/step2_qc/s02")
    ap.add_argument("--save-blend", type=str, default="")
    args = ap.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    scene = build_scene(
        samples=args.samples,
        res_scale=args.res_scale,
        hair_detail=args.hair_detail,
        save_blend=args.save_blend or None,
    )

    frame_list = []
    for part in args.frames.split(","):
        part = part.strip()
        if "-" in part:
            a, b = map(int, part.split("-"))
            frame_list.extend(range(a, b + 1))
        elif part:
            frame_list.append(int(part))

    for f in frame_list:
        scene.frame_set(f)
        out_path = os.path.join(args.out_dir, f"s02_f{f:04d}.png")
        scene.render.filepath = out_path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        print(f"S02 frame {f:04d}: {dt:.1f}s | peak_rss={rss_mb:.0f} MB -> {out_path}")


if __name__ == "__main__":
    main()
