#!/usr/bin/env python3
"""
EVOLUTION — Canonical Hero Rock Builder (HERO_ROCK_MASTER)
Uses Poly Haven CC0 photo-scanned 'boulder_01' scaled to fist-sized
9.5 x 7.2 x 5.8 cm pale grey quartzite/limestone cobble with a distinct
notched ridge and faint pale quartz vein.

Reused identically across Shots S01, S03, S12, S13, S14.
"""

import math
import os
import bpy
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS_ROOT = os.path.join(REPO_ROOT, "assets", "downloads")


def build_hero_rock(name="HERO_ROCK_MASTER", collection=None):
    """Import photo-scanned boulder_01 (CC0), normalize to 9.5x7.2x5.8 cm pale grey cobble."""
    gltf_path = os.path.join(ASSETS_ROOT, "models", "boulder_01", "boulder_01.gltf")
    existing = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=gltf_path)
    new_objs = [o for o in bpy.data.objects if o not in existing]
    mesh_objs = [o for o in new_objs if o.type == "MESH"]
    if not mesh_objs:
        raise RuntimeError(f"Failed to import mesh from {gltf_path}")

    rock = mesh_objs[0]
    for o in new_objs:
        if o != rock:
            bpy.data.objects.remove(o, do_unlink=True)

    rock.name = name
    rock.parent = None
    rock.location = (0.0, 0.0, 0.0)
    rock.rotation_euler = (0.0, 0.0, 0.0)
    rock.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

    # Center vertices at origin and scale to exact fist-sized dimensions: 9.5 x 7.2 x 5.8 cm
    verts = rock.data.vertices
    xs = [v.co.x for v in verts]
    ys = [v.co.y for v in verts]
    zs = [v.co.z for v in verts]
    cx, cy, cz = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5
    sx = max(1e-4, max(xs) - min(xs))
    sy = max(1e-4, max(ys) - min(ys))
    sz = max(1e-4, max(zs) - min(zs))

    target_x, target_y, target_z = 0.095, 0.072, 0.058
    for v in verts:
        x = (v.co.x - cx) / sx * target_x
        y = (v.co.y - cy) / sy * target_y
        z = (v.co.z - cz) / sz * target_z
        # Subtle iconic notched ridge on upper-right edge so rock is recognizable in every shot
        if x > 0.015 and z > 0.010:
            notch = math.exp(-((x - 0.028) ** 2 / 0.00018 + (y - 0.006) ** 2 / 0.00035))
            z -= 0.0075 * notch
        v.co = Vector((x, y, z))
    rock.data.update()

    # Decimate lightly to ~12k triangles for crisp silhouette & fast CPU BVH
    dec = rock.modifiers.new("DecimateRock", "DECIMATE")
    dec.ratio = 0.12
    bpy.context.view_layer.objects.active = rock
    bpy.ops.object.modifier_apply(modifier=dec.name)
    for p in rock.data.polygons:
        p.use_smooth = True

    # Build calibrated pale-grey limestone/quartzite shader (clearly visible on both skin & EVA glove!)
    mat = bpy.data.materials.new("MAT_Hero_Pale_Grey_Rock")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.42

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    diff_path = os.path.join(ASSETS_ROOT, "models", "boulder_01", "textures", "boulder_01_diff_2k.jpg")
    nor_path = os.path.join(ASSETS_ROOT, "models", "boulder_01", "textures", "boulder_01_nor_gl_2k.jpg")
    arm_path = os.path.join(ASSETS_ROOT, "models", "boulder_01", "textures", "boulder_01_arm_2k.jpg")

    img_diff = nt.nodes.new("ShaderNodeTexImage")
    img_diff.image = bpy.data.images.load(diff_path, check_existing=True)

    # Desaturate & lift scanned rock albedo cleanly to calibrated pale grey (~0.58 linear)
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 0.22
    hsv.inputs["Value"].default_value = 2.35

    # Faint pale quartz mineral vein cutting diagonally through the stone
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 18.0
    wave.inputs["Distortion"].default_value = 6.5
    wave.inputs["Detail"].default_value = 5.0
    ramp_vein = nt.nodes.new("ShaderNodeValToRGB")
    ramp_vein.color_ramp.elements[0].position = 0.86
    ramp_vein.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_vein.color_ramp.elements[1].position = 0.96
    ramp_vein.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix_vein = nt.nodes.new("ShaderNodeMix")
    mix_vein.data_type = "RGBA"
    mix_vein.inputs["B"].default_value = (0.84, 0.83, 0.79, 1.0)

    # Subtle ambient occlusion darkening in micro-pits
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 2
    ao.inputs["Distance"].default_value = 0.015
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.45

    nt.links.new(tex_coord.outputs["UV"], img_diff.inputs["Vector"])
    nt.links.new(img_diff.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(tex_coord.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp_vein.inputs["Fac"])
    nt.links.new(ramp_vein.outputs["Color"], mix_vein.inputs["Factor"])
    nt.links.new(hsv.outputs["Color"], mix_vein.inputs["A"])
    nt.links.new(mix_vein.outputs["Result"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    # Normal + Roughness from scanned maps
    img_nor = nt.nodes.new("ShaderNodeTexImage")
    img_nor.image = bpy.data.images.load(nor_path, check_existing=True)
    img_nor.image.colorspace_settings.name = "Non-Color"
    nor_map = nt.nodes.new("ShaderNodeNormalMap")
    nor_map.inputs["Strength"].default_value = 0.85
    nt.links.new(tex_coord.outputs["UV"], img_nor.inputs["Vector"])
    nt.links.new(img_nor.outputs["Color"], nor_map.inputs["Color"])
    nt.links.new(nor_map.outputs["Normal"], bsdf.inputs["Normal"])

    img_arm = nt.nodes.new("ShaderNodeTexImage")
    img_arm.image = bpy.data.images.load(arm_path, check_existing=True)
    img_arm.image.colorspace_settings.name = "Non-Color"
    sep_arm = nt.nodes.new("ShaderNodeSeparateColor")
    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.inputs["From Min"].default_value = 0.0
    mr_rough.inputs["From Max"].default_value = 1.0
    mr_rough.inputs["To Min"].default_value = 0.52
    mr_rough.inputs["To Max"].default_value = 0.88
    nt.links.new(tex_coord.outputs["UV"], img_arm.inputs["Vector"])
    nt.links.new(img_arm.outputs["Color"], sep_arm.inputs["Color"])
    nt.links.new(sep_arm.outputs["Green"], mr_rough.inputs["Value"])
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    rock.data.materials.clear()
    rock.data.materials.append(mat)

    if collection is not None and rock.name not in collection.objects:
        for c in list(rock.users_collection):
            c.objects.unlink(rock)
        collection.objects.link(rock)

    return rock
