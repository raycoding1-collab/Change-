#!/usr/bin/env python3
"""
EVOLUTION — Shot S09: Climbing Rocket -> Night Megacity Supersonic Jet (144 frames = 6.0s @ 24 fps)
- S09A (f001..f048): 35mm steep low-angle chase climbing into cobalt stratosphere across blinding
  high-altitude sun glare (T6a): prop blades fold flush, wings sweep into fins, fuselage telescopes
  into a sleek early liquid-fuel rocket roaring skyward with crisp Mach-diamond exhaust!
- S09B (f049..f144): Plunges through dark storm-cloud deck (T6b, f44..56), fins mechanically articulate
  outward into swept stealth delta wings & twin vectoring blue-orange afterburners! 24mm aggressive
  wide-angle chase screaming low through a rain-slicked night megacity canyon of glowing LED screens,
  streaming traffic rivers, wet obsidian asphalt & hovering illuminated drones!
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
    ASSETS_ROOT, configure_cycles_film, setup_compositor_film,
    make_pbr_tex_mat, make_volume_plume_mat, make_weathered_metal_mat,
    make_emissive_mat, smoothstep, run_shot_cli,
)


def build_scene(samples=96, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=144, exposure=0.05)
    scene.cycles.volume_step_rate = 5.5
    scene.cycles.volume_max_steps = 64
    setup_compositor_film(scene, glare_thresh=1.15, glare_mix=-0.72)

    # Continuous sky lighting: high-altitude cobalt day -> dark storm cloud occlusion (f44..56) -> midnight megacity!
    w = bpy.data.worlds.new("S09_RocketToNightCityWorld")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    env_day = nt.nodes.new("ShaderNodeTexEnvironment")
    env_day.image = bpy.data.images.load(os.path.join(ASSETS_ROOT, "hdris", "kloofendal_48d_partly_cloudy_puresky_4k.exr"), check_existing=True)
    env_night = nt.nodes.new("ShaderNodeTexEnvironment")
    env_night.image = bpy.data.images.load(os.path.join(ASSETS_ROOT, "hdris", "moonless_golf_4k.exr"), check_existing=True)
    bg_day = nt.nodes.new("ShaderNodeBackground"); bg_day.inputs["Strength"].default_value = 0.85
    bg_night = nt.nodes.new("ShaderNodeBackground"); bg_night.inputs["Strength"].default_value = 0.25
    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], env_day.inputs["Vector"])
    nt.links.new(tc.outputs["Generated"], env_night.inputs["Vector"])
    nt.links.new(env_day.outputs["Color"], bg_day.inputs["Color"])
    nt.links.new(env_night.outputs["Color"], bg_night.inputs["Color"])
    nt.links.new(bg_day.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_night.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Switch strictly inside T6b storm-cloud deck (f45..55) — zero overlapping worlds!
    mix_sh.inputs["Fac"].default_value = 0.0; mix_sh.inputs["Fac"].keyframe_insert("default_value", frame=45)
    mix_sh.inputs["Fac"].default_value = 1.0; mix_sh.inputs["Fac"].keyframe_insert("default_value", frame=55)

    # High-altitude sun key (blazing T6a sun glare f1..20, extinguished inside storm cloud f46!)
    sd = bpy.data.lights.new("StratosphereSun", type="SUN")
    sd.color = (1.0, 0.92, 0.78); sd.angle = math.radians(1.0)
    so = bpy.data.objects.new("StratosphereSun", sd); scene.collection.objects.link(so)
    so.rotation_euler = Vector((-0.45, 0.75, -0.45)).normalized().to_track_quat("-Z", "Y").to_euler()
    for f, e in [(1, 14.0), (16, 8.5), (45, 7.0), (54, 0.0)]:
        sd.energy = e; sd.keyframe_insert("energy", frame=f)

    # Materials (smooth machined titanium & radar-absorbent stealth composite — zero coarse noise!)
    mat_rocket = make_weathered_metal_mat("MAT_RocketWhiteTitanium", (0.76, 0.77, 0.79), metal=0.65, rough_min=0.18, rough_max=0.34, bump_str=0.04)
    mat_stealth = make_weathered_metal_mat("MAT_StealthJetComposite", (0.12, 0.14, 0.17), metal=0.80, rough_min=0.16, rough_max=0.30, bump_str=0.03)
    mat_afterburn = make_emissive_mat("MAT_MachAfterburner", (0.35, 0.72, 1.0), strength=42.0)
    mat_plume_core = make_emissive_mat("MAT_RocketMachDiamond", (1.0, 0.68, 0.25), strength=38.0)
    mat_cloud = make_volume_plume_mat("MAT_StormDeckCloud", color=(0.24, 0.28, 0.36), density=1.7, anisotropy=0.45)

    # ---- HERO TRANSFORMING VEHICLE: Liquid-Fuel Climbing Rocket -> Twin-Engine Stealth Jet ----
    hero = bpy.data.objects.new("Hero_RocketToJet", None); scene.collection.objects.link(hero)

    # Sleek rocket/jet core nose & fuselage (+Y nose)
    fus_prof = [
        (-3.4, 0.36), (-2.2, 0.44), (0.6, 0.44), (1.8, 0.34), (2.9, 0.16), (3.6, 0.006),
    ]
    fus = _make_lathed_mesh("Hero_RocketJetBody", fus_prof, segments=36)
    fus.data.materials.append(mat_rocket); fus.parent = hero

    # Swept Delta Wings (folded back as rocket fins f1..46 -> articulate outward into stealth delta wings f47..58!)
    wp_l = bpy.data.objects.new("JetWingPiv_L", None); scene.collection.objects.link(wp_l); wp_l.parent = hero
    wp_r = bpy.data.objects.new("JetWingPiv_R", None); scene.collection.objects.link(wp_r); wp_r.parent = hero
    wp_l.location = (-0.36, -0.35, -0.05); wp_r.location = (0.36, -0.35, -0.05)
    wl = _make_airfoil_wing("JetWing_L", -1.0, span=3.6, root_chord=2.8, tip_chord=0.55, root_thick=0.15, tip_thick=0.04)
    wr = _make_airfoil_wing("JetWing_R",  1.0, span=3.6, root_chord=2.8, tip_chord=0.55, root_thick=0.15, tip_thick=0.04)
    wl.data.materials.append(mat_stealth); wl.parent = wp_l
    wr.data.materials.append(mat_stealth); wr.parent = wp_r

    # Twin canted vertical stealth tails (emerge f46..58)
    tv_l = _make_airfoil_wing("JetTail_L", 1.0, span=1.35, root_chord=1.25, tip_chord=0.42, root_thick=0.08, tip_thick=0.025)
    tv_r = _make_airfoil_wing("JetTail_R", 1.0, span=1.35, root_chord=1.25, tip_chord=0.42, root_thick=0.08, tip_thick=0.025)
    tv_l.location = (-0.42, -2.6, 0.15); tv_l.rotation_euler = (0, math.radians(-68), 0); tv_l.data.materials.append(mat_stealth); tv_l.parent = hero
    tv_r.location = ( 0.42, -2.6, 0.15); tv_r.rotation_euler = (0, math.radians(-112), 0); tv_r.data.materials.append(mat_stealth); tv_r.parent = hero

    # Tinted stealth fighter canopy
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0, location=(0, 0.85, 0.36))
    canopy = bpy.context.active_object; canopy.name = "JetCanopy"; canopy.scale = (0.34, 1.35, 0.28)
    canopy.data.materials.append(make_weathered_metal_mat("MAT_GoldTintCanopy", (0.55, 0.42, 0.16), metal=0.95, rough_min=0.04, rough_max=0.08, bump_str=0.01))
    canopy.parent = hero

    # Twin Afterburner Mach-Diamond Exhaust Cones (single orange rocket core f1..48 -> twin blue-violet afterburners f50..144!)
    ex_l = _make_lathed_mesh("Exhaust_L", [(-2.6, 0.01), (-1.4, 0.24), (0.0, 0.28)], segments=20)
    ex_r = _make_lathed_mesh("Exhaust_R", [(-2.6, 0.01), (-1.4, 0.24), (0.0, 0.28)], segments=20)
    ex_l.data.materials.append(mat_afterburn); ex_l.parent = hero
    ex_r.data.materials.append(mat_afterburn); ex_r.parent = hero
    ex_c = _make_lathed_mesh("RocketCoreExhaust", [(-4.2, 0.02), (-1.8, 0.36), (0.0, 0.34)], segments=20)
    ex_c.data.materials.append(mat_plume_core); ex_c.parent = hero

    # Afterburner point light casting dramatic electric-blue reflections on wet skyscrapers!
    al = bpy.data.lights.new("AfterburnerGlow", type="POINT"); al.energy = 45000.0; al.color = (0.38, 0.72, 1.0); al.shadow_soft_size = 0.8
    alo = bpy.data.objects.new("AfterburnerGlow", al); alo.location = (0, -4.4, 0); alo.parent = hero; scene.collection.objects.link(alo)

    # Animate continuous trajectory:
    for f in range(1, 145):
        m_jet = smoothstep(45.0, 58.0, float(f))
        if f <= 48:
            t = (f - 1) / 47.0
            pos = Vector((0.0, t * 72.0, t * 44.0))
            rot = Vector((math.radians(32.0 - 12.0 * t), math.radians(f * 3.5), 0.0))
        else:
            t = (f - 48) / 96.0
            y = 72.0 + t * 265.0
            z = 44.0 * (1.0 - smoothstep(0.0, 0.22, t)) + 13.5 * smoothstep(0.0, 0.22, t) + 3.0 * math.sin(t * math.pi * 2.2)
            x = math.sin(t * math.pi * 2.5) * 7.0 * smoothstep(0.10, 0.35, t)
            bank = -math.cos(t * math.pi * 2.5) * 42.0 * smoothstep(0.15, 0.40, t)
            pitch = -22.0 * (1.0 - smoothstep(0.0, 0.24, t)) + 16.0 * smoothstep(0.82, 1.0, t)
            pos = Vector((x, y, z))
            rot = Vector((math.radians(pitch), math.radians(bank), math.radians(-math.cos(t * math.pi * 2.5) * 8.0)))

        hero.location = pos
        hero.rotation_euler = (rot.x, rot.y, rot.z)
        hero.keyframe_insert("location", frame=f)
        hero.keyframe_insert("rotation_euler", frame=f)

        wp_l.rotation_euler = (0, 0, math.radians((1.0 - m_jet) * 58.0))
        wp_r.rotation_euler = (0, 0, math.radians(-(1.0 - m_jet) * 58.0))
        ws = 0.28 + 0.72 * m_jet
        wp_l.scale = (ws, 0.45 + 0.55 * m_jet, 1.0)
        wp_r.scale = (ws, 0.45 + 0.55 * m_jet, 1.0)
        for wp in (wp_l, wp_r):
            wp.keyframe_insert("rotation_euler", frame=f)
            wp.keyframe_insert("scale", frame=f)

        tv_l.scale = (max(0.01, m_jet), max(0.01, m_jet), max(0.01, m_jet))
        tv_r.scale = (max(0.01, m_jet), max(0.01, m_jet), max(0.01, m_jet))
        canopy.scale = (0.34 * max(0.01, m_jet), 1.35 * max(0.01, m_jet), 0.28 * max(0.01, m_jet))
        for o in (tv_l, tv_r, canopy):
            o.keyframe_insert("scale", frame=f)

        ex_c.location = (0, -3.4, 0)
        ex_c.scale = (max(0.01, 1.0 - m_jet), max(0.01, 1.0 - m_jet), max(0.01, 1.0 - m_jet))
        ex_c.keyframe_insert("scale", frame=f)
        ex_l.location = (-0.34 * m_jet, -3.4, -0.05)
        ex_r.location = ( 0.34 * m_jet, -3.4, -0.05)
        ab_pulse = 0.90 + 0.18 * math.sin(f * 2.4)
        for ex in (ex_l, ex_r):
            ex.scale = (max(0.01, m_jet), max(0.01, m_jet * ab_pulse), max(0.01, m_jet))
            ex.keyframe_insert("location", frame=f)
            ex.keyframe_insert("scale", frame=f)

    # ---- T6b STORM CLOUD DECK BARRIER (Y=74..102, Z=28..48) ----
    for px, py, pz, pr in [(0, 82, 38, 16), (-14, 88, 34, 15), (14, 88, 35, 15), (0, 96, 30, 14)]:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=pr, location=(px, py, pz))
        bpy.context.active_object.data.materials.append(mat_cloud)

    # ---- ZONE B: RAIN-SLICKED NIGHT MEGACITY CANYON (strictly hidden during daytime S09A f1..49 -> ZERO world overlap!) ----
    city_objs = []
    bpy.ops.mesh.primitive_plane_add(size=360.0, location=(0, 250, 0.0))
    road = bpy.context.active_object; road.name = "WetCityAsphalt"
    road.data.materials.append(make_pbr_tex_mat("MAT_WetAsphalt", "asphalt_02", uv_scale=42.0, val_mult=0.14, rough_range=(0.06, 0.20)))
    city_objs.append(road)

    mat_glass = make_weathered_metal_mat("MAT_NightSkyscraper", (0.04, 0.06, 0.09), metal=0.88, rough_min=0.08, rough_max=0.20, bump_str=0.02)
    led_mats = [
        make_emissive_mat("MAT_LED_Cyan", (0.12, 0.78, 1.0), strength=18.0),
        make_emissive_mat("MAT_LED_Amber", (1.0, 0.52, 0.12), strength=18.0),
        make_emissive_mat("MAT_LED_Magenta", (0.95, 0.16, 0.55), strength=16.0),
        make_emissive_mat("MAT_LED_White", (0.92, 0.96, 1.0), strength=15.0),
    ]
    mat_tail = make_emissive_mat("MAT_TrafficRed", (1.0, 0.08, 0.04), strength=24.0)

    rng = random.Random(909)
    for row in range(18):
        by = 126.0 + row * 14.5
        for side in (-1.0, 1.0):
            bx = side * rng.uniform(28.0, 38.0)  # wide clean boulevard canyon — zero camera clipping!
            bh = rng.uniform(28.0, 72.0)
            bw = rng.uniform(6.5, 10.5)
            bpy.ops.mesh.primitive_cube_add(location=(bx, by, bh * 0.5), scale=(bw, rng.uniform(5.5, 9.0), bh * 0.5))
            bldg = bpy.context.active_object; bldg.name = f"Tower_{row}_{int(side)}"; bldg.data.materials.append(mat_glass)
            city_objs.append(bldg)
            lm = led_mats[(row + (0 if side < 0 else 2)) % len(led_mats)]
            bpy.ops.mesh.primitive_cube_add(
                location=(bx - side * (bw + 0.15), by, rng.uniform(12.0, min(42.0, bh - 5.0))),
                scale=(0.15, rng.uniform(2.5, 5.0), rng.uniform(4.0, 11.0)),
            )
            scr = bpy.context.active_object; scr.data.materials.append(lm)
            city_objs.append(scr)

    for ti in range(44):
        tx = rng.choice([-7.0, -3.5, 3.5, 7.0])
        ty = rng.uniform(124.0, 360.0)
        bpy.ops.mesh.primitive_cube_add(location=(tx, ty, 0.65), scale=(0.35, 1.4, 0.22))
        to = bpy.context.active_object; to.data.materials.append(mat_tail if tx > 0 else led_mats[3])
        city_objs.append(to)

    for di in range(16):
        dx, dy, dz = rng.uniform(-14.0, 14.0), rng.uniform(140.0, 330.0), rng.uniform(10.0, 26.0)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.38, location=(dx, dy, dz))
        dr = bpy.context.active_object; dr.name = f"CityDrone_{di}"; dr.data.materials.append(led_mats[0] if di % 2 == 0 else led_mats[1])
        city_objs.append(dr)

    for co_b in city_objs:
        co_b.hide_render = True; co_b.keyframe_insert("hide_render", frame=1)
        co_b.hide_render = True; co_b.keyframe_insert("hide_render", frame=49)
        co_b.hide_render = False; co_b.keyframe_insert("hide_render", frame=50)

    # ---- 35mm -> 24mm AGGRESSIVE CHASE CAMERA ----
    target = bpy.data.objects.new("CamTarget_S09", None); scene.collection.objects.link(target)
    cd = bpy.data.cameras.new("Cam_S09_Cam")
    cd.sensor_width = 36.0; cd.clip_end = 2000.0
    cd.dof.use_dof = True; cd.dof.focus_object = target; cd.dof.aperture_blades = 7
    co = bpy.data.objects.new("Cam_S09_Cam", cd); scene.collection.objects.link(co); scene.camera = co
    tt = co.constraints.new("TRACK_TO"); tt.target = target; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"

    for f in range(1, 145):
        scene.frame_set(f)
        hp = hero.location.copy()
        m_jet = smoothstep(42.0, 62.0, float(f))
        cd.lens = 35.0 * (1.0 - m_jet) + 24.0 * m_jet
        cd.keyframe_insert("lens", frame=f)
        cd.dof.aperture_fstop = 4.0 * (1.0 - m_jet) + 2.8 * m_jet
        cd.dof.keyframe_insert("aperture_fstop", frame=f)

        off_rocket = Vector((-5.5, -7.2, -2.4))
        off_jet = Vector((4.8 * math.sin(f * 0.04), -8.8, 2.2))
        co.location = hp + off_rocket.lerp(off_jet, m_jet)
        co.keyframe_insert("location", frame=f)
        target.location = hp + Vector((0.0, 3.5, 0.35))
        target.keyframe_insert("location", frame=f)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


if __name__ == "__main__":
    run_shot_cli("S09", build_scene, default_frames="20,52,108")
