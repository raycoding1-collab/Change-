#!/usr/bin/env python3
"""
EVOLUTION — Shared Feature-Film Rendering, Compositor, Material & CLI Utilities
Used identically across all 15 shots (1,440 frames = 60.0s @ 24 fps, 1920x804 native CinemaScope).
"""

import argparse
import math
import os
import resource
import time
import bpy
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS_ROOT = os.path.join(REPO_ROOT, "assets", "downloads")


def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / max(1e-6, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def configure_cycles_film(scene, samples=88, res_scale=100, start_f=1, end_f=72, exposure=0.05):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.render.fps = 24
    scene.frame_start = start_f
    scene.frame_end = end_f
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 804
    scene.render.resolution_percentage = res_scale

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.020
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 4
    scene.cycles.volume_bounces = 0
    scene.cycles.volume_step_rate = 4.5
    scene.cycles.volume_max_steps = 64
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.use_persistent_data = True

    scene.render.hair_type = "STRIP"
    scene.render.hair_subdiv = 1

    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = exposure
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "16"


def setup_compositor_film(scene, glare_thresh=1.6, glare_mix=-0.82, grain_fac=0.028,
                          mist_color=None, mist_strength=0.0):
    """Subtle filmic halation, optional aerial mist pass grade, and animated 35mm fine grain."""
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()

    rl = nt.nodes.new("CompositorNodeRLayers")
    cur = rl.outputs["Image"]

    if mist_color is not None and mist_strength > 0.0:
        scene.view_layers[0].use_pass_mist = True
        mul_m = nt.nodes.new("CompositorNodeMath")
        mul_m.operation = "MULTIPLY"
        mul_m.inputs[1].default_value = mist_strength
        nt.links.new(rl.outputs["Mist"], mul_m.inputs[0])

        mix_m = nt.nodes.new("CompositorNodeMixRGB")
        mix_m.blend_type = "MIX"
        mix_m.inputs[2].default_value = (*mist_color, 1.0)
        nt.links.new(mul_m.outputs["Value"], mix_m.inputs["Fac"])
        nt.links.new(cur, mix_m.inputs[1])
        cur = mix_m.outputs["Image"]

    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = glare_thresh
    glare.size = 7
    glare.mix = glare_mix
    nt.links.new(cur, glare.inputs["Image"])

    tex = bpy.data.textures.new("FilmGrain35mm", type="NOISE")
    tex_node = nt.nodes.new("CompositorNodeTexture")
    tex_node.texture = tex
    if "Offset" in tex_node.inputs:
        for f in (scene.frame_start, scene.frame_end):
            tex_node.inputs["Offset"].default_value = (f * 0.17, f * 0.29, f * 0.11)
            tex_node.inputs["Offset"].keyframe_insert("default_value", frame=f)

    # HDR-safe 35mm film grain: map noise [0..1] -> [1-g .. 1+g] and MULTIPLY (never produces negative/NaN black speckles on HDR emissives!)
    g_lo = max(0.85, 1.0 - grain_fac * 2.2)
    g_hi = min(1.15, 1.0 + grain_fac * 2.2)
    ramp = nt.nodes.new("CompositorNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (g_lo, g_lo, g_lo, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (g_hi, g_hi, g_hi, 1.0)
    nt.links.new(tex_node.outputs["Value"], ramp.inputs["Fac"])

    mix_grain = nt.nodes.new("CompositorNodeMixRGB")
    mix_grain.blend_type = "MULTIPLY"
    mix_grain.inputs["Fac"].default_value = 1.0
    nt.links.new(glare.outputs["Image"], mix_grain.inputs[1])
    nt.links.new(ramp.outputs["Image"], mix_grain.inputs[2])

    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(mix_grain.outputs["Image"], comp.inputs["Image"])


def setup_hdri_world(scene, hdri_filename, rot_z_deg=0.0, strength=0.9, sun_dir=None, sun_energy=6.0,
                     sun_color=(1.0, 0.85, 0.65), sun_angle_deg=1.8):
    hdri_path = os.path.join(ASSETS_ROOT, "hdris", hdri_filename)
    w = bpy.data.worlds.new(f"World_{os.path.splitext(hdri_filename)[0]}")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rot_z_deg))
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri_path, check_existing=True)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sun_o = None
    if sun_dir is not None and sun_energy > 0:
        sd = bpy.data.lights.new("MotivatedSunKey", type="SUN")
        sd.energy = sun_energy
        sd.color = sun_color
        sd.angle = math.radians(sun_angle_deg)
        sun_o = bpy.data.objects.new("MotivatedSunKey", sd)
        scene.collection.objects.link(sun_o)
        sun_o.rotation_euler = Vector(sun_dir).normalized().to_track_quat("-Z", "Y").to_euler()
    return w, sun_o


def make_pbr_tex_mat(name, tex_slug, uv_scale=8.0, val_mult=1.0, sat_mult=1.0, rough_range=(0.45, 0.92),
                     nor_strength=1.0, use_box=False):
    """Build a physically grounded PBR material from downloaded Poly Haven CC0 2K texture sets."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["Object" if use_box else "UV"], mp.inputs["Vector"])

    td = os.path.join(ASSETS_ROOT, "textures", tex_slug)
    diff_p = os.path.join(td, f"{tex_slug}_Diffuse.jpg")
    nor_p = os.path.join(td, f"{tex_slug}_nor_gl.jpg")
    rgh_p = os.path.join(td, f"{tex_slug}_Rough.jpg")

    if os.path.exists(diff_p):
        im_d = nt.nodes.new("ShaderNodeTexImage")
        im_d.image = bpy.data.images.load(diff_p, check_existing=True)
        if use_box:
            im_d.projection = "BOX"
            im_d.projection_blend = 0.2
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Value"].default_value = val_mult
        hsv.inputs["Saturation"].default_value = sat_mult
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 2
        ao.inputs["Distance"].default_value = 0.4
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.45
        nt.links.new(mp.outputs["Vector"], im_d.inputs["Vector"])
        nt.links.new(im_d.outputs["Color"], hsv.inputs["Color"])
        nt.links.new(hsv.outputs["Color"], mix_ao.inputs["A"])
        nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    if os.path.exists(rgh_p):
        im_r = nt.nodes.new("ShaderNodeTexImage")
        im_r.image = bpy.data.images.load(rgh_p, check_existing=True)
        im_r.image.colorspace_settings.name = "Non-Color"
        if use_box:
            im_r.projection = "BOX"
            im_r.projection_blend = 0.2
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = rough_range[0]
        mr.inputs["To Max"].default_value = rough_range[1]
        nt.links.new(mp.outputs["Vector"], im_r.inputs["Vector"])
        nt.links.new(im_r.outputs["Color"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = sum(rough_range) * 0.5

    if os.path.exists(nor_p):
        im_n = nt.nodes.new("ShaderNodeTexImage")
        im_n.image = bpy.data.images.load(nor_p, check_existing=True)
        im_n.image.colorspace_settings.name = "Non-Color"
        if use_box:
            im_n.projection = "BOX"
            im_n.projection_blend = 0.2
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nor_strength
        nt.links.new(mp.outputs["Vector"], im_n.inputs["Vector"])
        nt.links.new(im_n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_volume_plume_mat(name, color=(0.82, 0.80, 0.78), density=1.2, anisotropy=0.45, noise_scale=2.8,
                          emission_strength=0.0, emission_color=(1.0, 0.35, 0.05)):
    """Feathered heterogeneous Principled Volume for smoke, steam, clouds, or fire plumes (volume_bounces=0)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*color, 1.0)
    pv.inputs["Anisotropy"].default_value = anisotropy
    pv.inputs["Emission Color"].default_value = (*emission_color, 1.0)
    pv.inputs["Emission Strength"].default_value = emission_strength

    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-0.5, -0.5, -0.5)
    mp.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    nr = nt.nodes.new("ShaderNodeMapRange")
    nr.inputs["From Min"].default_value = 0.30
    nr.inputs["From Max"].default_value = 0.74
    nr.inputs["To Min"].default_value = 0.0
    nr.inputs["To Max"].default_value = density
    nt.links.new(noise.outputs["Fac"], nr.inputs["Value"])

    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(grad.outputs["Fac"], mul.inputs[0])
    nt.links.new(nr.outputs["Result"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], pv.inputs["Density"])

    if emission_strength > 0.0:
        em_mul = nt.nodes.new("ShaderNodeMath")
        em_mul.name = "EmissionMult"
        em_mul.operation = "MULTIPLY"
        em_mul.inputs[1].default_value = emission_strength
        nt.links.new(mul.outputs["Value"], em_mul.inputs[0])
        nt.links.new(em_mul.outputs["Value"], pv.inputs["Emission Strength"])

    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return mat


def make_weathered_metal_mat(name, base_col=(0.4, 0.4, 0.42), metal=0.9, rough_min=0.18, rough_max=0.48, bump_str=0.14):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metal

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs["A"].default_value = (*base_col, 1.0)
    mix_c.inputs["B"].default_value = (base_col[0] * 0.55, base_col[1] * 0.52, base_col[2] * 0.48, 1.0)
    nt.links.new(noise.outputs["Fac"], mix_c.inputs["Factor"])
    nt.links.new(mix_c.outputs["Result"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_str
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_emissive_mat(name, color=(1.0, 0.65, 0.22), strength=35.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return mat


def run_shot_cli(shot_id, build_fn, default_frames="1"):
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=80)
    ap.add_argument("--res-scale", type=int, default=100)
    ap.add_argument("--frames", type=str, default=default_frames)
    ap.add_argument("--out-dir", type=str, default=os.path.join(REPO_ROOT, "renders", shot_id.lower()))
    ap.add_argument("--save-blend", type=str, default="")
    args = ap.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    scene = build_fn(samples=args.samples, res_scale=args.res_scale, save_blend=args.save_blend or None)

    frame_list = []
    for part in args.frames.split(","):
        part = part.strip()
        if "-" in part:
            a, b = map(int, part.split("-"))
            frame_list.extend(range(a, b + 1))
        elif part:
            frame_list.append(int(part))

    prefix = shot_id.lower()
    for f in frame_list:
        scene.frame_set(f)
        out_path = os.path.join(args.out_dir, f"{prefix}_f{f:04d}.png")
        scene.render.filepath = out_path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        print(f"{shot_id} frame {f:04d}: {dt:.1f}s | peak_rss={rss_mb:.0f} MB -> {out_path}", flush=True)
