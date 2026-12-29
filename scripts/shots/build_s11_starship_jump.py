#!/usr/bin/env python3
"""
EVOLUTION — Shot S11: Interstellar Starship & Relativistic Light-Speed Jump (96 frames = 4.0s @ 24 fps)
24mm f/2.8 sweeping exterior orbital hero shot -> locked axial punch into 3D Doppler light-speed!

Physical Transitions T8 & T9:
- f01..f24: Upper Moon rocket payload fairing petals hinge open like precision mechanical shutters,
  unfolding dark ceramic-titanium hull plates, radiating heat-sink truss fins & twin glowing
  cyan-white fusion drive rings into a sleek interstellar starship!
- f25..f70: Sweeping 24mm orbital arc locks axial behind the starship as fusion rings flare up to
  blinding luminosity against crisp deep-space stars.
- T9 (f71..f96): Real 3D relativistic light-speed jump! Hundreds of 3D star cylinders around the
  flight corridor elongate radially via Doppler blue-shift into a crisp incandescent blue-white
  tunnel -> instantaneous snap to pure pitch-black silence at f96 (entering Shot S12)!
"""

import math
import os
import random
import sys
import bpy
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.shots.build_t5_bullet_to_fighter import _make_lathed_mesh, _make_airfoil_wing
from scripts.shots.film_common import (
    configure_cycles_film, setup_compositor_film,
    make_weathered_metal_mat, make_emissive_mat, smoothstep, run_shot_cli,
)


def build_scene(samples=80, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=96, exposure=0.05)
    setup_compositor_film(scene, glare_thresh=1.05, glare_mix=-0.65)

    # Pitch-black deep-space starfield world + crisp distant sun key
    w = bpy.data.worlds.new("DeepSpaceStarshipWorld"); scene.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord"); vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 300.0
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.0; rmp.color_ramp.elements[0].color = (2.8, 3.0, 3.5, 1.0)
    rmp.color_ramp.elements[1].position = 0.032; rmp.color_ramp.elements[1].color = (0.0003, 0.0005, 0.0010, 1.0)
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sd = bpy.data.lights.new("DeepSpaceSun", type="SUN"); sd.energy = 7.5; sd.color = (0.94, 0.96, 1.0); sd.angle = math.radians(0.5)
    so = bpy.data.objects.new("DeepSpaceSun", sd); scene.collection.objects.link(so)
    so.rotation_euler = Vector((-0.65, -0.55, -0.45)).normalized().to_track_quat("-Z", "Y").to_euler()

    mat_ceramic = make_weathered_metal_mat("MAT_StarshipCeramic", (0.12, 0.13, 0.16), metal=0.72, rough_min=0.16, rough_max=0.38)
    mat_titan = make_weathered_metal_mat("MAT_StarshipTitanium", (0.52, 0.55, 0.58), metal=0.92, rough_min=0.14, rough_max=0.34)
    mat_white = make_weathered_metal_mat("MAT_FairingShell", (0.85, 0.84, 0.82), metal=0.22, rough_min=0.28, rough_max=0.45)

    # Dynamic glowing fusion ring & Doppler star-streak materials
    mat_fusion = make_emissive_mat("MAT_FusionDriveRing", (0.42, 0.82, 1.0), strength=40.0)
    fusion_bsdf = mat_fusion.node_tree.nodes["Principled BSDF"]
    mat_streak = make_emissive_mat("MAT_DopplerStarStreak", (0.72, 0.90, 1.0), strength=28.0)
    streak_bsdf = mat_streak.node_tree.nodes["Principled BSDF"]
    mat_flash = make_emissive_mat("MAT_JumpWhiteout", (0.85, 0.95, 1.0), strength=0.0)
    flash_bsdf = mat_flash.node_tree.nodes["Principled BSDF"]

    # ---- INTERSTELLAR STARSHIP ASSEMBLY (+Y forward!) ----
    ship = bpy.data.objects.new("Hero_Starship", None); scene.collection.objects.link(ship)

    # Sleek tapered ceramic-titanium central spine & forward habitat/sensor prow
    hull_prof = [
        (-7.5, 0.85), (-5.5, 1.25), (-2.0, 1.35), (2.5, 1.15), (5.5, 0.72), (7.8, 0.28), (8.8, 0.04),
    ]
    hull = _make_lathed_mesh("Starship_CoreHull", hull_prof, segments=40)
    hull.data.materials.append(mat_ceramic); hull.parent = ship

    # Mechanical Fairing Petals (f1..20 hinge open like precision shutters and jettison cleanly!)
    petals = []
    for pi in range(4):
        pp = bpy.data.objects.new(f"FairingPetalPiv_{pi}", None); scene.collection.objects.link(pp); pp.parent = ship
        pp.location = (0, 2.0, 0); pp.rotation_euler = (0, math.radians(pi * 90.0), 0)
        bpy.ops.mesh.primitive_cube_add(location=(1.32, 1.5, 0), scale=(0.14, 4.2, 0.95))
        pm = bpy.context.active_object; pm.name = f"FairingPetal_{pi}"; pm.data.materials.append(mat_white); pm.parent = pp
        petals.append((pp, pm))

    # 3 Radial Heat-Sink Radiator Wings / Structural Truss Spars unfolding mechanically f10..28!
    fins = []
    for fi in range(3):
        fp = bpy.data.objects.new(f"StarFinPiv_{fi}", None); scene.collection.objects.link(fp); fp.parent = ship
        fp.location = (0, -2.2, 0); fp.rotation_euler = (0, math.radians(fi * 120.0 + 30.0), 0)
        fm = _make_airfoil_wing(f"StarshipFin_{fi}", 1.0, span=5.2, root_chord=4.6, tip_chord=1.2, root_thick=0.22, tip_thick=0.06)
        fm.data.materials.append(mat_titan); fm.parent = fp
        fins.append(fp)

    # Twin Concentric Alcubierre / Fusion Drive Rings around aft spine!
    rings = []
    for ri, (ry, rrad) in enumerate([(-4.8, 3.6), (-6.8, 2.8)]):
        bpy.ops.mesh.primitive_torus_add(major_radius=rrad, minor_radius=0.22, major_segments=56, minor_segments=16, location=(0, ry, 0), rotation=(math.radians(90), 0, 0))
        rg = bpy.context.active_object; rg.name = f"FusionRing_{ri}"
        for p in rg.data.polygons: p.use_smooth = True
        rg.data.materials.append(mat_fusion); rg.parent = ship
        rings.append(rg)

    # Central fusion core glow light
    fl = bpy.data.lights.new("FusionDriveLight", type="POINT"); fl.color = (0.45, 0.84, 1.0); fl.shadow_soft_size = 1.8
    flo = bpy.data.objects.new("FusionDriveLight", fl); flo.location = (0, -6.5, 0); flo.parent = ship; scene.collection.objects.link(flo)

    # ---- REAL 3D RELATIVISTIC DOPPLER STAR-STREAK TUNNEL (280 razor-thin 3D star needles along +Y!) ----
    # Note: cylinder axis is local Z -> rotated 90 deg around X so local Z points cleanly along world +Y!
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.016, depth=1.0, location=(0, 0, -500), rotation=(math.radians(90), 0, 0))
    star_src = bpy.context.active_object; star_src.data.materials.append(mat_streak)
    rng = random.Random(1111)
    star_objs = []
    for si in range(280):
        ang = rng.uniform(0, 6.283)
        rad = rng.uniform(7.5, 44.0)
        sy = rng.uniform(25.0, 390.0)
        so_i = bpy.data.objects.new(f"WarpStar_{si}", star_src.data)
        scene.collection.objects.link(so_i)
        so_i.location = (math.cos(ang) * rad, sy, math.sin(ang) * rad)
        so_i.rotation_euler = (math.radians(90), 0, 0)
        star_objs.append(so_i)

    # ---- 24mm f/2.8 SWEEPING ORBIT -> LOCKED AXIAL PUNCH CAMERA ----
    target = bpy.data.objects.new("CamTarget_S11", None); scene.collection.objects.link(target)
    cd = bpy.data.cameras.new("Cam_S11_24mm")
    cd.lens = 24.0; cd.sensor_width = 36.0; cd.clip_end = 4000.0
    cd.dof.use_dof = True; cd.dof.focus_object = target; cd.dof.aperture_fstop = 4.0
    co = bpy.data.objects.new("Cam_S11_24mm", cd); scene.collection.objects.link(co); scene.camera = co
    tt = co.constraints.new("TRACK_TO"); tt.target = target; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"

    # Subtle blue-white relativistic jump flash shell right at f91..94 -> instant pitch-black snap f95..96!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.2, location=(0, 0, 0))
    flash_dom = bpy.context.active_object; flash_dom.name = "JumpFlashShell"; flash_dom.data.materials.append(mat_flash)
    flash_dom.parent = co; flash_dom.location = (0, 0, -2.5)

    for f in range(1, 97):
        u = (f - 1) / 95.0
        m_open = smoothstep(2.0, 24.0, float(f))
        m_jump = smoothstep(68.0, 92.0, float(f))
        cut_black = 1.0 if f >= 94 else 0.0

        # Starship cruises smoothly f1..72, then punches forward exponentially into light speed f73..93!
        ship_y = u * 90.0 + (m_jump ** 3.2) * 320.0
        ship.location = (0.0, ship_y, 0.0)
        ship.rotation_euler = (0.0, math.radians(u * 22.0 * (1.0 - m_jump)), 0.0)
        ship.keyframe_insert("location", frame=f)
        ship.keyframe_insert("rotation_euler", frame=f)

        # Fairing petals peel back 65 deg & drift behind ship
        for pi, (pp, pm) in enumerate(petals):
            pm.location = (1.32 + m_open * 3.8, 1.5 - m_open * 16.0, 0.0)
            pm.rotation_euler = (0.0, 0.0, math.radians(-m_open * 55.0))
            sc = max(0.001, 1.0 - smoothstep(18.0, 30.0, float(f)))
            pm.scale = (0.14 * sc, 4.2 * sc, 0.95 * sc)
            pm.keyframe_insert("location", frame=f)
            pm.keyframe_insert("rotation_euler", frame=f)
            pm.keyframe_insert("scale", frame=f)

        # Radiator fins & fusion rings unfold cleanly
        for fp in fins:
            fs = max(0.01, smoothstep(8.0, 28.0, float(f)))
            fp.scale = (fs, fs, fs); fp.keyframe_insert("scale", frame=f)
        for rg in rings:
            rs = max(0.01, smoothstep(10.0, 26.0, float(f)))
            rg.scale = (rs, rs, rs); rg.keyframe_insert("scale", frame=f)

        # Fusion drive builds steadily -> bright relativistic flare -> instant black cut at f94!
        em_val = (18.0 + 75.0 * m_jump) * (1.0 - cut_black)
        fusion_bsdf.inputs["Emission Strength"].default_value = em_val
        fusion_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        fl.energy = (35000.0 + 280000.0 * m_jump) * (1.0 - cut_black)
        fl.keyframe_insert("energy", frame=f)

        # 3D Star needles stay hidden until T9 jump (f66..93), then stretch strictly along local Z (= world +Y) into razor-thin laser streaks!
        s_len = (0.001 if f < 66 else (1.5 + (m_jump ** 2.0) * 110.0)) * (1.0 - cut_black)
        s_rad = 0.001 if (f < 66 or cut_black > 0.5) else 1.0
        for so_i in star_objs:
            so_i.scale = (s_rad, s_rad, s_len)
            so_i.keyframe_insert("scale", frame=f)

        # Camera sweeps cleanly around full sleek starship -> locked dead-center behind fusion rings for relativistic punch!
        cam_orb = Vector((-18.5, 13.5, 6.2))
        cam_axial = Vector((0.0, -21.0, 2.0))
        c_m = smoothstep(0.0, 0.72, u)
        base_ship_y = u * 90.0 + (m_jump ** 2.4) * 140.0
        co.location = Vector((0, base_ship_y, 0)) + cam_orb.lerp(cam_axial, c_m)
        co.keyframe_insert("location", frame=f)
        target.location = Vector((0, ship_y + 1.0, 0))
        target.keyframe_insert("location", frame=f)

        # Brief crisp blue-white Doppler flash at f90..93 -> pitch-black vacuum cut at f94..96!
        if 89 <= f <= 93:
            f_str = 18.0 * smoothstep(89.0, 92.0, float(f))
            f_sc = 1.0
        elif f >= 94:
            f_str = 0.0
            f_sc = 1.0  # solid black shutter to guarantee pure pitch-black cut into silent exoplanet!
        else:
            f_str = 0.0
            f_sc = 0.001
        flash_dom.scale = (f_sc, f_sc, f_sc); flash_dom.keyframe_insert("scale", frame=f)
        flash_bsdf.inputs["Emission Strength"].default_value = f_str
        flash_bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
        flash_bsdf.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


if __name__ == "__main__":
    run_shot_cli("S11", build_scene, default_frames="18,62,88")
