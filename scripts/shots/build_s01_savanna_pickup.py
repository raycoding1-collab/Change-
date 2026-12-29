#!/usr/bin/env python3
"""
EVOLUTION — Shot S01 (Opening: 60 frames = 2.5s @ 24 fps) & Shot S14 (Pixel-Locked Loop Match: 28 frames)
85mm f/2.0 extreme grass-level macro in golden dawn savanna mist with distant mammoths.
- S01: Canonical pale grey HERO_ROCK_MASTER rests in dewy savanna grass; real MPFB2 caveman hand
  (with 4K Lee Perry-Smith pore/dirt skin shader + articulated 5 fingers — zero primitives!) reaches in
  from frame right and closes firmly around the rock.
- S14 (loop_mode=True): Identical camera, grass, mist & distant mammoths! Cooled HERO_ROCK_MASTER
  drops softly into the exact S01 grass hollow, settles, and the caveman hand reaches in and closes
  around it — matching Frame 0001/0058 seamlessly before cutting to black + EVOLUTION title!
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

from scripts.characters.build_caveman import build_caveman
from scripts.characters.build_hero_rock import build_hero_rock
from scripts.shots.film_common import (
    ASSETS_ROOT, configure_cycles_film, setup_compositor_film,
    setup_hdri_world, make_pbr_tex_mat, smoothstep, run_shot_cli,
)


def build_savanna_macro_scene(samples=88, res_scale=100, loop_mode=False, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    end_f = 28 if loop_mode else 60
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=end_f, exposure=0.12)
    setup_compositor_film(scene, mist_color=(0.82, 0.72, 0.56), mist_strength=0.38)

    # Pure wilderness dawn sky (zero power lines!) + low golden sunrise backlight
    setup_hdri_world(
        scene, "qwantani_dawn_puresky_4k.exr", rot_z_deg=118.0, strength=0.88,
        sun_dir=(-0.62, 0.70, -0.22), sun_energy=7.2, sun_color=(1.0, 0.68, 0.36), sun_angle_deg=2.0,
    )

    # Undulating savanna ground (flat micro-bed around origin where HERO_ROCK_MASTER rests!)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=48, size=180.0, location=(0, 0, 0))
    gnd = bpy.context.active_object
    gnd.name = "SavannaGroundMacro"
    for v in gnd.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if r > 1.2:
            b = min(1.0, (r - 1.2) / 14.0)
            v.co.z = b * (0.45 * math.sin(v.co.x * 0.08) * math.cos(v.co.y * 0.07))
    gnd.data.update()
    for p in gnd.data.polygons:
        p.use_smooth = True
    gnd.data.materials.append(make_pbr_tex_mat("MAT_SavannaSoil", "aerial_grass_rock", uv_scale=42.0, val_mult=0.78))

    # Realistic dewy golden-olive savanna grass blades framing HERO_ROCK_MASTER (zero dark alpha-card triangles!)
    g_mat = bpy.data.materials.new("MAT_S01_DewyGrass")
    g_mat.use_nodes = True
    gbs = g_mat.node_tree.nodes["Principled BSDF"]
    gbs.inputs["Base Color"].default_value = (0.30, 0.28, 0.11, 1.0)
    gbs.inputs["Roughness"].default_value = 0.42
    gbs.inputs["Subsurface Weight"].default_value = 0.40
    gbs.inputs["Subsurface Scale"].default_value = 0.012
    gnd.data.materials.append(g_mat)

    vg_g = gnd.vertex_groups.new(name="MacroGrassZone")
    for v in gnd.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        in_sightline = (v.co.y < -0.04 and abs(v.co.x) < 0.13 and r < 0.80)
        if not in_sightline and 0.055 < r < 6.0:
            vg_g.add([v.index], max(0.0, 1.0 - r / 6.0), "REPLACE")
    gmod = gnd.modifiers.new("PSYS_MacroGrass", "PARTICLE_SYSTEM")
    gps = gmod.particle_system
    gset = gps.settings
    gset.type = "HAIR"
    gset.use_advanced_hair = True
    gset.count = 1600
    gset.hair_length = 0.22
    gset.hair_step = 4
    gset.material = 2
    gset.root_radius = 0.011
    gset.tip_radius = 0.0018
    gset.radius_scale = 0.12
    gset.normal_factor = 0.075
    gset.object_align_factor = (0.018, 0.010, 0.006)
    gset.factor_random = 0.032
    gset.child_type = "INTERPOLATED"
    gset.rendered_child_count = 20
    gset.clump_factor = 0.42
    gset.roughness_endpoint = 0.045
    gps.vertex_group_density = "MacroGrassZone"

    # Fine soil pebbles & dry twigs around the grass hollow for macro ground realism
    peb_mat = bpy.data.materials.new("MAT_SavannaPebble")
    peb_mat.use_nodes = True
    pbs = peb_mat.node_tree.nodes["Principled BSDF"]
    pbs.inputs["Base Color"].default_value = (0.14, 0.11, 0.08, 1.0)
    pbs.inputs["Roughness"].default_value = 0.88
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.008, location=(0, 0, -50))
    peb_src = bpy.context.active_object; peb_src.data.materials.append(peb_mat)
    rng_p = random.Random(101)
    for pi in range(55):
        ang = rng_p.uniform(0, 6.283); rad = rng_p.uniform(0.08, 0.55)
        po = bpy.data.objects.new(f"SoilPebble_{pi}", peb_src.data); scene.collection.objects.link(po)
        s = rng_p.uniform(0.4, 1.8)
        po.location = (math.cos(ang) * rad, math.sin(ang) * rad, 0.002)
        po.scale = (s * 1.2, s * 0.9, s * 0.45)
        po.rotation_euler = (rng_p.uniform(0, 3), rng_p.uniform(0, 3), rng_p.uniform(0, 6))

    # Distant dawn woolly mammoths blurred organically in golden morning mist (Y = +45..65m behind rock!)
    mam_mat = bpy.data.materials.new("MAT_DistantMammothS01")
    mam_mat.use_nodes = True
    mam_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.09, 0.06, 0.045, 1.0)
    for mi, (mx, my, sc) in enumerate([(-6.5, 48.0, 1.05), (-2.0, 54.0, 0.88), (8.5, 58.0, 1.12)]):
        mr = bpy.data.objects.new(f"S01_Mammoth_{mi}", None); scene.collection.objects.link(mr)
        mr.location = (mx, my, 0.2); mr.scale = (sc, sc, sc); mr.rotation_euler = (0, 0, math.radians(65 + mi * 18))
        for pn, l, s in [
            ("Body", (0, 0.4, 2.2), (1.15, 1.55, 1.35)), ("Rump", (0, -0.9, 1.9), (1.0, 1.2, 1.1)),
            ("Head", (0, 1.85, 2.55), (0.68, 0.72, 0.88)), ("Trunk", (0, 2.5, 1.5), (0.22, 0.28, 1.05)),
            ("Legs", (0, 0.0, 0.95), (0.85, 1.1, 1.0)),
        ]:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1.0, location=l)
            o = bpy.context.active_object; o.name = f"S01_M{mi}_{pn}"; o.scale = s; o.data.materials.append(mam_mat); o.parent = mr

    # Mist pass setup (soft golden sunrise savanna haze)
    scene.world.mist_settings.use_mist = True
    scene.world.mist_settings.start = 6.0
    scene.world.mist_settings.depth = 65.0
    scene.world.mist_settings.falloff = "QUADRATIC"

    # Canonical pale grey HERO_ROCK_MASTER resting cleanly at (0, 0, 0.032)
    rock = build_hero_rock("HERO_ROCK_MASTER")
    rock_rest = Vector((0.0, 0.0, 0.032))
    rock.location = rock_rest
    rock.rotation_euler = Euler((math.radians(8), math.radians(-12), math.radians(24)), "XYZ")

    # Real MPFB2 Caveman (hair_detail=0.15 since only weathered right forearm & hand enter macro frame!)
    caveman = build_caveman(hair_detail=0.15, enable_cloth=False, rig_type="default")
    rig = caveman["rig"]
    # Position caveman crouching off-camera to the right (+X, +Y) reaching his articulated right hand to origin (0, 0, 0.04)!
    rig.rotation_euler = Euler((math.radians(55), math.radians(-18), math.radians(28)), "XYZ")
    bpy.context.view_layer.update()
    # Align Right hand wrist directly over the rock by shifting rig root
    pb_wrist = rig.pose.bones["wrist.R"]
    wrist_w = rig.matrix_world @ pb_wrist.matrix.to_translation()
    # Target grip pose: palm hovering right over rock at (0.045, 0.02, 0.085)
    grip_rig_loc = rig.location + (Vector((0.055, 0.015, 0.085)) - wrist_w)
    retracted_rig_loc = grip_rig_loc + Vector((0.36, 0.06, 0.14))

    # Finger bones in MPFB2 'default' rig for realistic anatomical 5-finger grip closing around rock!
    finger_bones = [bn for bn in rig.pose.bones.keys() if bn.endswith(".R") and any(k in bn for k in ("finger", "thumb"))]
    for bn in finger_bones:
        rig.pose.bones[bn].rotation_mode = "XYZ"

    if not loop_mode:
        # S01 (f1..60): f1..22 rock rests quietly in mist -> f23..44 hand reaches in -> f45..60 fingers curl firmly around rock & lift 2cm!
        for f in range(1, 61):
            reach = smoothstep(18.0, 44.0, float(f))
            grip = smoothstep(42.0, 56.0, float(f))
            lift = smoothstep(52.0, 60.0, float(f))
            rig.location = retracted_rig_loc.lerp(grip_rig_loc, reach) + Vector((0, 0, 0.025 * lift))
            rig.keyframe_insert("location", frame=f)

            for bn in finger_bones:
                pb = rig.pose.bones[bn]
                curl = math.radians(12.0 + 46.0 * grip) if "finger" in bn else math.radians(8.0 + 30.0 * grip)
                pb.rotation_euler = Euler((curl, 0.0, 0.0), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=f)

            rock.location = rock_rest + Vector((0, 0, 0.025 * lift))
            rock.keyframe_insert("location", frame=f)
    else:
        # S14 (f1..28): f1..10 cooled rock drops softly from above into exact S01 grass hollow -> f11..28 hand enters & closes to EXACT S01 match!
        for f in range(1, 29):
            drop_t = smoothstep(1.0, 10.0, float(f))
            # Soft settling bounce in grass (tiny 8mm rebound at f10..13)
            bounce = math.sin(max(0.0, min(1.0, (f - 9.0) / 5.0)) * math.pi) * 0.008 if 9 <= f <= 14 else 0.0
            r_z = 0.032 + (1.0 - drop_t) * (1.0 - drop_t) * 0.72 + bounce
            r_x = -(1.0 - drop_t) * 0.24
            rock.location = Vector((r_x, 0.0, r_z))
            rock.rotation_euler = Euler((math.radians(8 + (1 - drop_t) * 95), math.radians(-12), math.radians(24 + (1 - drop_t) * 140)), "XYZ")
            rock.keyframe_insert("location", frame=f)
            rock.keyframe_insert("rotation_euler", frame=f)

            reach = smoothstep(12.0, 23.0, float(f))
            grip = smoothstep(21.0, 28.0, float(f))
            rig.location = retracted_rig_loc.lerp(grip_rig_loc, reach)
            rig.keyframe_insert("location", frame=f)
            for bn in finger_bones:
                pb = rig.pose.bones[bn]
                curl = math.radians(12.0 + 46.0 * grip) if "finger" in bn else math.radians(8.0 + 30.0 * grip)
                pb.rotation_euler = Euler((curl, 0.0, 0.0), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=f)

    # Pixel-locked 85mm f/2.0 grass-level macro camera (IDENTICAL baseline between S01 & S14!)
    target = bpy.data.objects.new("CamTarget_Rock", None)
    scene.collection.objects.link(target)
    target.location = Vector((0.02, 0.0, 0.045))

    cd = bpy.data.cameras.new("Cam_S01_85mm")
    cd.lens = 85.0
    cd.sensor_width = 36.0
    cd.clip_start = 0.02
    cd.clip_end = 500.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = 2.0
    cd.dof.aperture_blades = 7

    co = bpy.data.objects.new("Cam_S01_85mm", cd)
    scene.collection.objects.link(co)
    scene.camera = co
    tt = co.constraints.new("TRACK_TO")
    tt.target = target
    tt.track_axis = "TRACK_NEGATIVE_Z"
    tt.up_axis = "UP_Y"

    for f in range(1, end_f + 1, 4):
        u = (f - 1) / max(1.0, float(end_f - 1))
        drift_x = 0.004 * math.sin(u * math.pi * 2.0) if not loop_mode else 0.0
        drift_z = 0.003 * math.cos(u * math.pi * 1.5) if not loop_mode else 0.0
        co.location = Vector((-0.14 + drift_x, -0.76, 0.14 + drift_z))
        co.keyframe_insert("location", frame=f)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


def build_scene(samples=88, res_scale=100, save_blend=None):
    return build_savanna_macro_scene(samples=samples, res_scale=res_scale, loop_mode=False, save_blend=save_blend)


if __name__ == "__main__":
    run_shot_cli("S01", build_scene, default_frames="10,48")
