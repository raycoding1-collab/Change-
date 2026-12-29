#!/usr/bin/env python3
"""
EVOLUTION — Shot S07: Industrial Rainy Macro Bullet (120 frames = 5.0s @ 24 fps)
90mm f/2.0 extreme macro tracking a tiny, violent spinning copper-brass spitzer bullet
across a rain-soaked Victorian industrial city!

Physical Transition T4 (f01..f14):
- Off-axis orange gunpowder flash illuminates the frame; rough cast-iron cannonball slag
  flakes shear away revealing the tiny gleaming rifled copper-brass spitzer bullet spinning
  violently through glistening falling raindrops!
- Crosses rain-slicked brick factories, smoking tall chimneys, a stone viaduct with a steaming
  iron locomotive, sagging telegraph wires, and warm glowing amber first tungsten light bulbs,
  racing straight toward a towering white locomotive steam wall at f110..f120 (entry into T5)!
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

from scripts.shots.build_t5_bullet_to_fighter import _make_lathed_mesh, make_weathered_metal_mat as make_morph_metal
from scripts.shots.film_common import (
    configure_cycles_film, setup_compositor_film, setup_hdri_world,
    make_pbr_tex_mat, make_volume_plume_mat, make_emissive_mat,
    smoothstep, run_shot_cli,
)


def build_scene(samples=96, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=120, exposure=0.05)
    setup_compositor_film(scene, glare_thresh=1.25, glare_mix=-0.75, mist_color=(0.14, 0.17, 0.22), mist_strength=0.35)

    # Rain-soaked Victorian overcast dusk HDRI + cool wet rain rim light
    setup_hdri_world(
        scene, "bloem_train_track_cloudy_4k.exr", rot_z_deg=30.0, strength=0.34,
        sun_dir=(-0.55, 0.35, -0.75), sun_energy=1.6, sun_color=(0.74, 0.82, 0.96), sun_angle_deg=4.0,
    )
    scene.world.mist_settings.use_mist = True
    scene.world.mist_settings.start = 10.0
    scene.world.mist_settings.depth = 90.0
    scene.world.mist_settings.falloff = "QUADRATIC"

    mat_brass = make_morph_metal("MAT_RifledCopperBrass", (0.88, 0.50, 0.19, 1.0), (0.88, 0.50, 0.19, 1.0), metal=0.92, rough_min=0.14, rough_max=0.34)
    mat_iron = make_morph_metal("MAT_WetLocomotiveIron", (0.07, 0.075, 0.085, 1.0), (0.07, 0.075, 0.085, 1.0), metal=0.84, rough_min=0.16, rough_max=0.38)
    mat_brick = make_pbr_tex_mat("MAT_RainSlickBrick", "brick_4", uv_scale=0.85, val_mult=0.28, rough_range=(0.16, 0.36), use_box=True)
    mat_bulb = make_emissive_mat("MAT_FirstTungstenBulb", (1.0, 0.64, 0.22), strength=58.0)
    mat_steam = make_volume_plume_mat("MAT_LocomotiveSteamS07", color=(0.82, 0.85, 0.90), density=1.4, anisotropy=0.58)

    # ---- HERO LATHED RIFLED SPITZER BULLET (+Y nose, boat-tail, engraved cannelure groove!) ----
    hero = bpy.data.objects.new("Hero_IndustrialBullet", None); scene.collection.objects.link(hero)
    bullet_profile = [
        (-1.12, 0.24), (-0.88, 0.34), (-0.22, 0.34), (-0.18, 0.31), (-0.10, 0.31),
        (-0.06, 0.34), ( 0.42, 0.34), ( 0.72, 0.31), ( 1.05, 0.24), ( 1.38, 0.14),
        ( 1.62, 0.05), ( 1.72, 0.004),
    ]
    bullet = _make_lathed_mesh("Hero_SpitzerBullet_S07", bullet_profile, segments=48, groove_y=(-0.82, 0.38))
    bullet.data.materials.append(mat_brass)
    bullet.scale = (0.16, 0.16, 0.16)  # crisp macro bullet proportions (~45cm model scale in 120m city)
    bullet.parent = hero

    # T4 Off-axis gunpowder flash + shearing cast-iron slag flakes (f1..14)
    ld_flash = bpy.data.lights.new("T4_EntryFlash", type="POINT")
    ld_flash.color = (1.0, 0.56, 0.14); ld_flash.shadow_soft_size = 0.6
    lo_flash = bpy.data.objects.new("T4_EntryFlash", ld_flash)
    lo_flash.location = (1.6, 1.5, 0.4); scene.collection.objects.link(lo_flash)
    for f, e in [(1, 18000.0), (6, 4500.0), (14, 0.0)]:
        ld_flash.energy = e; ld_flash.keyframe_insert("energy", frame=f)

    rng = random.Random(707)
    slag_bits = []
    for si in range(8):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.045, location=(0, 0, 0))
        sl = bpy.context.active_object; sl.name = f"SlagFlake_{si}"; sl.data.materials.append(mat_iron); sl.parent = hero
        slag_bits.append((sl, Vector((rng.uniform(-1.2, 1.2), rng.uniform(-1.5, 0.3), rng.uniform(-1.0, 1.0)))))

    for f in range(1, 121):
        u = (f - 1) / 119.0
        hero.location = (0.0, u * 54.0, 0.0)
        hero.rotation_euler = (0.0, math.radians(f * 36.0), 0.0)
        hero.keyframe_insert("location", frame=f)
        hero.keyframe_insert("rotation_euler", frame=f)
        for sl, vel in slag_bits:
            t_s = smoothstep(1.0, 16.0, float(f))
            sl.location = vel * t_s * 1.6
            s_sc = max(0.001, 1.0 - t_s)
            sl.scale = (s_sc, s_sc * 0.4, s_sc)
            sl.keyframe_insert("location", frame=f)
            sl.keyframe_insert("scale", frame=f)

    # ---- RAINY VICTORIAN INDUSTRIAL CITY CORRIDOR (Y=0..65) ----
    def box(name, loc, scl, mat, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=[math.radians(a) for a in rot])
        o = bpy.context.active_object; o.name = name; o.scale = scl; o.data.materials.append(mat); return o

    def cyl(name, loc, scl, mat, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, location=loc, rotation=[math.radians(a) for a in rot])
        o = bpy.context.active_object; o.name = name; o.scale = scl; o.data.materials.append(mat); return o

    # Stone & brick railway viaduct + roaring steam locomotive moving along viaduct!
    box("Ind_Viaduct", (14.5, 32.0, -5.8), (2.8, 36.0, 2.8), mat_brick)
    train = bpy.data.objects.new("SteamLocomotive", None); scene.collection.objects.link(train)
    b1 = cyl("Loco_Boiler", (0, 0, 0), (1.15, 1.15, 4.4), mat_iron, rot=(90, 0, 0)); b1.parent = train
    b2 = cyl("Loco_Stack", (0, 3.2, 1.8), (0.38, 0.38, 1.3), mat_iron); b2.parent = train
    b3 = box("Loco_Cab", (0, -4.6, 0.6), (1.25, 1.4, 1.6), mat_iron); b3.parent = train
    b4 = box("Loco_Cars", (0, -13.0, 0.2), (1.2, 6.5, 1.3), mat_iron); b4.parent = train
    # Warm glowing firebox & headlight on locomotive
    hl = bpy.data.lights.new("LocoHeadlight", type="POINT"); hl.energy = 6000.0; hl.color = (1.0, 0.72, 0.30)
    hlo = bpy.data.objects.new("LocoHeadlight", hl); hlo.location = (0, 4.8, 0.4); hlo.parent = train; scene.collection.objects.link(hlo)
    for f, ty in [(1, 18.0), (120, 56.0)]:
        train.location = (13.6, ty, -1.6); train.keyframe_insert("location", frame=f)

    # Factories & towering smokestacks flanking both sides
    for fi, (fx, fy, fh) in enumerate([(23, 8, 10), (25, 22, 13), (22, 38, 11), (24, 52, 12), (-16, 16, 10), (-18, 34, 12)]):
        box(f"Ind_Factory_{fi}", (fx, fy, fh * 0.5 - 8.5), (4.5, 4.2, fh), mat_brick)
        cyl(f"Ind_Stack_{fi}", (fx - 1.6, fy + 1.4, fh - 4.0), (0.58, 0.58, 7.2), mat_brick)

    # First glowing amber tungsten light bulbs along streetlamps & factory windows (vivid warm bokeh!)
    for li, (lx, ly, lz) in enumerate([
        (7.5, 7.0, 0.8), (9.5, 14.0, -0.4), (7.2, 22.0, 1.2), (10.5, 30.0, 0.1),
        (8.0, 38.0, 1.0), (9.8, 46.0, -0.2), (-6.5, 15.0, 0.7), (-7.2, 32.0, -0.4),
    ]):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(lx, ly, lz))
        b = bpy.context.active_object; b.name = f"TungstenBulb_{li}"; b.data.materials.append(mat_bulb)
        ld = bpy.data.lights.new(f"BulbLight_{li}", type="POINT"); ld.energy = 850.0; ld.color = (1.0, 0.62, 0.20); ld.shadow_soft_size = 0.25
        lo = bpy.data.objects.new(f"BulbLight_{li}", ld); lo.location = (lx - 0.5, ly, lz); scene.collection.objects.link(lo)

    # Sagging telegraph wires & wooden poles crossing corridor
    for wi in range(6):
        wy = 8.0 + wi * 8.5
        cyl(f"TelegraphPole_{wi}", (5.8, wy, -1.5), (0.14, 0.14, 4.8), mat_iron)
        cyl(f"TelegraphWireA_{wi}", (0.0, wy, 1.15), (0.012, 0.012, 16.0), mat_iron, rot=(0, 90, 6))
        cyl(f"TelegraphWireB_{wi}", (0.0, wy + 0.4, 1.65), (0.012, 0.012, 16.0), mat_iron, rot=(0, 90, 6))

    # Glistening falling raindrops near macro bullet path (Y=1..55)
    rain_m = bpy.data.materials.new("MAT_RaindropS07")
    rain_m.use_nodes = True
    rbsdf = rain_m.node_tree.nodes["Principled BSDF"]
    rbsdf.inputs["Transmission Weight"].default_value = 0.96; rbsdf.inputs["Roughness"].default_value = 0.02; rbsdf.inputs["IOR"].default_value = 1.333
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.012, location=(0, 0, -50))
    drop_src = bpy.context.active_object; drop_src.data.materials.append(rain_m)
    for ri in range(110):
        d = bpy.data.objects.new(f"Raindrop_{ri}", drop_src.data); scene.collection.objects.link(d)
        d.scale = (0.65, 0.65, 2.3)
        rx, ry, rz0 = rng.uniform(-1.8, 1.8), rng.uniform(0.5, 56.0), rng.uniform(-0.8, 2.4)
        d.location = (rx, ry, rz0); d.keyframe_insert("location", frame=1)
        d.location = (rx - 0.5, ry, rz0 - 9.0); d.keyframe_insert("location", frame=120)

    # Towering locomotive steam wall waiting at corridor exit (Y=58, launching directly into S08/T5!)
    for pi, (px, py, pz, pr) in enumerate([(0.5, 58.0, 0.5, 6.5), (5.5, 56.0, -0.5, 6.0)]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=pr, location=(px, py, pz))
        bpy.context.active_object.data.materials.append(mat_steam)

    # ---- 90mm f/2.2 EXTREME MACRO CHASE CAMERA (bullet sharp in left-center third, warm city bokeh right!) ----
    target = bpy.data.objects.new("CamTarget_S07", None); scene.collection.objects.link(target)
    cd = bpy.data.cameras.new("Cam_S07_90mm")
    cd.lens = 90.0; cd.sensor_width = 36.0; cd.clip_start = 0.01; cd.clip_end = 1000.0
    cd.dof.use_dof = True; cd.dof.focus_object = target; cd.dof.aperture_fstop = 4.2; cd.dof.aperture_blades = 7
    co = bpy.data.objects.new("Cam_S07_90mm", cd); scene.collection.objects.link(co); scene.camera = co
    tt = co.constraints.new("TRACK_TO"); tt.target = target; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"

    for f in range(1, 121, 2):
        scene.frame_set(f)
        hp = hero.location.copy()
        u = (f - 1) / 119.0
        # Sweeps smoothly around the spinning bullet from left-front macro -> slightly tighter 3/4 side macro!
        off = Vector((-1.60, 0.85, 0.14)).lerp(Vector((-1.35, 0.55, -0.06)), u)
        co.location = hp + off + Vector((0, 0, 0.012 * math.sin(f * 0.45)))
        co.keyframe_insert("location", frame=f)
        target.location = hp + Vector((0.0, 0.10, 0.0))
        target.keyframe_insert("location", frame=f)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


if __name__ == "__main__":
    run_shot_cli("S07", build_scene, default_frames="8,60,112")
