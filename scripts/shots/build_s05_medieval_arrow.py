#!/usr/bin/env python3
"""
EVOLUTION — Shot S05: Medieval Siege (108 frames = 4.5s @ 24 fps)
50mm f/2.8 sweeping high crane arc angling over medieval siege lines.

Physical Transition T2 (f01..f18):
- Flint spear enters through a rising campfire smoke plume; thick ash shaft shaves/tapers into a
  slender wooden arrow shaft, flint head narrows/forges into a dark 4-sided steel bodkin point,
  and split goose-feather fletching locks into place!
- Sweeps over a fortified medieval stone castle keep & crenellated towers under siege, slowly
  turning wooden windmills, fluttering crimson/gold heraldic banners, and arcing volleys of
  burning siege arrows trailing warm embers across a cool iron-slate overcast sky!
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


def build_scene(samples=88, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=108, exposure=0.05)
    setup_compositor_film(scene, glare_thresh=1.35, glare_mix=-0.76, mist_color=(0.46, 0.50, 0.56), mist_strength=0.42)

    # Cool iron-slate overcast medieval siege sky + pale silver sun breaking through storm clouds
    setup_hdri_world(
        scene, "overcast_soil_puresky_4k.exr", rot_z_deg=20.0, strength=0.72,
        sun_dir=(-0.55, 0.60, -0.52), sun_energy=4.6, sun_color=(0.88, 0.90, 0.96), sun_angle_deg=3.5,
    )
    scene.world.mist_settings.use_mist = True
    scene.world.mist_settings.start = 22.0
    scene.world.mist_settings.depth = 175.0
    scene.world.mist_settings.falloff = "QUADRATIC"

    # Muddy siege hillside ground
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=48, y_subdivisions=48, size=320.0, location=(0, 80, -14.0))
    gnd = bpy.context.active_object; gnd.name = "MedievalHillside"
    for v in gnd.data.vertices:
        v.co.z += 2.2 * math.sin(v.co.x * 0.03) * math.cos(v.co.y * 0.025)
    gnd.data.update()
    for p in gnd.data.polygons: p.use_smooth = True
    gnd.data.materials.append(make_pbr_tex_mat("MAT_SiegeGround", "aerial_grass_rock", uv_scale=44.0, val_mult=0.45, sat_mult=0.55))

    mat_castle = make_pbr_tex_mat("MAT_CastleStone", "castle_brick_02_red", uv_scale=0.65, val_mult=0.42, sat_mult=0.35, use_box=True)
    mat_wood = make_pbr_tex_mat("MAT_MedievalWood", "wood_planks_grey", uv_scale=2.0, val_mult=0.45, use_box=True)
    mat_steel = make_weathered_metal_mat("MAT_BodkinSteel", (0.28, 0.30, 0.34), metal=0.94, rough_min=0.22, rough_max=0.48)
    mat_fire = make_emissive_mat("MAT_BurningArrowFire", (1.0, 0.38, 0.06), strength=55.0)
    mat_smoke = make_volume_plume_mat("MAT_SiegeSmoke", color=(0.35, 0.36, 0.38), density=1.45, anisotropy=0.42)

    mat_feather = bpy.data.materials.new("MAT_GooseFeather")
    mat_feather.use_nodes = True
    mat_feather.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.78, 0.74, 0.66, 1.0)
    mat_feather.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.78

    mat_banner = bpy.data.materials.new("MAT_HeraldicBanner")
    mat_banner.use_nodes = True
    mat_banner.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.48, 0.06, 0.05, 1.0)
    mat_banner.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.82

    # ---- HERO TRANSFORMING PROJECTILE: Flint Spear -> Steel Bodkin Arrow (T2 inside entry smoke f01..f18!) ----
    hero = bpy.data.objects.new("Hero_SpearToArrow", None); scene.collection.objects.link(hero)

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.022, depth=1.85, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
    shaft = bpy.context.active_object; shaft.name = "Hero_ArrowShaft"; shaft.data.materials.append(mat_wood); shaft.parent = hero
    for p in shaft.data.polygons: p.use_smooth = True

    # 4-sided diamond steel bodkin arrowhead pointing toward +Y (-90 deg X rotates +Z cone apex to +Y!)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.052, depth=0.34, location=(0, 1.06, 0), rotation=(math.radians(-90), 0, 0))
    bodkin = bpy.context.active_object; bodkin.name = "Hero_BodkinHead"; bodkin.data.materials.append(mat_steel); bodkin.parent = hero

    # 3 split goose-feather fletchings deployed along rear shaft
    fletches = []
    for fi in range(3):
        fp = bpy.data.objects.new(f"FletchPiv_{fi}", None); scene.collection.objects.link(fp); fp.parent = hero
        fp.location = (0, -0.72, 0); fp.rotation_euler = (0, math.radians(fi * 120.0), 0)
        bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0.055), scale=(0.004, 0.19, 0.048), rotation=(math.radians(12), 0, 0))
        fl = bpy.context.active_object; fl.name = f"Hero_Fletch_{fi}"; fl.data.materials.append(mat_feather); fl.parent = fp
        fletches.append(fp)

    for f in range(1, 109):
        u = (f - 1) / 107.0
        m = smoothstep(4.0, 18.0, float(f))
        y_pos = u * 114.0
        x_pos = -math.sin(u * math.pi * 1.2) * 5.0
        z_pos = 3.5 + math.sin(u * math.pi) * 4.5
        hero.location = (x_pos, y_pos, z_pos)
        hero.rotation_euler = (math.radians(5.0 * math.cos(u * math.pi)), math.radians(f * 14.0 * m), math.radians(14.0 * math.cos(u * math.pi * 1.2)))
        hero.keyframe_insert("location", frame=f)
        hero.keyframe_insert("rotation_euler", frame=f)

        # Spear thick shaft shaves smoothly into sleek arrow shaft; broad flint narrows into sleek steel bodkin!
        shaft.scale = (1.55 - 0.72 * m, 1.55 - 0.72 * m, 1.25 - 0.25 * m)
        shaft.keyframe_insert("scale", frame=f)
        bodkin.scale = (1.5 - 0.65 * m, 1.0 + 0.25 * m, 1.5 - 0.65 * m)
        bodkin.keyframe_insert("scale", frame=f)
        for fp in fletches:
            fs = max(0.01, smoothstep(8.0, 18.0, float(f)))
            fp.scale = (fs, fs, fs)
            fp.keyframe_insert("scale", frame=f)

    # ---- SET DRESSING: T2 Smoke Plume, Medieval Castle Keep, Windmills, Banners & Burning Arrow Volleys ----
    # Entry campfire smoke plume (T2 occlusion f1..16)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=6.8, location=(0.0, 10.0, 3.5))
    bpy.context.active_object.data.materials.append(mat_smoke)

    # Fortified Medieval Stone Castle Keep & Crenellated Curtain Walls (right-midground X=+18..+46, completely clear of camera!)
    def box(name, loc, scl, mat, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(location=loc, rotation=[math.radians(a) for a in rot])
        o = bpy.context.active_object; o.name = name; o.scale = scl
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.data.materials.append(mat); return o

    # Main Keep + 4 Corner Towers + Curtain Walls cleanly framing the right side of the siege valley (X=+28..+60!)
    box("CastleKeep", (46.0, 88.0, 0.0), (11.0, 11.0, 16.5), mat_castle)
    box("CurtainWall_F", (42.0, 68.0, -5.0), (17.0, 1.8, 10.0), mat_castle)
    box("CurtainWall_L", (26.0, 88.0, -5.0), (1.8, 20.0, 10.0), mat_castle)
    for ti, (tx, ty, th) in enumerate([(26.0, 68.0, 15.0), (56.0, 68.0, 15.0), (26.0, 106.0, 15.5), (56.0, 106.0, 15.5)]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=3.8, depth=th * 2.0, location=(tx, ty, -14.0 + th))
        tw = bpy.context.active_object; tw.name = f"CastleTower_{ti}"; tw.data.materials.append(mat_castle)
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=4.4, depth=7.2, location=(tx, ty, -14.0 + th * 2.0 + 3.4))
        bpy.context.active_object.data.materials.append(mat_steel)

    # Turning Medieval Wooden Windmills on left ridge (Y=42 & Y=78)
    for wi, (wx, wy, wz) in enumerate([(-22.0, 48.0, -7.5), (-26.0, 84.0, -6.5)]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=2.8, depth=10.5, location=(wx, wy, wz))
        bpy.context.active_object.data.materials.append(mat_castle)
        hub = bpy.data.objects.new(f"WindmillHub_{wi}", None); scene.collection.objects.link(hub)
        hub.location = (wx + 2.8, wy - 1.2, wz + 4.0); hub.rotation_euler = (0, 0, math.radians(-35))
        for si in range(4):
            sp = bpy.data.objects.new(f"SailPiv_{wi}_{si}", None); scene.collection.objects.link(sp); sp.parent = hub
            sp.rotation_euler = (math.radians(si * 90.0), 0, 0)
            s_obj = box(f"WindmillSail_{wi}_{si}", (0.2, 0.0, 3.8), (0.08, 0.95, 3.6), mat_wood)
            s_obj.parent = sp
        for f in (1, 108):
            hub.rotation_euler.x = math.radians(f * 1.8 + wi * 40.0)
            hub.keyframe_insert("rotation_euler", frame=f)

    # Rippling Crimson Heraldic Banners along battlements & siege line
    for bi, (bx, by, bz) in enumerate([(25.0, 68.0, 6.5), (38.0, 68.0, 6.8), (-14.0, 40.0, -5.0), (26.0, 88.0, 6.5)]):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.09, depth=8.0, location=(bx, by, bz + 2.0))
        bpy.context.active_object.data.materials.append(mat_wood)
        bn = box(f"Banner_{bi}", (bx - 1.5, by, bz + 4.6), (1.5, 0.05, 0.65), mat_banner)
        for f in range(1, 109, 6):
            bn.rotation_euler = (math.radians(8 * math.sin(f * 0.25 + bi)), 0, math.radians(16 * math.cos(f * 0.20 + bi)))
            bn.keyframe_insert("rotation_euler", frame=f)

    # Arcing Volleys of Slim Glowing Flaming Siege Arrows
    rng = random.Random(305)
    for ai in range(32):
        p0 = Vector((rng.uniform(-16.0, -4.0), rng.uniform(28.0, 86.0), rng.uniform(-4.0, 2.0)))
        p1 = Vector((rng.uniform(20.0, 44.0), p0.y + rng.uniform(14.0, 32.0), rng.uniform(5.0, 15.0)))
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.025, depth=1.35, location=p0)
        ba = bpy.context.active_object; ba.name = f"BurningArrow_{ai}"; ba.data.materials.append(mat_fire)
        t_off = rng.randint(0, 40)
        for f in range(1, 109, 4):
            t = ((f + t_off) % 72) / 72.0
            pos = p0.lerp(p1, t) + Vector((0, 0, 11.0 * math.sin(t * math.pi)))
            ba.location = pos
            ba.rotation_euler = (math.radians(90 - 40 * math.cos(t * math.pi)), 0, math.radians(-28))
            ba.keyframe_insert("location", frame=f)
            ba.keyframe_insert("rotation_euler", frame=f)

    # Siege fire glow & towering battle smoke behind castle
    for fi, (fx, fy, fz) in enumerate([(34.0, 76.0, -2.0), (-8.0, 52.0, -8.0), (48.0, 92.0, 6.0)]):
        ld = bpy.data.lights.new(f"SiegeFire_{fi}", type="POINT"); ld.energy = 16000.0; ld.color = (1.0, 0.36, 0.06); ld.shadow_soft_size = 2.0
        lo = bpy.data.objects.new(f"SiegeFire_{fi}", ld); lo.location = (fx, fy, fz); scene.collection.objects.link(lo)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=9.5, location=(fx - 2.0, fy + 4.0, fz + 8.0))
        bpy.context.active_object.data.materials.append(mat_smoke)

    # ---- 38mm f/3.5 SWEEPING HIGH CRANE ARC OVER OPEN SIEGE VALLEY ----
    target = bpy.data.objects.new("CamTarget_S05", None); scene.collection.objects.link(target)
    cd = bpy.data.cameras.new("Cam_S05_38mm")
    cd.lens = 38.0; cd.sensor_width = 36.0; cd.clip_end = 1500.0
    cd.dof.use_dof = True; cd.dof.focus_object = target; cd.dof.aperture_fstop = 3.5; cd.dof.aperture_blades = 7
    co = bpy.data.objects.new("Cam_S05_38mm", cd); scene.collection.objects.link(co); scene.camera = co
    tt = co.constraints.new("TRACK_TO"); tt.target = target; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"

    for f in range(1, 109, 2):
        scene.frame_set(f)
        hp = hero.location.copy()
        u = (f - 1) / 107.0
        off = Vector((-5.0, -4.4, 0.4)).lerp(Vector((-4.2, -4.8, 1.2)), u)
        co.location = hp + off
        co.keyframe_insert("location", frame=f)
        target.location = hp + Vector((2.6, 5.2, 0.95))
        target.keyframe_insert("location", frame=f)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


if __name__ == "__main__":
    run_shot_cli("S05", build_scene, default_frames="12,54,95")
