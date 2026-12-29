#!/usr/bin/env python3
"""
EVOLUTION — Shot S13: Space Drift & Atmospheric Shooting-Star Burn (60 frames = 2.5s @ 24 fps)
65mm f/2.8 continuous orbital track diving alongside the EXACT canonical HERO_ROCK_MASTER!

Physical Transition T10 (Continuous Physical Trajectory):
- f01..f18: Pale grey HERO_ROCK_MASTER tumbles silently across crisp deep-space stars approaching
  Earth's curved golden-blue dawn atmospheric limb.
- f19..f50: Rock catches the upper dawn atmosphere! An incandescent orange-gold volumetric plasma
  bow shock & streaming shooting-star spark trail ignite around its leading face as it plunges
  diagonally across the golden sunrise curvature!
- f51..f60: Plasma cools into drifting white smoke wisps as the rock dives through sunlit dawn
  clouds directly toward the savanna grass of S14/S01!
"""

import math
import os
import random
import sys
import bpy
from mathutils import Vector, Euler

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.characters.build_hero_rock import build_hero_rock
from scripts.shots.film_common import (
    configure_cycles_film, setup_compositor_film, make_volume_plume_mat,
    make_emissive_mat, smoothstep, run_shot_cli,
)


def build_dawn_earth_limb(scene):
    """Curved Earth horizon bathed in golden-blue dawn sunlight below the plunging shooting-star rock."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=240.0, location=(145.0, 10.0, -195.0))
    earth = bpy.context.active_object; earth.name = "DawnEarthCurvature"
    for p in earth.data.polygons: p.use_smooth = True

    mat = bpy.data.materials.new("MAT_EarthDawnAtmo")
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 6.5; n.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.38; cr.color_ramp.elements[0].color = (0.04, 0.11, 0.22, 1.0)
    cr.color_ramp.elements[1].position = 0.62; cr.color_ramp.elements[1].color = (0.78, 0.72, 0.64, 1.0)
    nt.links.new(n.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])

    # Golden-blue sunrise atmospheric Fresnel halo!
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.62, 0.26, 1.0)
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.8
    sc = nt.nodes.new("ShaderNodeMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = 5.5
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    nt.links.new(pw.outputs["Value"], sc.inputs[0])
    nt.links.new(sc.outputs["Value"], em.inputs["Strength"])

    add_sh = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(bsdf.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em.outputs["Emission"], add_sh.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    earth.data.materials.append(mat)
    return earth


def build_scene(samples=80, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=60, exposure=0.05)
    setup_compositor_film(scene, glare_thresh=1.05, glare_mix=-0.65)

    # Crisp deep-space starfield transitioning naturally into warm sunrise clouds below
    w = bpy.data.worlds.new("ReentrySpaceWorld"); scene.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord"); vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 280.0
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.0; rmp.color_ramp.elements[0].color = (2.8, 2.9, 3.3, 1.0)
    rmp.color_ramp.elements[1].position = 0.036; rmp.color_ramp.elements[1].color = (0.0005, 0.0010, 0.0022, 1.0)
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Golden sunrise sun skimming Earth's curved dawn horizon
    sd = bpy.data.lights.new("DawnHorizonSun", type="SUN"); sd.energy = 8.0; sd.color = (1.0, 0.78, 0.50); sd.angle = math.radians(1.0)
    so = bpy.data.objects.new("DawnHorizonSun", sd); scene.collection.objects.link(so)
    so.rotation_euler = Vector((-0.68, 0.52, -0.30)).normalized().to_track_quat("-Z", "Y").to_euler()

    build_dawn_earth_limb(scene)

    # ---- CANONICAL HERO_ROCK_MASTER + INCANDESCENT PLASMA BOW SHOCK & SPARK TRAIL ----
    hero = bpy.data.objects.new("Hero_ShootingStarRock", None); scene.collection.objects.link(hero)
    rock = build_hero_rock("HERO_ROCK_MASTER")
    rock.scale = (3.0, 3.0, 3.0)  # readable macro-orbital framing
    rock.parent = hero

    # Tight, lacy translucent orange-amber plasma bow-shock trailing cleanly behind HERO_ROCK_MASTER (never swallows rock!)
    mat_plasma = make_volume_plume_mat(
        "MAT_ReentryPlasma", color=(1.0, 0.44, 0.10), density=0.42, anisotropy=0.68,
        noise_scale=5.5, emission_strength=4.8, emission_color=(1.0, 0.36, 0.06),
    )
    em_mult = mat_plasma.node_tree.nodes["EmissionMult"]

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.28, location=(0, -0.75, 0))
    plasma_tail = bpy.context.active_object; plasma_tail.name = "PlasmaBowShock"; plasma_tail.scale = (0.72, 3.6, 0.72)
    plasma_tail.data.materials.append(mat_plasma); plasma_tail.parent = hero

    # Warm flickering plasma light illuminating the pale grey rock's pitted surface!
    pl = bpy.data.lights.new("PlasmaGlowLight", type="POINT"); pl.color = (1.0, 0.46, 0.12); pl.shadow_soft_size = 0.25
    plo = bpy.data.objects.new("PlasmaGlowLight", pl); plo.location = (0, 0.32, -0.12); plo.parent = hero; scene.collection.objects.link(plo)

    # Streaming incandescent shooting-star spark flecks shedding backward along -Y!
    mat_spark = make_emissive_mat("MAT_MeteorSpark", (1.0, 0.64, 0.18), strength=32.0)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.012, location=(0, 0, -500))
    sp_src = bpy.context.active_object; sp_src.data.materials.append(mat_spark)
    rng = random.Random(1313)
    sparks = []
    for si in range(42):
        s_o = bpy.data.objects.new(f"ReentrySpark_{si}", sp_src.data); scene.collection.objects.link(s_o)
        s_o.parent = hero
        sparks.append((s_o, rng.uniform(0.0, 1.0), rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18)))

    # Lower golden dawn cumulus cloud puff rock dives into at f52..60!
    mat_dawn_cloud = make_volume_plume_mat("MAT_DawnEntryCloud", color=(0.95, 0.78, 0.62), density=1.5, anisotropy=0.60)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=14.0, location=(0.0, 96.0, -24.0))
    bpy.context.active_object.data.materials.append(mat_dawn_cloud)

    # Animate continuous dive from silent space (f1..18) -> incandescent shooting-star peak (f20..48) -> cloud entry (f50..60)!
    for f in range(1, 61):
        u = (f - 1) / 59.0
        burn = smoothstep(16.0, 28.0, float(f)) * (1.0 - smoothstep(48.0, 58.0, float(f)))
        hero.location = (0.0, u * 94.0, 14.0 - (u ** 1.45) * 38.0)
        hero.rotation_euler = (math.radians(-24.0 * u), 0.0, 0.0)
        hero.keyframe_insert("location", frame=f)
        hero.keyframe_insert("rotation_euler", frame=f)

        rock.rotation_euler = Euler((f * 0.14, f * 0.21, f * 0.09), "XYZ")
        rock.keyframe_insert("rotation_euler", frame=f)

        em_mult.inputs[1].default_value = 18.0 * burn
        em_mult.inputs[1].keyframe_insert("default_value", frame=f)
        ps = max(0.01, burn)
        plasma_tail.scale = (0.72 * ps, 3.6 * ps, 0.72 * ps)
        plasma_tail.keyframe_insert("scale", frame=f)
        pl.energy = 280.0 * burn; pl.keyframe_insert("energy", frame=f)

        for s_o, ph, ox, oz in sparks:
            t_sp = ((f * 0.09 + ph) % 1.0)
            s_o.location = (ox * (0.35 + t_sp * 2.0), -0.18 - t_sp * 5.2, oz * (0.35 + t_sp * 2.0))
            sc = max(0.001, burn * (1.0 - t_sp))
            s_o.scale = (sc, sc * 4.5, sc)
            s_o.keyframe_insert("location", frame=f)
            s_o.keyframe_insert("scale", frame=f)

    # ---- 48mm f/4.0 CONTINUOUS ORBITAL DIVE TRACK CAMERA ----
    target = bpy.data.objects.new("CamTarget_S13", None); scene.collection.objects.link(target)
    cd = bpy.data.cameras.new("Cam_S13_48mm")
    cd.lens = 48.0; cd.sensor_width = 36.0; cd.clip_end = 2500.0
    cd.dof.use_dof = True; cd.dof.focus_object = target; cd.dof.aperture_fstop = 4.0
    co = bpy.data.objects.new("Cam_S13_48mm", cd); scene.collection.objects.link(co); scene.camera = co
    tt = co.constraints.new("TRACK_TO"); tt.target = target; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"

    for f in range(1, 61, 2):
        scene.frame_set(f)
        hp = hero.location.copy()
        u = (f - 1) / 59.0
        off = Vector((-2.35, 1.45, 0.55)).lerp(Vector((-4.6, 2.4, 1.45)), smoothstep(0.15, 0.85, u))
        co.location = hp + off
        co.keyframe_insert("location", frame=f)
        target.location = hp + Vector((0.0, -0.55 * u, -0.12))
        target.keyframe_insert("location", frame=f)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


if __name__ == "__main__":
    run_shot_cli("S13", build_scene, default_frames="10,36,54")
