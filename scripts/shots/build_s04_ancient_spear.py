#!/usr/bin/env python3
"""
EVOLUTION — Shot S04: Prehistory & Ancient Age (120 frames = 5.0s @ 24 fps)
40mm f/2.8 dynamic off-center chase sweeping past foreground standing-stone monoliths.

Physical Transition T1 (f01..f20):
- Canonical pale grey HERO_ROCK_MASTER enters through dawn air, passes behind a dark foreground
  standing-stone edge wipe + wind-blown hearth smoke plume, where it mechanically cleaves along
  faceted flint planes into a knapped dark-grey flint spearhead, rawhide sinew coils tight, and
  a charred ash-wood spear shaft telescopes cleanly out of the socket!
- Glides past flickering campfires, a sunlit ochre cave-painting cliff overhang (handprints & bison
  in raw mineral red-ochre), a Neolithic standing-stone circle, and colossal stepped limestone
  pyramids under construction with earthen ramps, timber scaffolding & golden desert dust haze!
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
    ASSETS_ROOT, configure_cycles_film, setup_compositor_film,
    setup_hdri_world, make_pbr_tex_mat, make_volume_plume_mat,
    make_emissive_mat, smoothstep, run_shot_cli,
)


def _make_flint_spearhead():
    """Knapped faceted dark-grey chert/flint spearhead with sharp bi-facial leaf profile along +Y."""
    import bmesh
    bm = bmesh.new()
    # Profile stations along Y: socket base (-0.30) -> wide shoulders (+0.02) -> razor tip (+0.48)
    stations = [
        (-0.30, 0.032, 0.018),
        (-0.18, 0.048, 0.024),
        (-0.02, 0.082, 0.030),
        ( 0.14, 0.070, 0.024),
        ( 0.30, 0.042, 0.014),
        ( 0.44, 0.014, 0.006),
        ( 0.49, 0.002, 0.002),
    ]
    rings = []
    for y, wx, wz in stations:
        # Diamond-hexagonal knapped cross-section (sharp lateral edges at +-X!)
        pts = [
            ( wx, y, 0.0), ( wx * 0.55, y, wz), (-wx * 0.55, y, wz),
            (-wx, y, 0.0), (-wx * 0.55, y, -wz), ( wx * 0.55, y, -wz),
        ]
        rings.append([bm.verts.new(p) for p in pts])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(6):
            jn = (j + 1) % 6
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    me = bpy.data.meshes.new("FlintSpearheadMesh")
    bm.to_mesh(me)
    bm.free()
    # Flat-faceted knapped flint faces catch razor-sharp specular glints!
    for p in me.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new("Hero_FlintSpearhead", me)
    bpy.context.scene.collection.objects.link(obj)

    mat = bpy.data.materials.new("MAT_KnappedFlint")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.24, 0.23, 0.21, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.34
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.62
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vn = nt.nodes.new("ShaderNodeTexVoronoi"); vn.inputs["Scale"].default_value = 42.0
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.004
    nt.links.new(tc.outputs["Object"], vn.inputs["Vector"])
    nt.links.new(vn.outputs["Distance"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    obj.data.materials.append(mat)
    return obj


def build_cave_painting_material():
    """Procedural mineral ochre cave-wall shader with red-ochre handprints & prehistoric bison pigment strokes."""
    mat = make_pbr_tex_mat("MAT_CaveArtCliff", "sandstone_blocks_05", uv_scale=0.35, val_mult=0.55, sat_mult=1.15, use_box=True)
    nt = mat.node_tree
    bsdf = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"][0]
    base_link = bsdf.inputs["Base Color"].links[0].from_socket

    # Procedural red/charcoal mineral pigment bands in localized cliff overhang zone
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 0.45
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 1.6; noise.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.36
    ramp.color_ramp.elements[1].color = (0.75, 0.75, 0.75, 1.0)
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])

    mix_ochre = nt.nodes.new("ShaderNodeMix"); mix_ochre.data_type = "RGBA"
    mix_ochre.inputs["B"].default_value = (0.42, 0.11, 0.04, 1.0)  # raw iron-oxide cave ochre!
    nt.links.new(ramp.outputs["Color"], mix_ochre.inputs["Factor"])
    nt.links.new(base_link, mix_ochre.inputs["A"])
    nt.links.new(mix_ochre.outputs["Result"], bsdf.inputs["Base Color"])
    return mat


def build_scene(samples=88, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=120, exposure=0.08)
    setup_compositor_film(scene, glare_thresh=1.5, mist_color=(0.86, 0.68, 0.46), mist_strength=0.45)

    # Warm golden ancient desert/steppe HDRI + low dramatic amber afternoon sun
    setup_hdri_world(
        scene, "kloofendal_48d_partly_cloudy_puresky_4k.exr", rot_z_deg=55.0, strength=0.82,
        sun_dir=(-0.72, 0.50, -0.34), sun_energy=7.5, sun_color=(1.0, 0.74, 0.44), sun_angle_deg=1.6,
    )
    scene.world.mist_settings.use_mist = True
    scene.world.mist_settings.start = 18.0
    scene.world.mist_settings.depth = 180.0
    scene.world.mist_settings.falloff = "QUADRATIC"

    # Vast sunlit ochre desert-steppe terrain
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=64, y_subdivisions=64, size=360.0, location=(0, 85, -5.5))
    gnd = bpy.context.active_object; gnd.name = "AncientTerrain"
    for v in gnd.data.vertices:
        v.co.z += 1.4 * math.sin(v.co.x * 0.03) * math.cos(v.co.y * 0.03) + 0.45 * math.sin(v.co.x * 0.11 + v.co.y * 0.09)
    gnd.data.update()
    for p in gnd.data.polygons: p.use_smooth = True
    gnd.data.materials.append(make_pbr_tex_mat("MAT_AncientGround", "aerial_grass_rock", uv_scale=48.0, val_mult=0.88, sat_mult=0.85))

    mat_stone = make_pbr_tex_mat("MAT_StandingStone", "sandstone_blocks_05", uv_scale=0.65, val_mult=0.65, use_box=True)
    mat_pyr = make_pbr_tex_mat("MAT_PyramidLimestone", "sandstone_blocks_05", uv_scale=0.35, val_mult=0.92, sat_mult=0.9, use_box=True)
    mat_wood = make_pbr_tex_mat("MAT_AshSpearShaft", "wood_planks_grey", uv_scale=2.5, val_mult=0.45, sat_mult=1.2, use_box=True)
    mat_sinew = make_pbr_tex_mat("MAT_RawhideSinew", "brown_leather", uv_scale=4.0, val_mult=0.5, use_box=True)
    mat_fire = make_emissive_mat("MAT_CampfireEmber", (1.0, 0.42, 0.08), strength=38.0)
    mat_smoke = make_volume_plume_mat("MAT_HearthSmoke", color=(0.74, 0.68, 0.62), density=1.35, anisotropy=0.52)

    # ---- HERO TRANSFORMING PROJECTILE: Rock -> Knapped Flint Spear (T1 behind foreground monolith f10..18!) ----
    hero = bpy.data.objects.new("Hero_RockToSpear", None)
    scene.collection.objects.link(hero)

    rock = build_hero_rock("HERO_ROCK_MASTER")
    rock.parent = hero
    rock.scale = (2.6, 2.6, 2.6)  # readable hero scale in 40mm flight corridor

    spear_head = _make_flint_spearhead()
    spear_head.parent = hero

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.024, depth=2.15, location=(0, -1.25, 0), rotation=(math.radians(90), 0, 0))
    shaft = bpy.context.active_object; shaft.name = "Hero_AshShaft"; shaft.data.materials.append(mat_wood); shaft.parent = hero
    for p in shaft.data.polygons: p.use_smooth = True

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.036, depth=0.18, location=(0, -0.22, 0), rotation=(math.radians(90), 0, 0))
    sinew = bpy.context.active_object; sinew.name = "Hero_SinewWrap"; sinew.data.materials.append(mat_sinew); sinew.parent = hero

    # Animate continuous flight along +Y (Y=0 -> Y=118) with mechanical parts-into-parts cleavage at f10..20!
    for f in range(1, 121):
        u = (f - 1) / 119.0
        y_pos = u * 116.0
        x_pos = math.sin(u * math.pi * 1.4) * 3.8
        z_pos = 1.6 + math.sin(u * math.pi) * 2.2
        hero.location = (x_pos, y_pos, z_pos)
        # Slight aerodynamic pitch/yaw along tangent + gentle roll stabilization after spear forms
        m = smoothstep(9.0, 20.0, float(f))
        roll = (f * 18.0) * (1.0 - m) + math.sin(f * 0.08) * 6.0 * m
        hero.rotation_euler = (math.radians(-4.0 * math.cos(u * math.pi)), math.radians(roll), math.radians(-14.0 * math.cos(u * math.pi * 1.4)))
        hero.keyframe_insert("location", frame=f)
        hero.keyframe_insert("rotation_euler", frame=f)

        # Rock splits/recedes into flint blade core while knapped flint head & telescoping shaft lock in!
        r_s = max(0.001, 2.6 * (1.0 - smoothstep(10.0, 17.0, float(f))))
        rock.scale = (r_s, r_s * (1.0 + 0.6 * m), r_s)
        rock.keyframe_insert("scale", frame=f)

        sh_s = max(0.001, smoothstep(10.0, 18.0, float(f)))
        spear_head.scale = (sh_s, sh_s, sh_s)
        spear_head.keyframe_insert("scale", frame=f)

        st_s = max(0.001, smoothstep(12.0, 22.0, float(f)))
        shaft.scale = (1.0, 1.0, st_s)
        shaft.location = (0.0, -0.22 - 1.04 * st_s, 0.0)
        shaft.keyframe_insert("scale", frame=f)
        shaft.keyframe_insert("location", frame=f)

        sinew.scale = (st_s, st_s, st_s)
        sinew.keyframe_insert("scale", frame=f)

    # ---- SET DRESSING ALONG CONTINUOUS FLIGHT CORRIDOR ----
    # 1. Foreground Standing-Stone Monolith Wipe (right at Y=14 where T1 rock->spear cleavage occurs!)
    bpy.ops.mesh.primitive_cube_add(location=(-1.9, 14.5, 0.2), scale=(1.1, 0.65, 5.2), rotation=(0, math.radians(4), math.radians(12)))
    wipe_stone = bpy.context.active_object; wipe_stone.name = "T1_MonolithWipe"; wipe_stone.data.materials.append(mat_stone)

    # 2. Neolithic Standing-Stone Circle + Flickering Campfires + Smoke Plumes (Y=16..58)
    rng = random.Random(204)
    for si in range(14):
        ang = (si / 14.0) * 2.0 * math.pi
        sx = -12.0 + math.cos(ang) * 9.5
        sy = 34.0 + math.sin(ang) * 9.5
        bpy.ops.mesh.primitive_cube_add(location=(sx, sy, -1.8), scale=(0.85, 0.55, rng.uniform(2.8, 4.4)), rotation=(0, rng.uniform(-0.08, 0.08), ang))
        st = bpy.context.active_object; st.name = f"StandingStone_{si}"; st.data.materials.append(mat_stone)
    # Stone lintels bridging trilithons
    for li, (lx, ly, rz) in enumerate([(-21.0, 34.0, 90), (-12.0, 43.0, 0), (-3.0, 34.0, 90)]):
        bpy.ops.mesh.primitive_cube_add(location=(lx, ly, 2.2), scale=(2.4, 0.75, 0.45), rotation=(0, 0, math.radians(rz)))
        bpy.context.active_object.data.materials.append(mat_stone)

    # Campfires (charred logs + warm amber coals) & rising smoke columns (including exit smoke plume at Y=114 preparing T2!)
    mat_fire_warm = make_emissive_mat("MAT_CampfireWarmCoals", (1.0, 0.34, 0.04), strength=9.5)
    for ci, (cx, cy) in enumerate([(-4.5, 22.0), (8.0, 42.0), (-8.5, 68.0), (2.5, 114.0)]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.48, location=(cx, cy, -5.25))
        em_o = bpy.context.active_object; em_o.name = f"CampfireCore_{ci}"; em_o.scale = (1.1, 1.1, 0.35); em_o.data.materials.append(mat_fire_warm)
        for li in range(3):
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.09, depth=1.35, location=(cx, cy, -5.05), rotation=(math.radians(78), 0, math.radians(li * 60 + 15)))
            bpy.context.active_object.data.materials.append(mat_wood)
        ld = bpy.data.lights.new(f"CampLight_{ci}", type="POINT"); ld.energy = 650.0; ld.color = (1.0, 0.42, 0.10); ld.shadow_soft_size = 0.8
        lo = bpy.data.objects.new(f"CampLight_{ci}", ld); lo.location = (cx, cy, -4.4); scene.collection.objects.link(lo)
        rad = 7.5 if ci == 3 else 2.8
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=rad, location=(cx - 1.5, cy + 2.0, 1.5 if ci == 3 else -0.8))
        sm = bpy.context.active_object; sm.name = f"CampSmoke_{ci}"; sm.scale = (1.0, 1.0, 1.6); sm.data.materials.append(mat_smoke)

    # 3. Ochre Cave-Painting Cliff Overhang on right bank (Y=45..76)
    cave_mat = build_cave_painting_material()
    bpy.ops.mesh.primitive_cube_add(location=(16.5, 62.0, 2.5), scale=(6.5, 14.0, 8.5), rotation=(0, math.radians(-14), math.radians(-8)))
    cliff = bpy.context.active_object; cliff.name = "CaveArtOverhang"; cliff.data.materials.append(cave_mat)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    # 4. Colossal Stepped Limestone Pyramids Under Construction in sunlit haze (Y=135..210!)
    # Apply scale on every block so Object-space BOX triplanar sandstone blocks stay crisp & true-scale (zero horizontal stretching!)
    def add_pyramid(name, loc, base_w, levels, unfinished_top=0):
        step_h = 2.6
        for lv in range(levels - unfinished_top):
            w = base_w * (1.0 - (lv / float(levels)) * 0.92)
            bpy.ops.mesh.primitive_cube_add(location=(loc[0], loc[1], loc[2] + lv * step_h))
            b = bpy.context.active_object; b.name = f"{name}_L{lv}"; b.scale = (w, w, step_h * 0.52)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            b.data.materials.append(mat_pyr)
        if unfinished_top > 0:
            ramp_h = (levels - unfinished_top) * step_h * 0.5
            bpy.ops.mesh.primitive_cube_add(
                location=(loc[0] - base_w * 0.85, loc[1] - base_w * 0.4, loc[2] + ramp_h * 0.5),
                scale=(base_w * 0.95, 2.8, ramp_h * 0.55),
                rotation=(0, math.radians(-16), math.radians(18)),
            )
            rp = bpy.context.active_object; rp.name = f"{name}_Ramp"
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            rp.data.materials.append(mat_stone)

    add_pyramid("GreatPyramid_Build", (-24.0, 165.0, -5.0), base_w=26.0, levels=13, unfinished_top=3)
    add_pyramid("SecondPyramid_Build", (28.0, 195.0, -5.0), base_w=22.0, levels=11, unfinished_top=2)

    # ---- 40mm f/2.8 DYNAMIC OFF-CENTER CHASE CAMERA ----
    target = bpy.data.objects.new("CamTarget_S04", None); scene.collection.objects.link(target)
    cd = bpy.data.cameras.new("Cam_S04_40mm")
    cd.lens = 40.0; cd.sensor_width = 36.0; cd.clip_end = 1500.0
    cd.dof.use_dof = True; cd.dof.focus_object = target; cd.dof.aperture_fstop = 2.8; cd.dof.aperture_blades = 7
    co = bpy.data.objects.new("Cam_S04_40mm", cd); scene.collection.objects.link(co); scene.camera = co
    tt = co.constraints.new("TRACK_TO"); tt.target = target; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"

    for f in range(1, 121, 2):
        scene.frame_set(f)
        hp = hero.location.copy()
        u = (f - 1) / 119.0
        # Sweeps smoothly from left-low past monolith wipe -> right-side angled chase revealing cave art & pyramids!
        off_a = Vector((-3.8, -2.8, -0.35))
        off_b = Vector((3.2, -3.4, 0.85))
        off = off_a.lerp(off_b, smoothstep(0.18, 0.72, u))
        co.location = hp + off + Vector((0, 0, 0.08 * math.sin(u * 9.0)))
        co.keyframe_insert("location", frame=f)
        target.location = hp + Vector((0.35 * (1.0 - 2.0 * u), 2.4, 0.15))
        target.keyframe_insert("location", frame=f)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


if __name__ == "__main__":
    run_shot_cli("S04", build_scene, default_frames="15,60,105")
