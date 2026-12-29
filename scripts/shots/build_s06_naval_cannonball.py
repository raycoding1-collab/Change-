#!/usr/bin/env python3
"""
EVOLUTION — Shot S06: Naval Broadsides (108 frames = 4.5s @ 24 fps)
32mm f/2.8 low sea-skimming dutch-tilted fly-by between two 18th-century wooden warships.

Physical Transition T3 (f01..f16):
- Medieval arrow plunges into a billowing broadside black-powder smoke cloud; wooden shaft splinters
  away in flying embers while the steel bodkin folds/compresses into a heavy, pitted cast-iron
  cannonball spinning violently through the smoky naval corridor!
- Rockets between two towering three-masted wooden ships-of-the-line firing close-range fiery
  orange broadsides over dark stormy ocean swells, tattered canvas sails, rigging & flying splinters!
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

from scripts.shots.film_common import (
    configure_cycles_film, setup_compositor_film, setup_hdri_world,
    make_pbr_tex_mat, make_volume_plume_mat, make_weathered_metal_mat,
    make_emissive_mat, smoothstep, run_shot_cli,
)


def build_warship(name, x_pos, y_pos, yaw_deg, mat_hull, mat_sail, mat_iron, mat_fire, mat_smoke, fire_dir_x):
    """Build an atmospheric 18th-century multi-deck wooden warship with masts, billowing sails, gunports & broadside muzzle flashes."""
    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = (x_pos, y_pos, -1.0)
    root.rotation_euler = (0, 0, math.radians(yaw_deg))

    def part(pname, prim, loc, scl, mat, rot=(0, 0, 0)):
        if prim == "CUBE":
            bpy.ops.mesh.primitive_cube_add(location=loc, rotation=[math.radians(a) for a in rot])
        elif prim == "CYL":
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, location=loc, rotation=[math.radians(a) for a in rot])
        elif prim == "SPHERE":
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=loc)
        o = bpy.context.active_object; o.name = f"{name}_{pname}"; o.scale = scl
        o.data.materials.append(mat); o.parent = root
        return o

    # Layered wooden tumblehome hull + forecastle + quarterdeck + bowsprit
    part("HullLower", "CUBE", (0, 0, 2.2), (4.6, 22.0, 3.6), mat_hull)
    part("HullUpper", "CUBE", (0, -2.5, 6.0), (4.1, 18.0, 2.2), mat_hull)
    part("QuarterDeck", "CUBE", (0, -14.0, 8.2), (3.9, 6.5, 1.8), mat_hull)
    part("Bowsprit", "CYL", (0, 26.0, 8.5), (0.35, 0.35, 9.0), mat_hull, rot=(68, 0, 0))

    # 3 towering masts + yards + wind-bellied tattered canvas sails
    for mi, (my, mh) in enumerate([(-11.0, 14.0), (1.0, 17.5), (12.0, 15.0)]):
        part(f"Mast_{mi}", "CYL", (0, my, 6.0 + mh), (0.38, 0.38, mh), mat_hull)
        for yi, (yz, yw, sh) in enumerate([(13.0, 8.5, 4.2), (21.5, 6.8, 3.6)]):
            part(f"Yard_{mi}_{yi}", "CYL", (0, my, yz), (0.18, 0.18, yw), mat_hull, rot=(0, 90, 0))
            part(f"Sail_{mi}_{yi}", "CUBE", (fire_dir_x * 0.55, my + 0.5, yz - sh * 0.85), (0.12, yw * 0.85, sh), mat_sail, rot=(0, 0, 90))

    # Row of cast-iron cannon barrels + controlled warm orange broadside muzzle flashes & cannon smoke plumes!
    for ci, cy in enumerate([-12.0, -6.0, 0.0, 6.0, 12.0]):
        gx = fire_dir_x * 4.9
        part(f"Cannon_{ci}", "CYL", (gx, cy, 4.4), (0.22, 0.22, 1.4), mat_iron, rot=(0, 90, 0))
        if ci in (1, 2, 3):
            fx = fire_dir_x * 6.0
            part(f"MuzzleFlash_{ci}", "SPHERE", (fx, cy, 4.4), (0.55, 0.42, 0.42), mat_fire)
            ld = bpy.data.lights.new(f"{name}_FlashLight_{ci}", type="POINT")
            ld.energy = 6500.0; ld.color = (1.0, 0.42, 0.08); ld.shadow_soft_size = 1.2
            lo = bpy.data.objects.new(f"{name}_FlashLight_{ci}", ld)
            lo.location = (x_pos + fx, y_pos + cy, 3.6)
            bpy.context.scene.collection.objects.link(lo)
            part(f"CannonSmoke_{ci}", "SPHERE", (fire_dir_x * 8.5, cy + 1.5, 5.2), (3.8, 3.4, 2.8), mat_smoke)

    return root


def build_scene(samples=88, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=108, exposure=0.05)
    setup_compositor_film(scene, glare_thresh=1.6, glare_mix=-0.82, mist_color=(0.30, 0.36, 0.40), mist_strength=0.38)

    # Stormy slate-teal maritime sky + dramatic low sun cutting under storm deck
    setup_hdri_world(
        scene, "kloppenheim_02_puresky_4k.exr", rot_z_deg=140.0, strength=0.72,
        sun_dir=(-0.60, 0.65, -0.35), sun_energy=5.2, sun_color=(0.96, 0.86, 0.74), sun_angle_deg=2.8,
    )
    scene.world.mist_settings.use_mist = True
    scene.world.mist_settings.start = 18.0
    scene.world.mist_settings.depth = 155.0
    scene.world.mist_settings.falloff = "QUADRATIC"

    # Animated turbulent stormy ocean surface (deep dark teal glossy waves with foam crests!)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=72, y_subdivisions=72, size=320.0, location=(0, 70, -2.6))
    ocean = bpy.context.active_object; ocean.name = "StormyOcean"
    for v in ocean.data.vertices:
        v.co.z += 0.95 * math.sin(v.co.x * 0.14 + v.co.y * 0.08) + 0.45 * math.cos(v.co.x * 0.31 - v.co.y * 0.22)
    ocean.data.update()
    for p in ocean.data.polygons: p.use_smooth = True

    omat = bpy.data.materials.new("MAT_StormyOcean")
    omat.use_nodes = True
    ont = omat.node_tree; ont.nodes.clear()
    oout = ont.nodes.new("ShaderNodeOutputMaterial")
    obsdf = ont.nodes.new("ShaderNodeBsdfPrincipled")
    obsdf.inputs["Base Color"].default_value = (0.015, 0.048, 0.062, 1.0)
    obsdf.inputs["Roughness"].default_value = 0.09
    obsdf.inputs["IOR"].default_value = 1.333
    otc = ont.nodes.new("ShaderNodeTexCoord")
    on1 = ont.nodes.new("ShaderNodeTexNoise"); on1.inputs["Scale"].default_value = 18.0; on1.inputs["Detail"].default_value = 10.0; on1.inputs["Roughness"].default_value = 0.65
    obp = ont.nodes.new("ShaderNodeBump"); obp.inputs["Strength"].default_value = 0.55; obp.inputs["Distance"].default_value = 0.12
    ont.links.new(otc.outputs["Object"], on1.inputs["Vector"])
    ont.links.new(on1.outputs["Fac"], obp.inputs["Height"])
    ont.links.new(obp.outputs["Normal"], obsdf.inputs["Normal"])
    ont.links.new(obsdf.outputs["BSDF"], oout.inputs["Surface"])
    ocean.data.materials.append(omat)

    mat_hull = make_pbr_tex_mat("MAT_WarshipTimber", "wood_planks_grey", uv_scale=0.85, val_mult=0.28, sat_mult=1.25, rough_range=(0.55, 0.90), use_box=True)
    # Authentic dark soot-blackened pitted cast iron (NEVER shiny gold/chrome!)
    mat_iron = make_weathered_metal_mat("MAT_CastIronCannonball", (0.055, 0.058, 0.062), metal=0.65, rough_min=0.46, rough_max=0.78, bump_str=0.45)
    mat_fire = make_emissive_mat("MAT_BroadsideFlash", (1.0, 0.42, 0.08), strength=14.0)
    mat_smoke = make_volume_plume_mat("MAT_CannonSmoke", color=(0.68, 0.70, 0.72), density=1.15, anisotropy=0.48)
    mat_sail = bpy.data.materials.new("MAT_TatteredSail")
    mat_sail.use_nodes = True
    sbsdf = mat_sail.node_tree.nodes["Principled BSDF"]
    sbsdf.inputs["Base Color"].default_value = (0.64, 0.59, 0.50, 1.0)
    sbsdf.inputs["Roughness"].default_value = 0.85
    sbsdf.inputs["Subsurface Weight"].default_value = 0.25

    # ---- TWO TOWERING WOODEN WARSHIPS FIRING CLOSE-RANGE BROADSIDES (Left X=-21, Right X=+21) ----
    build_warship("Warship_Port", -21.0, 52.0, -4.0, mat_hull, mat_sail, mat_iron, mat_fire, mat_smoke, fire_dir_x=+1.0)
    build_warship("Warship_Starboard", 21.0, 74.0, 5.0, mat_hull, mat_sail, mat_iron, mat_fire, mat_smoke, fire_dir_x=-1.0)

    # Entry broadside cannon smoke bank (T3 occlusion f1..16)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=6.8, location=(0.0, 10.0, 3.2))
    bpy.context.active_object.data.materials.append(mat_smoke)

    # ---- HERO TRANSFORMING PROJECTILE: Arrow -> Pitted Cast-Iron Cannonball (T3 f1..16!) ----
    hero = bpy.data.objects.new("Hero_ArrowToCannonball", None); scene.collection.objects.link(hero)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=24, radius=0.32, location=(0, 0, 0))
    ball = bpy.context.active_object; ball.name = "Hero_Cannonball"; ball.data.materials.append(mat_iron); ball.parent = hero
    for p in ball.data.polygons: p.use_smooth = True
    # Slight authentic cast-iron pitting & mold seam irregularity
    rng = random.Random(606)
    for v in ball.data.vertices:
        v.co *= (1.0 + rng.uniform(-0.018, 0.018))
    ball.data.update()

    # Splintering arrow remnants shedding away during f1..16 inside T3 smoke!
    splinters = []
    for si in range(6):
        bpy.ops.mesh.primitive_cube_add(location=(0, -0.5, 0), scale=(0.015, 0.28, 0.015))
        sp = bpy.context.active_object; sp.name = f"ArrowSplinter_{si}"; sp.data.materials.append(mat_hull); sp.parent = hero
        splinters.append((sp, Vector((rng.uniform(-1.4, 1.4), rng.uniform(-1.8, -0.3), rng.uniform(-1.2, 1.2)))))

    for f in range(1, 109):
        u = (f - 1) / 107.0
        m = smoothstep(3.0, 16.0, float(f))
        hero.location = (math.sin(u * math.pi * 1.5) * 2.4, u * 108.0, 3.4 + math.sin(u * math.pi) * 1.4)
        hero.rotation_euler = (math.radians(f * 26.0), math.radians(f * 18.0), math.radians(f * 11.0))
        hero.keyframe_insert("location", frame=f)
        hero.keyframe_insert("rotation_euler", frame=f)

        # Ball compresses from elongated bodkin core into dense heavy cast-iron sphere!
        ball.scale = (0.35 + 0.65 * m, 1.45 - 0.45 * m, 0.35 + 0.65 * m)
        ball.keyframe_insert("scale", frame=f)
        for sp, vel in splinters:
            t_sp = smoothstep(5.0, 22.0, float(f))
            sp.location = vel * t_sp * 2.5
            sp.scale = (0.015 * (1.0 - t_sp), 0.28 * (1.0 - t_sp), 0.015 * (1.0 - t_sp))
            sp.keyframe_insert("location", frame=f)
            sp.keyframe_insert("scale", frame=f)

    # Off-axis warm muzzle flash at corridor exit (f96..108) motivating T4 Cannonball -> Macro Bullet!
    ld_t4 = bpy.data.lights.new("T4_OffAxisGunpowderFlash", type="POINT")
    ld_t4.color = (1.0, 0.56, 0.14); ld_t4.shadow_soft_size = 1.5
    lo_t4 = bpy.data.objects.new("T4_OffAxisGunpowderFlash", ld_t4)
    lo_t4.location = (5.5, 106.0, 4.2); scene.collection.objects.link(lo_t4)
    for f, e in [(94, 0.0), (102, 220000.0), (108, 160000.0)]:
        ld_t4.energy = e; ld_t4.keyframe_insert("energy", frame=f)

    # ---- 32mm f/2.8 LOW SEA-SKIMMING DUTCH-TILTED FLY-BY CAMERA ----
    target = bpy.data.objects.new("CamTarget_S06", None); scene.collection.objects.link(target)
    cd = bpy.data.cameras.new("Cam_S06_32mm")
    cd.lens = 32.0; cd.sensor_width = 36.0; cd.clip_end = 1500.0
    cd.dof.use_dof = True; cd.dof.focus_object = target; cd.dof.aperture_fstop = 2.8; cd.dof.aperture_blades = 7
    co = bpy.data.objects.new("Cam_S06_32mm", cd); scene.collection.objects.link(co); scene.camera = co
    tt = co.constraints.new("TRACK_TO"); tt.target = target; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"

    for f in range(1, 109, 2):
        scene.frame_set(f)
        hp = hero.location.copy()
        u = (f - 1) / 107.0
        # Low skimming 3/4 side chase weaving between the two roaring broadsides
        off = Vector((-2.6, -2.5, -0.55)).lerp(Vector((2.4, -2.8, 0.45)), smoothstep(0.25, 0.80, u))
        co.location = hp + off + Vector((0, 0, 0.14 * math.sin(f * 0.35)))
        co.keyframe_insert("location", frame=f)
        target.location = hp + Vector((0.3, 2.2, 0.05))
        target.keyframe_insert("location", frame=f)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


if __name__ == "__main__":
    run_shot_cli("S06", build_scene, default_frames="12,54,96")
