#!/usr/bin/env python3
"""
EVOLUTION — Step 2 Proof 3: Shot S12 — Silent Ringed Exoplanet Astronaut Throw
72 frames = 3.0s @ 24 fps, 1920x804 native CinemaScope, 50mm f/2.8, Cycles CPU AgX.

Features:
- Real NASA 3D Resources 'Astronaut.glb' (Public Domain, clean T-pose, NASA logos stripped
  and replaced with weathered ceramic/Beta-cloth PBR + dusty boots/knees/gloves + physical
  gold-coated reflective polycarbonate visor).
- Rigged cleanly to 31-bone 'cmu_mb' armature and driven by COMPLETELY SEPARATE CMU mocap
  ('124_12.bvh' underhand low-gravity lift & toss at 0.45x speed + pressurized-suit stiffness
  damping — NEVER copied from the caveman!).
- Same canonical HERO_ROCK_MASTER clearly visible against dusty EVA glove, held up in front
  of the gold visor, then gently lofted skyward under low gravity (g = -3.2 m/s^2).
- Low-gravity vacuum regolith dust puffs kicked up from boots/rock.
- Colossal banded ringed gas giant hanging low in pitch-black starfield sky.
- Camera at eerie slow-dolly 3/4 FRONT angle (NEVER from behind!) showing visor, glove & rock.
"""

import argparse
import math
import os
import random
import sys
import time
import resource
import bpy
from mathutils import Vector, Euler, Quaternion

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from bl_ext.user_default.mpfb.services.humanservice import HumanService
from scripts.characters.build_hero_rock import build_hero_rock
from scripts.characters.retarget_cmu_bvh import retarget_bvh_to_cmu_rig
from scripts.shots.build_s02_caveman_closeup import configure_cycles_film, setup_compositor_film_grain

ASSETS_ROOT = os.path.join(REPO_ROOT, "assets", "downloads")


def build_rigged_nasa_astronaut():
    """
    Imports NASA Public Domain T-posed 'Astronaut.glb', normalizes scale to 1.88m tall
    standing on Z=0 facing -Y, upgrades materials (weathered Beta cloth, regolith dust,
    reflective gold visor, zero NASA logos), and binds to a matched 31-bone 'cmu_mb' rig.
    """
    glb_path = os.path.join(ASSETS_ROOT, "nasa", "Astronaut.glb")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    new_objs = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new_objs if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"Failed to import NASA Astronaut from {glb_path}")

    suit = meshes[0]
    bpy.context.view_layer.update()
    # CRITICAL: Bake full glTF world transform (including <3DSRoot> Y-up -> Z-up rotation!) into vertices BEFORE unparenting!
    mw = suit.matrix_world.copy()
    for v in suit.data.vertices:
        v.co = mw @ v.co
    suit.parent = None
    suit.location = (0.0, 0.0, 0.0)
    suit.rotation_euler = (0.0, 0.0, 0.0)
    suit.scale = (1.0, 1.0, 1.0)
    for o in new_objs:
        if o != suit:
            bpy.data.objects.remove(o, do_unlink=True)
    suit.name = "NASA_EVA_Astronaut"
    suit.data.update()

    # Check if suit is lying on Y (in case glTF root had identity matrix) -> guarantee upright Z-tall!
    verts = suit.data.vertices
    xs = [v.co.x for v in verts]; ys = [v.co.y for v in verts]; zs = [v.co.z for v in verts]
    if (max(ys) - min(ys)) > (max(zs) - min(zs)) * 1.3:
        # Rotate +90 deg around X so Y-up stands cleanly upright along +Z!
        for v in verts:
            v.co = Vector((v.co.x, -v.co.z, v.co.y))
        suit.data.update()
        xs = [v.co.x for v in verts]; ys = [v.co.y for v in verts]; zs = [v.co.z for v in verts]

    cx, cy = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5
    zmin, zmax = min(zs), max(zs)
    h = max(1e-4, zmax - zmin)
    scale_f = 1.88 / h
    for v in verts:
        v.co = Vector(((v.co.x - cx) * scale_f, (v.co.y - cy) * scale_f, (v.co.z - zmin) * scale_f))
    suit.data.update()

    # CRITICAL: Astronaut.glb uses Draco-unwelded triangles (18639 verts for 6213 tris)!
    # Weld vertices by distance (preserving material_index on every face!) so smooth shading & Subsurf work cleanly!
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(suit.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0012)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(suit.data)
    bm.free()
    suit.data.update()

    for p in suit.data.polygons:
        p.use_smooth = True
    verts = suit.data.vertices
    print(f"Normalized & welded NASA Astronaut ({len(verts)} verts, {len(suit.data.polygons)} polys): X=[{min(v.co.x for v in verts):.2f},{max(v.co.x for v in verts):.2f}] Y=[{min(v.co.y for v in verts):.2f},{max(v.co.y for v in verts):.2f}] Z=[{min(v.co.z for v in verts):.2f},{max(v.co.z for v in verts):.2f}]")

    # Verify visor faces -Y (matching MPFB2 cmu_mb rest pose) BEFORE baking rest attributes!
    visor_verts = [v.co for p in suit.data.polygons if p.material_index == 1 for vi in p.vertices for v in [suit.data.vertices[vi]]]
    if visor_verts:
        avg_vy = sum(v.y for v in visor_verts) / len(visor_verts)
        if avg_vy > 0.0:
            for v in suit.data.vertices:
                v.co.x = -v.co.x
                v.co.y = -v.co.y
            suit.data.update()

    # Bake rest-pose vertex masks (R=glove_mask, G=boot_dust_mask, B=panel_trim_mask) so dark EVA gloves
    # and dusty knees/boots stay 100% locked to the suit mesh during skeletal deformation!
    ca = suit.data.color_attributes.new(name="EVA_RestMask", type="FLOAT_COLOR", domain="POINT")
    for i, v in enumerate(suit.data.vertices):
        x, y, z = v.co.x, v.co.y, v.co.z
        glove = max(0.0, min(1.0, (abs(x) - 0.62) / 0.10))
        dust = max(0.0, min(1.0, (0.98 - z) / 0.85))
        # Subtle dark thermal-joint/collar/wrist-ring accents
        trim = 1.0 if ((1.50 < z < 1.56 and abs(x) < 0.22) or (0.60 < abs(x) < 0.65 and z > 1.25)) else 0.0
        ca.data[i].color = (glove, dust, trim, 1.0)

    # Upgrade materials IN-PLACE (NEVER clear materials or polygon material_index=1 visor gets wiped to 0!)
    mat_suit = bpy.data.materials.new("MAT_EVA_BetaCloth_Dusty")
    mat_suit.use_nodes = True
    nt = mat_suit.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.62
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.28

    tc = nt.nodes.new("ShaderNodeTexCoord")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "EVA_RestMask"
    sep_m = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr.outputs["Color"], sep_m.inputs["Color"])

    # Fine Beta-cloth ripstop fabric weave + regolith dust noise
    weave = nt.nodes.new("ShaderNodeTexWave")
    weave.wave_type = "BANDS"
    weave.inputs["Scale"].default_value = 150.0
    weave.inputs["Distortion"].default_value = 1.6
    nt.links.new(tc.outputs["Generated"], weave.inputs["Vector"])

    dust_n = nt.nodes.new("ShaderNodeTexNoise")
    dust_n.inputs["Scale"].default_value = 10.0
    dust_n.inputs["Detail"].default_value = 8.0
    dust_n.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Generated"], dust_n.inputs["Vector"])

    # Combine height dust mask (G) + ambient smudges with organic noise
    dust_base = nt.nodes.new("ShaderNodeMapRange")
    dust_base.inputs["From Min"].default_value = 0.0
    dust_base.inputs["From Max"].default_value = 1.0
    dust_base.inputs["To Min"].default_value = 0.16
    dust_base.inputs["To Max"].default_value = 0.80
    nt.links.new(sep_m.outputs["Green"], dust_base.inputs["Value"])

    dust_fac = nt.nodes.new("ShaderNodeMath")
    dust_fac.operation = "MULTIPLY"
    nt.links.new(dust_base.outputs["Result"], dust_fac.inputs[0])
    nt.links.new(dust_n.outputs["Fac"], dust_fac.inputs[1])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (0.76, 0.75, 0.72, 1.0)  # sun-weathered off-white Beta cloth
    mix_col.inputs["B"].default_value = (0.16, 0.15, 0.17, 1.0)  # dark basaltic regolith dust
    nt.links.new(dust_fac.outputs["Value"], mix_col.inputs["Factor"])

    # Dark anodized neck/wrist rings (B)
    mix_trim = nt.nodes.new("ShaderNodeMix")
    mix_trim.data_type = "RGBA"
    mix_trim.inputs["B"].default_value = (0.09, 0.10, 0.12, 1.0)
    nt.links.new(sep_m.outputs["Blue"], mix_trim.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], mix_trim.inputs["A"])

    # Dark blue-grey silicone/Chromel-R EVA gloves (R) so the pale grey HERO_ROCK_MASTER pops vividly!
    mix_glove = nt.nodes.new("ShaderNodeMix")
    mix_glove.data_type = "RGBA"
    mix_glove.inputs["B"].default_value = (0.11, 0.14, 0.19, 1.0)
    nt.links.new(sep_m.outputs["Red"], mix_glove.inputs["Factor"])
    nt.links.new(mix_trim.outputs["Result"], mix_glove.inputs["A"])
    nt.links.new(mix_glove.outputs["Result"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.20
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(weave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    mix_r = nt.nodes.new("ShaderNodeMix")
    mix_r.data_type = "FLOAT"
    mix_r.inputs["A"].default_value = 0.50
    mix_r.inputs["B"].default_value = 0.92
    nt.links.new(dust_fac.outputs["Value"], mix_r.inputs["Factor"])
    nt.links.new(mix_r.outputs["Result"], bsdf.inputs["Roughness"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Physical Gold-Coated Reflective EVA Visor (reflects ringed gas giant, starfield, glove & rock!)
    mat_visor = bpy.data.materials.new("MAT_EVA_Gold_Visor")
    mat_visor.use_nodes = True
    vnt = mat_visor.node_tree
    vnt.nodes.clear()
    vout = vnt.nodes.new("ShaderNodeOutputMaterial")
    vbsdf = vnt.nodes.new("ShaderNodeBsdfPrincipled")
    vbsdf.inputs["Base Color"].default_value = (0.94, 0.64, 0.18, 1.0)
    vbsdf.inputs["Metallic"].default_value = 0.97
    vbsdf.inputs["Roughness"].default_value = 0.04
    if "Coat Weight" in vbsdf.inputs:
        vbsdf.inputs["Coat Weight"].default_value = 1.0
        vbsdf.inputs["Coat Roughness"].default_value = 0.015
    vtc = vnt.nodes.new("ShaderNodeTexCoord")
    vn = vnt.nodes.new("ShaderNodeTexNoise")
    vn.inputs["Scale"].default_value = 85.0
    vn.inputs["Detail"].default_value = 6.0
    vr = vnt.nodes.new("ShaderNodeMapRange")
    vr.inputs["From Min"].default_value = 0.4
    vr.inputs["From Max"].default_value = 0.8
    vr.inputs["To Min"].default_value = 0.025
    vr.inputs["To Max"].default_value = 0.11
    vnt.links.new(vtc.outputs["Generated"], vn.inputs["Vector"])
    vnt.links.new(vn.outputs["Fac"], vr.inputs["Value"])
    vnt.links.new(vr.outputs["Result"], vbsdf.inputs["Roughness"])
    vnt.links.new(vbsdf.outputs["BSDF"], vout.inputs["Surface"])

    # Replace materials IN-PLACE so slot 1 (168 visor faces) stays strictly MAT_EVA_Gold_Visor!
    for idx in range(len(suit.data.materials)):
        old_m = suit.data.materials[idx]
        mname = old_m.name.lower() if old_m else ""
        if "astnt1_2" in mname or idx == 1:
            suit.data.materials[idx] = mat_visor
        else:
            suit.data.materials[idx] = mat_suit

    # Build a clean 31-bone 'cmu_mb' armature scaled to match the 1.88m T-posed NASA Astronaut,
    # align its arm bones into exact horizontal T-pose matching the EVA suit, then skin via 3D capsules!
    tmp_human = HumanService.create_human()
    rig = HumanService.add_builtin_rig(tmp_human, "cmu_mb", import_weights=False)
    rig.name = "Astronaut_Rig"
    bpy.context.view_layer.update()

    h_zs = [(tmp_human.matrix_world @ v.co).z for v in tmp_human.data.vertices]
    h_min, h_max = min(h_zs), max(h_zs)
    r_scale = 1.74 / max(0.1, h_max - h_min)
    rig.scale = (r_scale, r_scale, r_scale)
    rig.location = (0.0, 0.0, -h_min * r_scale)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.data.objects.remove(tmp_human, do_unlink=True)

    # Capture T-pose arm vertex sets cleanly for capsule skinning
    arm_l_vidx = set(v.index for v in suit.data.vertices if v.co.x > 0.28 and v.co.z > 1.15)
    arm_r_vidx = set(v.index for v in suit.data.vertices if v.co.x < -0.28 and v.co.z > 1.15)

    # Align arm bones horizontally along +-X at shoulder height (exact T-pose matching Astronaut.glb so hand & rock stay clearly front-and-center!)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = rig.data.edit_bones
    for side_s, pref in [(1.0, "Left"), (-1.0, "Right")]:
        sh_z = 1.44
        eb[f"{pref}Shoulder"].head = Vector((side_s * 0.04, 0.0, sh_z))
        eb[f"{pref}Shoulder"].tail = Vector((side_s * 0.24, 0.0, sh_z))
        eb[f"{pref}Arm"].head = Vector((side_s * 0.24, 0.0, sh_z))
        eb[f"{pref}Arm"].tail = Vector((side_s * 0.48, 0.0, sh_z))
        eb[f"{pref}ForeArm"].head = Vector((side_s * 0.48, 0.0, sh_z))
        eb[f"{pref}ForeArm"].tail = Vector((side_s * 0.72, 0.0, sh_z))
        eb[f"{pref}Hand"].head = Vector((side_s * 0.72, 0.0, sh_z))
        eb[f"{pref}Hand"].tail = Vector((side_s * 0.85, 0.0, sh_z))
    bpy.ops.object.mode_set(mode="OBJECT")

    # Exact 3D A-pose bone capsule skinning onto the real cmu_mb deform bones (smooth, zero jagged chest seams!)
    suit.vertex_groups.clear()
    deform_bones = [
        "Hips", "LowerBack", "Spine", "Spine1", "Neck", "Head",
        "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand",
        "RightShoulder", "RightArm", "RightForeArm", "RightHand",
        "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase",
        "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase",
    ]
    bone_segs = {}
    vgs = {}
    for bn in deform_bones:
        if bn in rig.data.bones:
            b = rig.data.bones[bn]
            a = rig.matrix_world @ b.head_local
            c = rig.matrix_world @ b.tail_local
            bone_segs[bn] = (a, c)
            vgs[bn] = suit.vertex_groups.new(name=bn)

    def pt_seg_dist(p, a, b):
        ab = b - a
        l2 = ab.length_squared
        if l2 < 1e-8:
            return (p - a).length
        t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
        return (p - (a + ab * t)).length

    visor_vidx = set(vi for p in suit.data.polygons if p.material_index == 1 for vi in p.vertices)

    for v in suit.data.vertices:
        p = v.co
        x, y, z = p.x, p.y, p.z
        # 1. Rigid polycarbonate helmet & reflective gold visor -> 100% Head!
        if (v.index in visor_vidx) or (z > 1.56 and abs(x) < 0.23 and y < 0.14):
            vgs["Head"].add([v.index], 1.0, "REPLACE")
            continue
        # 2. Rigid rear PLSS life-support backpack -> 100% Spine1!
        if y > 0.13 and 0.92 < z < 1.68 and abs(x) < 0.28 and v.index not in arm_l_vidx and v.index not in arm_r_vidx:
            vgs["Spine1"].add([v.index], 1.0, "REPLACE")
            continue

        # 3. Clean anatomical limb/torso region gating with smooth Gaussian falloff (sigma=0.14m -> silky folds!)
        if v.index in arm_l_vidx:
            cands = ["LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand"]
        elif v.index in arm_r_vidx:
            cands = ["RightShoulder", "RightArm", "RightForeArm", "RightHand"]
        elif z < 0.88:
            cands = ["LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase", "Hips"] if x >= 0.0 else ["RightUpLeg", "RightLeg", "RightFoot", "RightToeBase", "Hips"]
        else:
            cands = ["Hips", "LowerBack", "Spine", "Spine1", "Neck", "LeftShoulder", "RightShoulder"]

        dists = []
        for bn in cands:
            if bn in bone_segs:
                a, c = bone_segs[bn]
                dists.append((pt_seg_dist(p, a, c), bn))
        dists.sort(key=lambda t: t[0])
        top = dists[:3]
        ws = [(bn, math.exp(-(d / 0.14) ** 2)) for d, bn in top]
        s_w = sum(w for _, w in ws)
        if s_w < 1e-8:
            vgs[top[0][1]].add([v.index], 1.0, "REPLACE")
        else:
            for bn, w in ws:
                vgs[bn].add([v.index], w / s_w, "REPLACE")

    # Bind NASA_EVA_Astronaut cleanly to Astronaut_Rig via Armature modifier + Smooth Subdivision Surface!
    suit.parent = rig
    arm_mod = suit.modifiers.new("Armature", "ARMATURE")
    arm_mod.object = rig
    arm_mod.use_deform_preserve_volume = True
    sub_mod = suit.modifiers.new("Subsurf", "SUBSURF")
    sub_mod.levels = 1
    sub_mod.render_levels = 1

    # Create VisorForwardRef empty parented to Head bone so camera ALWAYS knows exact visor front!
    head_world = (rig.matrix_world @ rig.pose.bones["Head"].matrix).to_translation()
    visor_ref = bpy.data.objects.new("VisorForwardRef", None)
    bpy.context.scene.collection.objects.link(visor_ref)
    visor_ref.location = head_world + Vector((0.0, -0.60, 0.0))
    visor_ref.parent = rig
    visor_ref.parent_type = "BONE"
    visor_ref.parent_bone = "Head"
    visor_ref.matrix_parent_inverse = (rig.matrix_world @ rig.pose.bones["Head"].matrix).inverted()

    return rig, suit, visor_ref


def build_ringed_exoplanet_world(scene, sun_dir, cam_pos=None):
    """Pitch-black vacuum sky with crisp stars, colossal banded ringed gas giant & airless rocky terrain."""
    w = bpy.data.worlds.new("RingedExoplanetWorld")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0

    # Crisp procedural astronomical starfield in pure vacuum black
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 260.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (2.8, 2.9, 3.2, 1.0)
    ramp.color_ramp.elements[1].position = 0.038
    ramp.color_ramp.elements[1].color = (0.0005, 0.0007, 0.0012, 1.0)
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # ONE razor-sharp harsh distant Sun (0.53 deg solar disc = authentic airless vacuum shadows!)
    sun_d = bpy.data.lights.new("AlienSunKey", type="SUN")
    sun_d.energy = 8.5
    sun_d.color = (1.0, 0.97, 0.92)
    sun_d.angle = math.radians(0.55)
    sun_o = bpy.data.objects.new("AlienSunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = sun_dir.normalized().to_track_quat("-Z", "Y").to_euler()

    # Airless rocky exoplanet regolith ground (flat around origin so boots stay planted cleanly at Z=0)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=72, y_subdivisions=72, size=220.0, location=(0, 0, 0))
    gnd = bpy.context.active_object
    gnd.name = "ExoplanetRegolith"
    for v in gnd.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if r > 2.2:
            b = min(1.0, (r - 2.2) / 10.0)
            v.co.z = b * (
                1.4 * math.sin(v.co.x * 0.06 + 0.5) * math.cos(v.co.y * 0.05)
                + 0.35 * math.sin(v.co.x * 0.24) * math.sin(v.co.y * 0.21)
                + 0.08 * math.cos(v.co.x * 1.1 + v.co.y * 0.9)
            )
    gnd.data.update()
    for p in gnd.data.polygons:
        p.use_smooth = True

    gm = bpy.data.materials.new("MAT_Alien_Regolith")
    gm.use_nodes = True
    gnt = gm.node_tree
    gnt.nodes.clear()
    gout = gnt.nodes.new("ShaderNodeOutputMaterial")
    gbsdf = gnt.nodes.new("ShaderNodeBsdfPrincipled")
    gtc = gnt.nodes.new("ShaderNodeTexCoord")
    gmp = gnt.nodes.new("ShaderNodeMapping")
    gmp.inputs["Scale"].default_value = (48.0, 48.0, 48.0)
    gnt.links.new(gtc.outputs["UV"], gmp.inputs["Vector"])

    td = os.path.join(ASSETS_ROOT, "textures", "aerial_rocks_02")
    imd = gnt.nodes.new("ShaderNodeTexImage")
    imd.image = bpy.data.images.load(os.path.join(td, "aerial_rocks_02_Diffuse.jpg"), check_existing=True)
    hsv = gnt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.28  # stark basaltic alien regolith
    hsv.inputs["Value"].default_value = 0.42
    gnt.links.new(gmp.outputs["Vector"], imd.inputs["Vector"])
    gnt.links.new(imd.outputs["Color"], hsv.inputs["Color"])
    gnt.links.new(hsv.outputs["Color"], gbsdf.inputs["Base Color"])

    imn = gnt.nodes.new("ShaderNodeTexImage")
    imn.image = bpy.data.images.load(os.path.join(td, "aerial_rocks_02_nor_gl.jpg"), check_existing=True)
    imn.image.colorspace_settings.name = "Non-Color"
    nm = gnt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.25
    gnt.links.new(gmp.outputs["Vector"], imn.inputs["Vector"])
    gnt.links.new(imn.outputs["Color"], nm.inputs["Color"])
    gnt.links.new(nm.outputs["Normal"], gbsdf.inputs["Normal"])
    gbsdf.inputs["Roughness"].default_value = 0.94
    gnt.links.new(gbsdf.outputs["BSDF"], gout.inputs["Surface"])
    gnd.data.materials.append(gm)

    # Scatter real photo-scanned boulders (linked from Poly Haven CC0 boulder_01) across the alien plain
    b_gltf = os.path.join(ASSETS_ROOT, "models", "boulder_01", "boulder_01.gltf")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=b_gltf)
    b_objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    if b_objs:
        src = b_objs[0]
        src.location = (0, 0, -50)
        src.data.materials.clear()
        src.data.materials.append(gm)
        rng = random.Random(101)
        for i in range(45):
            ang = rng.uniform(0, 6.28)
            rad = rng.uniform(6.5, 42.0)
            bx, by = math.cos(ang) * rad, math.sin(ang) * rad
            if cam_pos is not None and math.hypot(bx - cam_pos.x, by - cam_pos.y) < 6.5:
                continue
            inst = bpy.data.objects.new(f"AlienBoulder_{i}", src.data)
            # boulder_01.gltf is ~5m wide native -> scale 0.04..0.22 produces realistic 0.2m..1.1m exoplanet rocks!
            s = rng.uniform(0.04, 0.22)
            inst.location = (bx, by, -0.02)
            inst.rotation_euler = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
            inst.scale = (s, s * rng.uniform(0.75, 1.25), s * rng.uniform(0.45, 0.85))
            scene.collection.objects.link(inst)


def add_ringed_gas_giant(scene, cam_fwd, cam_right):
    """
    Colossal banded gas giant with translucent multi-band rings hanging low on the horizon
    behind-right of the astronaut — reflected cleanly inside the gold visor!
    """
    planet_pos = cam_fwd * 420.0 + cam_right * 115.0 + Vector((0.0, 0.0, 95.0))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=72.0, location=planet_pos)
    planet = bpy.context.active_object
    planet.name = "RingedGasGiant"
    planet.rotation_euler = (math.radians(16), math.radians(-18), 0)
    for p in planet.data.polygons:
        p.use_smooth = True

    pmat = bpy.data.materials.new("MAT_Gas_Giant_Bands")
    pmat.use_nodes = True
    nt = pmat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 5.5
    wave.inputs["Distortion"].default_value = 3.2
    wave.inputs["Detail"].default_value = 6.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.12
    ramp.color_ramp.elements[0].color = (0.34, 0.25, 0.18, 1.0)
    e1 = ramp.color_ramp.elements.new(0.45)
    e1.color = (0.72, 0.62, 0.48, 1.0)
    e2 = ramp.color_ramp.elements.new(0.70)
    e2.color = (0.50, 0.38, 0.28, 1.0)
    ramp.color_ramp.elements[3].position = 0.92
    ramp.color_ramp.elements[3].color = (0.82, 0.75, 0.62, 1.0)
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    planet.data.materials.append(pmat)

    # Flat translucent ring disc with radial Cassini division bands!
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=165.0, fill_type="NGON", location=planet_pos)
    ring = bpy.context.active_object
    ring.name = "GasGiantRings"
    ring.rotation_euler = (math.radians(74), math.radians(-22), math.radians(10))

    rmat = bpy.data.materials.new("MAT_Gas_Giant_Rings")
    rmat.use_nodes = True
    rnt = rmat.node_tree
    rnt.nodes.clear()
    rout = rnt.nodes.new("ShaderNodeOutputMaterial")
    rbsdf = rnt.nodes.new("ShaderNodeBsdfPrincipled")
    rbsdf.inputs["Roughness"].default_value = 0.78
    rtc = rnt.nodes.new("ShaderNodeTexCoord")
    # Radial distance from ring center in Object coords (0..165m)
    vlen = rnt.nodes.new("ShaderNodeVectorMath")
    vlen.operation = "LENGTH"
    rnt.links.new(rtc.outputs["Object"], vlen.inputs[0])

    # Normalize radius [94m..164m] -> [0..1]
    rmap = rnt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["From Min"].default_value = 92.0
    rmap.inputs["From Max"].default_value = 165.0
    rmap.clamp = False
    rnt.links.new(vlen.outputs["Value"], rmap.inputs["Value"])

    # Fine concentric icy ring ringlets + Cassini gap
    rwave = rnt.nodes.new("ShaderNodeTexWave")
    rwave.wave_type = "RINGS"
    rwave.rings_direction = "Z"
    rwave.inputs["Scale"].default_value = 0.35
    rwave.inputs["Detail"].default_value = 4.0
    rnt.links.new(rtc.outputs["Object"], rwave.inputs["Vector"])

    # Alpha mask: inner hole < 94m = 0, Cassini gap ~134..141m = 0.04, outer > 164m = 0
    aramp = rnt.nodes.new("ShaderNodeValToRGB")
    aramp.color_ramp.elements[0].position = 0.0
    aramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_in = aramp.color_ramp.elements.new(0.05)
    e_in.color = (0.68, 0.68, 0.68, 1.0)
    e_c1 = aramp.color_ramp.elements.new(0.56)
    e_c1.color = (0.76, 0.76, 0.76, 1.0)
    e_gap = aramp.color_ramp.elements.new(0.62)
    e_gap.color = (0.04, 0.04, 0.04, 1.0)
    e_c2 = aramp.color_ramp.elements.new(0.68)
    e_c2.color = (0.58, 0.58, 0.58, 1.0)
    aramp.color_ramp.elements[-1].position = 0.99
    aramp.color_ramp.elements[-1].color = (0.0, 0.0, 0.0, 1.0)
    rnt.links.new(rmap.outputs["Result"], aramp.inputs["Fac"])

    cramp = rnt.nodes.new("ShaderNodeValToRGB")
    cramp.color_ramp.elements[0].position = 0.2
    cramp.color_ramp.elements[0].color = (0.62, 0.55, 0.45, 1.0)
    cramp.color_ramp.elements[1].position = 0.8
    cramp.color_ramp.elements[1].color = (0.88, 0.82, 0.72, 1.0)
    rnt.links.new(rwave.outputs["Fac"], cramp.inputs["Fac"])

    rnt.links.new(cramp.outputs["Color"], rbsdf.inputs["Base Color"])
    rnt.links.new(aramp.outputs["Color"], rbsdf.inputs["Alpha"])
    rnt.links.new(rbsdf.outputs["BSDF"], rout.inputs["Surface"])
    ring.data.materials.append(rmat)


def add_low_gravity_dust_puffs(scene, rig, start_f=1, end_f=72):
    """Subtle ballistic regolith dust grains kicked up slowly from the astronaut's boots (g = -3.2 m/s^2, zero air drag)."""
    scene.frame_set(15)
    bpy.context.view_layer.update()
    boot_p = (rig.matrix_world @ rig.pose.bones["RightFoot"].matrix).to_translation()
    boot_p.z = 0.03

    dmat = bpy.data.materials.new("MAT_LowG_Dust")
    dmat.use_nodes = True
    bsdf = dmat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.28, 0.27, 0.28, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95

    rng = random.Random(77)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.006, location=(0, 0, -50))
    grain_src = bpy.context.active_object
    grain_src.data.materials.append(dmat)

    for i in range(42):
        g_obj = bpy.data.objects.new(f"LowGDust_{i}", grain_src.data)
        scene.collection.objects.link(g_obj)
        s = rng.uniform(0.5, 2.2)
        g_obj.scale = (s, s, s)
        t0_f = rng.randint(10, 45)
        v0 = Vector((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), rng.uniform(0.55, 1.35)))
        p0 = boot_p + Vector((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 0.0))
        for f in range(start_f, end_f + 1, 3):
            if f < t0_f:
                g_obj.location = (0, 0, -10)
            else:
                dt = (f - t0_f) / 24.0
                p = p0 + v0 * dt + Vector((0, 0, -1.6 * dt * dt))  # 0.5 * (-3.2) = -1.6 low gravity!
                if p.z < 0.004:
                    p.z = 0.004
                g_obj.location = p
            g_obj.keyframe_insert("location", frame=f)


def attach_and_loft_astronaut_rock(scene, rig, rock, start_f=1, end_f=72):
    """
    Finds the slow low-gravity toss release frame in '124_12.bvh' (underhand toss at 0.45x),
    locks HERO_ROCK_MASTER into the astronaut's dusty right glove until release, then lofts
    it gracefully upward under low gravity (g = -3.2 m/s^2) toward the black starfield!
    """
    hand_pos = {}
    for f in range(start_f, end_f + 1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        pb = rig.pose.bones["RightHand"]
        hm = rig.matrix_world @ pb.matrix
        # Offset cleanly into gloved palm facing camera, clear of the chest DCM!
        gp = hm @ Vector((0.0, 0.11, 0.04))
        hand_pos[f] = (gp.copy(), hm.to_quaternion().normalized())

    # Find upward peak-velocity gentle toss moment in middle-late range (around 60-85% of shot)
    r_lo = max(start_f + 10, int(end_f * 0.55))
    r_hi = min(end_f - 14, int(end_f * 0.85))
    best_f = (r_lo + r_hi) // 2
    best_score = -1e9
    for f in range(r_lo, r_hi):
        v = (hand_pos[f + 1][0] - hand_pos[f - 1][0]) * 12.0
        score = v.z * 2.0 + v.length
        if hand_pos[f][0].z > 1.00 and score > best_score:
            best_score = score
            best_f = f

    p_rel, q_rel = hand_pos[best_f]
    v_hand = (hand_pos[best_f + 1][0] - hand_pos[best_f - 1][0]) * 12.0
    horiz = Vector((v_hand.x, v_hand.y, 0.0))
    if horiz.length < 0.2:
        horiz = Vector((0.0, -1.0, 0.0))
    horiz.normalize()
    # Gentle, eerie low-gravity loft (~5.5 m/s rising effortlessly into pitch-black sky!)
    v_launch = horiz * 3.8 + Vector((0.0, 0.0, 4.6))
    print(f"Astronaut Low-G Toss release frame: f={best_f} | p_rel=({p_rel.x:.2f},{p_rel.y:.2f},{p_rel.z:.2f}) | v_launch=({v_launch.x:.1f},{v_launch.y:.1f},{v_launch.z:.1f})")

    rock.rotation_mode = "QUATERNION"
    g_low = Vector((0.0, 0.0, -3.2))  # ~0.33g exoplanet gravity!
    for f in range(start_f, end_f + 1):
        if f <= best_f:
            pos, quat = hand_pos[f]
            rock.location = pos
            rock.rotation_quaternion = quat
        else:
            dt = (f - best_f) / 24.0
            rock.location = p_rel + v_launch * dt + 0.5 * g_low * (dt * dt)
            spin = Euler((dt * 2.8, dt * 1.9, dt * 1.2), "XYZ").to_quaternion()  # slow hypnotic space tumble!
            rock.rotation_quaternion = (spin @ q_rel).normalized()
        rock.keyframe_insert("location", frame=f)
        rock.keyframe_insert("rotation_quaternion", frame=f)

    return best_f, p_rel, v_launch


def setup_astronaut_camera(scene, rig, visor_ref, rock, release_f, v_launch, start_f=1, end_f=72):
    """
    Still, eerie slow-dolly 45mm f/4.0 camera positioned 3/4 FRONT of the astronaut (NEVER behind!),
    using VisorForwardRef so the gold visor, dusty gloved hand, pale grey rock, AND ringed gas giant
    are 100% guaranteed unobstructed in frame!
    """
    scene.frame_set(release_f)
    bpy.context.view_layer.update()
    head_p = (rig.matrix_world @ rig.pose.bones["Head"].matrix).to_translation()
    hips_p = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).to_translation()
    visor_p = visor_ref.matrix_world.to_translation()

    fwd = Vector((visor_p.x - head_p.x, visor_p.y - head_p.y, 0.0))
    if fwd.length < 0.05:
        fwd = Vector((0.0, -1.0, 0.0))
    fwd.normalize()
    right = fwd.cross(Vector((0, 0, 1))).normalized()

    # Place camera 3/4 FRONT-RIGHT (+fwd, +right) showing visor, dark glove, pale rock, torso/legs & ringed planet!
    cam_start = hips_p + fwd * 3.70 + right * 1.90 + Vector((0.0, 0.0, 0.28))
    cam_end = hips_p + fwd * 3.30 + right * 1.65 + Vector((0.0, 0.0, 0.42))

    target = bpy.data.objects.new("CamTarget_Astro", None)
    scene.collection.objects.link(target)

    cd = bpy.data.cameras.new("Cam_S12_45mm")
    cd.lens = 45.0
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 2500.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = 4.5
    cd.dof.aperture_blades = 7

    co = bpy.data.objects.new("Cam_S12_50mm", cd)
    scene.collection.objects.link(co)
    scene.camera = co

    tt = co.constraints.new("TRACK_TO")
    tt.target = target
    tt.track_axis = "TRACK_NEGATIVE_Z"
    tt.up_axis = "UP_Y"

    for f in range(start_f, end_f + 1, 2):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        hp = (rig.matrix_world @ rig.pose.bones["Head"].matrix).to_translation()
        rp = rock.location.copy()
        u = (f - start_f) / max(1.0, float(end_f - start_f))
        co.location = cam_start.lerp(cam_end, u * u * (3.0 - 2.0 * u))
        co.keyframe_insert("location", frame=f)

        # Frame visor + gloved hand + rock on left-center third so colossal ringed planet fills upper-right sky!
        if f <= release_f + 4:
            tgt = hp.lerp(rp, 0.42) + right * (-0.36) + Vector((0, 0, -0.02))
        else:
            post = min(1.0, (f - (release_f + 4)) / 14.0)
            tgt = (hp.lerp(rp, 0.42) + right * (-0.36)).lerp(rp, post * 0.72)
        target.location = tgt
        target.keyframe_insert("location", frame=f)

    # Return camera look direction for placing the ringed gas giant right inside the upper-right sky!
    cam_look_fwd = (head_p - cam_start)
    cam_look_fwd.z = 0.0
    cam_look_fwd.normalize()
    cam_look_right = cam_look_fwd.cross(Vector((0, 0, 1))).normalized()
    print(f"S12 Camera 3/4 front: cam={tuple(round(c,2) for c in cam_start)} | head={tuple(round(c,2) for c in head_p)} | visor_fwd={tuple(round(c,2) for c in fwd)}")
    return co, cam_look_fwd, cam_look_right, cam_start


def build_scene(samples=96, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=144)
    scene.view_settings.exposure = 0.1
    setup_compositor_film_grain(scene)

    rig, suit, visor_ref = build_rigged_nasa_astronaut()

    # COMPLETELY SEPARATE CMU MOCAP ('124_12.bvh' underhand toss at 0.36x low-gravity stiff speed across 6.0s!)
    bvh_path = os.path.join(ASSETS_ROOT, "mocap", "124_12.bvh")
    retarget_bvh_to_cmu_rig(
        rig,
        bvh_path=bvh_path,
        bvh_start_frame=1080,
        out_start_frame=1,
        out_frame_count=144,
        speed_mult=0.36,        # slow heavy 0.33g EVA performance!
        yaw_offset_deg=0.0,
        ground_z=0.0,
        sole_offset=0.10,       # heavy EVA boot sole height
        stiffness_blend=0.22,   # pressurized 4.3 psi suit stiffness
        smooth_passes=3,        # heavy inertia
    )

    rock = build_hero_rock("HERO_ROCK_MASTER")
    release_f, p_rel, v_launch = attach_and_loft_astronaut_rock(scene, rig, rock, start_f=1, end_f=144)
    _, cam_fwd, cam_right, cam_start = setup_astronaut_camera(scene, rig, visor_ref, rock, release_f, v_launch, start_f=1, end_f=144)

    # Harsh side-front sun lighting BOTH the ringed gas giant AND astronaut visor/glove/rock!
    sun_dir = (cam_fwd * 0.42 - cam_right * 0.78 + Vector((0, 0, -0.45))).normalized()
    build_ringed_exoplanet_world(scene, sun_dir, cam_pos=cam_start)
    add_ringed_gas_giant(scene, cam_fwd, cam_right)
    add_low_gravity_dust_puffs(scene, rig, start_f=1, end_f=144)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
        print(f"Saved S12 scene: {save_blend}")

    return scene, release_f


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res-scale", type=int, default=100)
    ap.add_argument("--frames", type=str, default="20,REL,62")
    ap.add_argument("--out-dir", type=str, default="/home/antigravity/raycoding1-collab/Change-/renders/step2_qc/s12")
    ap.add_argument("--save-blend", type=str, default="")
    args = ap.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    scene, release_f = build_scene(
        samples=args.samples,
        res_scale=args.res_scale,
        save_blend=args.save_blend or None,
    )

    frame_list = []
    for part in args.frames.split(","):
        part = part.strip()
        if part == "REL":
            frame_list.append(release_f)
        elif "-" in part:
            a, b = map(int, part.split("-"))
            frame_list.extend(range(a, b + 1))
        elif part:
            frame_list.append(int(part))

    for f in frame_list:
        scene.frame_set(f)
        out_path = os.path.join(args.out_dir, f"s12_f{f:04d}.png")
        scene.render.filepath = out_path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        print(f"S12 frame {f:04d}: {dt:.1f}s | peak_rss={rss_mb:.0f} MB -> {out_path}")


if __name__ == "__main__":
    main()
