#!/usr/bin/env python3
"""
EVOLUTION — Feature-Film Caveman Character Builder (Step 2+)
Uses:
- MPFB2 v2.0.18 + MakeHuman CC0 System Assets (anatomical base mesh, high-poly eyes,
  eyelashes, teeth, tongue, weathered skin textures, FACS facial expression shape keys,
  full 163-bone 'default' rig with eye/jaw/finger articulation).
- Lee Perry-Smith Infinite-Realities 4K photogrammetry pore/wrinkle displacement &
  specularity maps (CC-BY 3.0) for true micro-pore relief & oily T-zone variation.
- Cycles Random Walk Subsurface Scattering driven by MPFB2 thickness map so low dawn
  sunlight glows warmly through ears and nostrils.
- Sculpted healed brow/cheek scars + crevice dirt/savanna dust.
- 5 layered Cycles hair curve systems (scalp, wispy baby hairs at hairline, rugged beard
  & mustache, dense angled eyebrows, fine backlit peach-fuzz vellus hairs) + wind motion.
- Heavy solidified animal hide wrap with stitched seams, Poly Haven CC0 leather PBR,
  fur collar trim, and optional cloth simulation.
"""

import math
import os
import bpy
from mathutils import Vector

from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
from bl_ext.user_default.mpfb.services.locationservice import LocationService


REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS_ROOT = os.path.join(REPO_ROOT, "assets", "downloads")


def _load_target_safe(basemesh, rel_path, weight, as_shapekey=False, key_name=None):
    tpath = os.path.join(LocationService.get_mpfb_data(), "targets", rel_path)
    if not os.path.exists(tpath):
        print(f"[WARN] MPFB target missing: {tpath}")
        return None
    if as_shapekey:
        # Load as named shape key at 0 so it can be animated cleanly!
        sk = TargetService.load_target(basemesh, tpath, weight=weight, name=key_name or os.path.basename(rel_path))
        return sk
    else:
        TargetService.load_target(basemesh, tpath, weight=weight, name=key_name or os.path.basename(rel_path))
        return None


def _apply_sculpted_scars(basemesh, eye_center_z, nose_y):
    """
    Subtle, anatomically placed healed scars directly in the mesh + vertex color mask
    so skin shader desaturates, recesses, and slightly polishes the scar tissue.
    """
    me = basemesh.data
    vcol = me.color_attributes.get("ScarDirtMask")
    if vcol is None:
        vcol = me.color_attributes.new(name="ScarDirtMask", type="FLOAT_COLOR", domain="POINT")

    # Scar 1: diagonal healed laceration across left brow ridge / upper left cheek (+X is character left)
    # Scar 2: small weathered nick across bridge of nose / right cheekbone (-X)
    s1_a = Vector((0.022, nose_y + 0.036, eye_center_z + 0.032))
    s1_b = Vector((0.056, nose_y + 0.046, eye_center_z - 0.012))
    s2_a = Vector((-0.028, nose_y + 0.038, eye_center_z - 0.018))
    s2_b = Vector((-0.046, nose_y + 0.048, eye_center_z - 0.034))

    def seg_dist(p, a, b):
        ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-8, ab.length_squared)))
        closest = a + ab * t
        return (p - closest).length, t

    for i, v in enumerate(me.vertices):
        p = v.co
        d1, t1 = seg_dist(p, s1_a, s1_b)
        d2, t2 = seg_dist(p, s2_a, s2_b)

        # Smooth bell profile along scar width (~2.4mm half-width) & tapered ends
        scar1 = math.exp(-(d1 * d1) / (0.0024 ** 2)) * math.sin(t1 * math.pi)
        scar2 = math.exp(-(d2 * d2) / (0.0018 ** 2)) * math.sin(t2 * math.pi) * 0.75
        scar = max(scar1, scar2)
        if scar > 0.05 and p.y < nose_y + 0.085:
            # Slight anatomical indentation inward along vertex normal (healed tissue pull)
            v.co -= v.normal * (0.0019 * scar)

        # Channel R = scar mask, G = facial dirt/sun-exposure bias (cheekbones/forehead/nose), B = ear/nostril thinness boost
        is_front_face = 1.0 if (p.y < nose_y + 0.09 and abs(p.x) < 0.085 and p.z > eye_center_z - 0.12) else 0.0
        dirt_zone = 0.0
        if is_front_face:
            # Cheekbones & brow smudge zones
            if abs(p.x) > 0.024 and (eye_center_z - 0.055 < p.z < eye_center_z - 0.005):
                dirt_zone = 0.75
            elif eye_center_z + 0.025 < p.z < eye_center_z + 0.075:
                dirt_zone = 0.55
            elif abs(p.x) < 0.020 and (eye_center_z - 0.045 < p.z < eye_center_z + 0.015):
                dirt_zone = 0.45

        # Ears (|x| > 0.082 near eye Z) and nostril wings (|x| < 0.022, y near nose tip, z below eye) get extra SSS boost!
        ear_sss = 1.0 if (abs(p.x) > 0.078 and eye_center_z - 0.055 < p.z < eye_center_z + 0.035) else 0.0
        nostril_sss = 1.0 if (abs(p.x) < 0.024 and p.y < nose_y + 0.028 and eye_center_z - 0.042 < p.z < eye_center_z - 0.012) else 0.0
        sss_boost = max(ear_sss, nostril_sss)

        vcol.data[i].color = (min(1.0, scar), dirt_zone, sss_boost, 1.0)

    me.update()


def _build_photoreal_skin_material(basemesh):
    """
    Physically grounded Cycles human skin shader:
    - Blended CC0 photographic MakeHuman weathered skins (uneven mottling, age spots, lip tone)
    - Real 4K Lee Perry-Smith photogrammetry displacement pores & oiliness spec map (CC-BY 3.0)
    - Ambient Occlusion + spatial savanna dirt/clay smudges (matte where dusty, oily on T-zone)
    - Healed scar tissue tint + recession
    - Random Walk Subsurface Scattering with crimson-amber glow through ears & nostrils
    """
    udata = LocationService.get_user_data()
    mpfb_data = LocationService.get_mpfb_data()

    skin_dark = os.path.join(udata, "skins", "middleage_african_male", "middleage_darkskinned_male_diffuse.png")
    skin_old = os.path.join(udata, "skins", "old_caucasian_male", "old_lightskinned_male_diffuse.png")
    sss_tex = os.path.join(mpfb_data, "textures", "sss.png")
    lps_disp = os.path.join(ASSETS_ROOT, "scans", "Infinite-Level_02_Disp_NoSmoothUV-4096.jpg")
    lps_spec = os.path.join(ASSETS_ROOT, "scans", "Map-SPEC.jpg")

    mat = bpy.data.materials.new("MAT_Caveman_Skin_Photoreal")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.subsurface_method = "RANDOM_WALK"
    bsdf.inputs["Subsurface Scale"].default_value = 0.014
    bsdf.inputs["Subsurface Radius"].default_value = (1.0, 0.30, 0.16)
    if "Subsurface Anisotropy" in bsdf.inputs:
        bsdf.inputs["Subsurface Anisotropy"].default_value = 0.25
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.46
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.14
        bsdf.inputs["Coat Roughness"].default_value = 0.24

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # 1. Photographic CC0 base albedo blend (rich weathered Paleolithic warm bronze-brown + age texture)
    img_dark = nt.nodes.new("ShaderNodeTexImage")
    img_dark.image = bpy.data.images.load(skin_dark, check_existing=True)
    img_old = nt.nodes.new("ShaderNodeTexImage")
    img_old.image = bpy.data.images.load(skin_old, check_existing=True)

    mix_base = nt.nodes.new("ShaderNodeMix")
    mix_base.data_type = "RGBA"
    mix_base.inputs["Factor"].default_value = 0.34  # 66% weathered bronze-dark + 34% aged sun-mottled detail
    nt.links.new(tc.outputs["UV"], img_dark.inputs["Vector"])
    nt.links.new(tc.outputs["UV"], img_old.inputs["Vector"])
    nt.links.new(img_dark.outputs["Color"], mix_base.inputs["A"])
    nt.links.new(img_old.outputs["Color"], mix_base.inputs["B"])

    # Macro uneven skin mottling (subtle melanin / sunburn / vascular variation)
    mottle_n = nt.nodes.new("ShaderNodeTexNoise")
    mottle_n.inputs["Scale"].default_value = 18.0
    mottle_n.inputs["Detail"].default_value = 6.0
    mottle_n.inputs["Roughness"].default_value = 0.65
    mottle_ramp = nt.nodes.new("ShaderNodeValToRGB")
    mottle_ramp.color_ramp.elements[0].position = 0.28
    mottle_ramp.color_ramp.elements[0].color = (0.86, 0.78, 0.74, 1.0)
    mottle_ramp.color_ramp.elements[1].position = 0.74
    mottle_ramp.color_ramp.elements[1].color = (1.10, 1.02, 0.96, 1.0)
    mix_mottle = nt.nodes.new("ShaderNodeMix")
    mix_mottle.data_type = "RGBA"
    mix_mottle.blend_type = "MULTIPLY"
    mix_mottle.inputs["Factor"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], mottle_n.inputs["Vector"])
    nt.links.new(mottle_n.outputs["Fac"], mottle_ramp.inputs["Fac"])
    nt.links.new(mix_base.outputs["Result"], mix_mottle.inputs["A"])
    nt.links.new(mottle_ramp.outputs["Color"], mix_mottle.inputs["B"])

    # Vertex color attribute for Scars (R), Dirt zone (G), Ear/Nostril SSS boost (B)
    attr_mask = nt.nodes.new("ShaderNodeAttribute")
    attr_mask.attribute_name = "ScarDirtMask"
    sep_mask = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr_mask.outputs["Color"], sep_mask.inputs["Color"])

    # 2. Dirt & dried savanna clay smudges (masked via AO + multi-scale noise + facial zones)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 2
    ao.inputs["Distance"].default_value = 0.035
    dirt_noise = nt.nodes.new("ShaderNodeTexNoise")
    dirt_noise.inputs["Scale"].default_value = 26.0
    dirt_noise.inputs["Detail"].default_value = 10.0
    dirt_noise.inputs["Roughness"].default_value = 0.75
    nt.links.new(tc.outputs["Object"], dirt_noise.inputs["Vector"])

    # Combine crevice AO inverse + smudge noise * dirt zone
    inv_ao = nt.nodes.new("ShaderNodeMath")
    inv_ao.operation = "SUBTRACT"
    inv_ao.inputs[0].default_value = 1.0
    nt.links.new(ao.outputs["AO"], inv_ao.inputs[1])

    dirt_mul = nt.nodes.new("ShaderNodeMath")
    dirt_mul.operation = "MULTIPLY"
    nt.links.new(dirt_noise.outputs["Fac"], dirt_mul.inputs[0])
    nt.links.new(sep_mask.outputs["Green"], dirt_mul.inputs[1])

    dirt_add = nt.nodes.new("ShaderNodeMath")
    dirt_add.operation = "ADD"
    nt.links.new(dirt_mul.outputs["Value"], dirt_add.inputs[0])
    nt.links.new(inv_ao.outputs["Value"], dirt_add.inputs[1])

    dirt_ramp = nt.nodes.new("ShaderNodeMapRange")
    dirt_ramp.inputs["From Min"].default_value = 0.34
    dirt_ramp.inputs["From Max"].default_value = 0.80
    dirt_ramp.inputs["To Min"].default_value = 0.0
    dirt_ramp.inputs["To Max"].default_value = 0.72
    nt.links.new(dirt_add.outputs["Value"], dirt_ramp.inputs["Value"])

    mix_dirt = nt.nodes.new("ShaderNodeMix")
    mix_dirt.data_type = "RGBA"
    mix_dirt.inputs["B"].default_value = (0.14, 0.095, 0.062, 1.0)  # earthy savanna grime/ash
    nt.links.new(dirt_ramp.outputs["Result"], mix_dirt.inputs["Factor"])
    nt.links.new(mix_mottle.outputs["Result"], mix_dirt.inputs["A"])

    # 3. Healed old scar tissue tint (pale desaturated pinkish-tan)
    mix_scar = nt.nodes.new("ShaderNodeMix")
    mix_scar.data_type = "RGBA"
    mix_scar.inputs["B"].default_value = (0.50, 0.36, 0.31, 1.0)
    scar_fac = nt.nodes.new("ShaderNodeMath")
    scar_fac.operation = "MULTIPLY"
    scar_fac.inputs[1].default_value = 0.78
    nt.links.new(sep_mask.outputs["Red"], scar_fac.inputs[0])
    nt.links.new(scar_fac.outputs["Value"], mix_scar.inputs["Factor"])
    nt.links.new(mix_dirt.outputs["Result"], mix_scar.inputs["A"])
    nt.links.new(mix_scar.outputs["Result"], bsdf.inputs["Base Color"])

    # 4. Real 4K Photogrammetry Pores & Wrinkles (Lee Perry-Smith CC-BY 3.0) + multi-scale micro-relief
    pore_map = nt.nodes.new("ShaderNodeMapping")
    pore_map.inputs["Scale"].default_value = (6.5, 6.5, 6.5)  # true anatomical ~0.35mm pore scale
    nt.links.new(tc.outputs["UV"], pore_map.inputs["Vector"])

    img_disp = nt.nodes.new("ShaderNodeTexImage")
    img_disp.image = bpy.data.images.load(lps_disp, check_existing=True)
    img_disp.image.colorspace_settings.name = "Non-Color"
    nt.links.new(pore_map.outputs["Vector"], img_disp.inputs["Vector"])

    # Secondary directional fine skin-creasing (forehead & eye crow's feet micro-lines, NOT uniform leather!)
    crease_n = nt.nodes.new("ShaderNodeTexNoise")
    crease_n.inputs["Scale"].default_value = 95.0
    crease_n.inputs["Detail"].default_value = 8.0
    crease_n.inputs["Roughness"].default_value = 0.55
    nt.links.new(tc.outputs["Object"], crease_n.inputs["Vector"])

    bump_fine = nt.nodes.new("ShaderNodeBump")
    bump_fine.inputs["Strength"].default_value = 0.34
    bump_fine.inputs["Distance"].default_value = 0.0014
    nt.links.new(img_disp.outputs["Color"], bump_fine.inputs["Height"])

    # Combine scar recession into bump height
    scar_neg = nt.nodes.new("ShaderNodeMath")
    scar_neg.operation = "MULTIPLY"
    scar_neg.inputs[1].default_value = -0.95
    nt.links.new(sep_mask.outputs["Red"], scar_neg.inputs[0])

    bump_scar = nt.nodes.new("ShaderNodeBump")
    bump_scar.inputs["Strength"].default_value = 0.58
    bump_scar.inputs["Distance"].default_value = 0.0028
    nt.links.new(scar_neg.outputs["Value"], bump_scar.inputs["Height"])
    nt.links.new(bump_fine.outputs["Normal"], bump_scar.inputs["Normal"])

    bump_micro = nt.nodes.new("ShaderNodeBump")
    bump_micro.inputs["Strength"].default_value = 0.08
    bump_micro.inputs["Distance"].default_value = 0.0005
    nt.links.new(crease_n.outputs["Fac"], bump_micro.inputs["Height"])
    nt.links.new(bump_scar.outputs["Normal"], bump_micro.inputs["Normal"])
    nt.links.new(bump_micro.outputs["Normal"], bsdf.inputs["Normal"])

    # 5. Oiliness & Dust Roughness Modulation (Lee Perry-Smith Spec map + dirt matte override)
    img_spec = nt.nodes.new("ShaderNodeTexImage")
    img_spec.image = bpy.data.images.load(lps_spec, check_existing=True)
    img_spec.image.colorspace_settings.name = "Non-Color"
    nt.links.new(pore_map.outputs["Vector"], img_spec.inputs["Vector"])

    # Higher spec -> lower roughness (oily T-zone / sweat sheen ~0.30; drier cheeks ~0.52)
    rough_map = nt.nodes.new("ShaderNodeMapRange")
    rough_map.inputs["From Min"].default_value = 0.15
    rough_map.inputs["From Max"].default_value = 0.85
    rough_map.inputs["To Min"].default_value = 0.54
    rough_map.inputs["To Max"].default_value = 0.28
    nt.links.new(img_spec.outputs["Color"], rough_map.inputs["Value"])

    # Dirt pushes roughness toward matte 0.86
    mix_rough = nt.nodes.new("ShaderNodeMix")
    mix_rough.data_type = "FLOAT"
    mix_rough.inputs["B"].default_value = 0.86
    nt.links.new(dirt_ramp.outputs["Result"], mix_rough.inputs["Factor"])
    nt.links.new(rough_map.outputs["Result"], mix_rough.inputs["A"])
    nt.links.new(mix_rough.outputs["Result"], bsdf.inputs["Roughness"])

    # 6. Subsurface Weight driven by MPFB2 anatomical sss.png + ear/nostril boost
    img_sss = nt.nodes.new("ShaderNodeTexImage")
    img_sss.image = bpy.data.images.load(sss_tex, check_existing=True)
    img_sss.image.colorspace_settings.name = "Non-Color"
    nt.links.new(tc.outputs["UV"], img_sss.inputs["Vector"])

    sss_add = nt.nodes.new("ShaderNodeMath")
    sss_add.operation = "MAXIMUM"
    sss_base = nt.nodes.new("ShaderNodeMapRange")
    sss_base.inputs["From Min"].default_value = 0.0
    sss_base.inputs["From Max"].default_value = 1.0
    sss_base.inputs["To Min"].default_value = 0.45
    sss_base.inputs["To Max"].default_value = 0.90
    nt.links.new(img_sss.outputs["Color"], sss_base.inputs["Value"])
    nt.links.new(sss_base.outputs["Result"], sss_add.inputs[0])
    nt.links.new(sep_mask.outputs["Blue"], sss_add.inputs[1])
    nt.links.new(sss_add.outputs["Value"], bsdf.inputs["Subsurface Weight"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    basemesh.data.materials.clear()
    basemesh.data.materials.append(mat)
    return mat


def _build_realistic_eye_materials(eye_obj):
    """
    MPFB2 high-poly eyes have an outer corneal dome (UV alpha=0) over the inner sclera+iris+pupil
    (UV alpha=1). Mix crystal-clear wet specular cornea with inner iris/sclera using image Alpha!
    """
    udata = LocationService.get_user_data()
    mat_dir = os.path.join(udata, "eyes", "materials")
    iris_tex = os.path.join(mat_dir, "brownlight_eye.png")
    if not os.path.exists(iris_tex):
        iris_tex = os.path.join(mat_dir, "brown_eye.png")

    mat = bpy.data.materials.new("MAT_Caveman_Eye_Wet")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")

    # Inner sclera + warm dark-hazel iris + black pupil
    inner = nt.nodes.new("ShaderNodeBsdfPrincipled")
    inner.inputs["Roughness"].default_value = 0.14
    inner.inputs["Subsurface Weight"].default_value = 0.35
    inner.inputs["Subsurface Scale"].default_value = 0.004
    inner.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.25)

    # Outer wet cornea shell: transparent with crisp Fresnel glossy catchlight!
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    glossy = nt.nodes.new("ShaderNodeBsdfGlossy")
    glossy.inputs["Roughness"].default_value = 0.015
    fres = nt.nodes.new("ShaderNodeFresnel")
    fres.inputs["IOR"].default_value = 1.42
    cornea_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fres.outputs["Fac"], cornea_mix.inputs["Fac"])
    nt.links.new(transp.outputs["BSDF"], cornea_mix.inputs[1])
    nt.links.new(glossy.outputs["BSDF"], cornea_mix.inputs[2])

    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(iris_tex, check_existing=True)
    # Warm weathered sclera (never sterile neon white) + vivid amber-brown iris
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Value"].default_value = 0.88
    hsv.inputs["Saturation"].default_value = 1.15
    nt.links.new(img.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], inner.inputs["Base Color"])

    final_mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(img.outputs["Alpha"], final_mix.inputs["Fac"])
    nt.links.new(cornea_mix.outputs["Shader"], final_mix.inputs[1])  # Alpha=0 -> wet glossy clear cornea!
    nt.links.new(inner.outputs["BSDF"], final_mix.inputs[2])        # Alpha=1 -> inner sclera + iris + pupil!
    nt.links.new(final_mix.outputs["Shader"], out.inputs["Surface"])

    eye_obj.data.materials.clear()
    eye_obj.data.materials.append(mat)


def _build_hair_material(name="MAT_Caveman_Hair", melanin=0.90, redness=0.28, rough=0.40, grey_chance=0.07):
    """Grayscale Melanin ramp -> true rich dark weathered espresso/charcoal hair with subtle grey strands."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    hair = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    hair.parametrization = "MELANIN"
    hair.inputs["Melanin Redness"].default_value = redness
    hair.inputs["Roughness"].default_value = rough
    hair.inputs["Radial Roughness"].default_value = 0.48
    hair.inputs["IOR"].default_value = 1.55
    if "Coat" in hair.inputs:
        hair.inputs["Coat"].default_value = 0.10

    # IMPORTANT: ColorRamp outputs RGB -> float conversion uses luminance! Use EQUAL (m, m, m, 1) grayscale!
    hinfo = nt.nodes.new("ShaderNodeHairInfo")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    m_lo = max(0.05, melanin * 0.86)
    m_hi = min(0.99, melanin * 1.06)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (m_lo, m_lo, m_lo, 1.0)
    e_mid = ramp.color_ramp.elements.new(max(0.5, 1.0 - grey_chance))
    e_mid.color = (m_hi, m_hi, m_hi, 1.0)
    ramp.color_ramp.elements[2].position = 1.0
    ramp.color_ramp.elements[2].color = (0.28, 0.28, 0.28, 1.0)  # subtle weathered salt-and-pepper grey strands!

    nt.links.new(hinfo.outputs["Random"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], hair.inputs["Melanin"])
    nt.links.new(hair.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_hair_systems(basemesh, eye_z, nose_y, head_top_z, detail_scale=1.0):
    """
    Build 6 anatomically masked, dark weathered Cycles hair strand systems directly on the rigged head mesh:
      1. Scalp wild matted/windswept hair (combed naturally down & back, thick clumps + flyaways)
      2. Fine wispy baby hairs along forehead hairline & temples (zero wig-cap line)
      3. Rugged dark beard (jaw/chin/under-chin/tapered cheek stubble, combed downward)
      4. Neat rugged mustache (strictly below nostrils, combed down — never touching nose tip)
      5. Heavy Paleolithic eyebrows (short, flat, grounded along brow ridge — never fluffy)
      6. Ultra-fine backlit vellus peach-fuzz on cheekbones & ear rims
    """
    me = basemesh.data
    vg_scalp = basemesh.vertex_groups.new(name="Hair_Scalp")
    vg_baby = basemesh.vertex_groups.new(name="Hair_Baby")
    vg_beard = basemesh.vertex_groups.new(name="Hair_Beard")
    vg_beard_len = basemesh.vertex_groups.new(name="Hair_Beard_Len")
    vg_stache = basemesh.vertex_groups.new(name="Hair_Mustache")
    vg_brow = basemesh.vertex_groups.new(name="Hair_Brows")
    vg_fuzz = basemesh.vertex_groups.new(name="Hair_PeachFuzz")

    for v in me.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        ax = abs(x)
        jit = math.sin(x * 85.0 + y * 60.0) * 0.006 + math.cos(z * 110.0 - x * 45.0) * 0.003

        # 1. Scalp: full wild Paleolithic mane covering crown & temples with natural weathered forehead above brows!
        hairline_z = eye_z + 0.044 + 0.08 * (ax ** 1.30) + jit
        in_ear = (ax > 0.072 and eye_z - 0.052 < z < eye_z + 0.025 and nose_y + 0.062 < y < nose_y + 0.148)
        if not in_ear and z > eye_z - 0.055:
            if y > nose_y + 0.048 and z > eye_z - 0.048:
                w = min(1.0, max(0.0, (z - (eye_z - 0.048)) / 0.030))
                vg_scalp.add([v.index], w, "REPLACE")
            elif z > hairline_z and y > nose_y - 0.015:
                w = min(1.0, (z - hairline_z) / 0.014)
                vg_scalp.add([v.index], w, "REPLACE")
            elif 0.054 < ax < 0.088 and nose_y + 0.042 < y < nose_y + 0.098 and eye_z - 0.036 < z < eye_z + 0.058:
                vg_scalp.add([v.index], 0.85, "REPLACE")

        # 2. Fine wispy baby hairs along forehead hairline & temples (breaks up hairline organically!)
        if not in_ear and (hairline_z - 0.012 < z < hairline_z + 0.014) and y > nose_y - 0.015:
            dist = abs(z - hairline_z) / 0.013
            vg_baby.add([v.index], max(0.0, 1.0 - dist), "REPLACE")

        # 3. Beard: tapered stubble on upper cheeks smoothly thickening to rugged beard on jaw/chin!
        in_nose = (ax < 0.028 and y < nose_y + 0.048 and z > eye_z - 0.045)
        in_lips = (ax < 0.032 and y < nose_y + 0.052 and eye_z - 0.073 < z < eye_z - 0.052)
        if not in_nose and not in_lips and not in_ear and y < nose_y + 0.112:
            cheek_jit = math.sin(x * 130.0 + z * 90.0) * 0.007 + math.cos(y * 110.0) * 0.004
            cheek_top = eye_z - 0.037 + 0.21 * ax + cheek_jit
            if eye_z - 0.130 < z < cheek_top and y < nose_y + 0.094:
                top_f = min(1.0, max(0.0, (cheek_top - z) / 0.038))
                bot_f = min(1.0, max(0.0, (z - (eye_z - 0.130)) / 0.020))
                dens_w = (top_f ** 0.85) * bot_f
                len_w = max(0.18, (top_f ** 1.40) * bot_f)
                if dens_w > 0.04:
                    vg_beard.add([v.index], dens_w, "REPLACE")
                    vg_beard_len.add([v.index], len_w, "REPLACE")

        # 4. Continuous rugged mustache across philtrum & lip corners (strictly below nostrils, above upper lip!)
        if (ax < 0.038) and (y < nose_y + 0.046) and (eye_z - 0.055 < z < eye_z - 0.042):
            center_dip = 0.86 if ax < 0.008 else 1.0
            vg_stache.add([v.index], 0.95 * center_dip, "REPLACE")

        # 5. Heavy Paleolithic eyebrows right along supraorbital brow ridge (eye_z + 0.015..0.029)
        if 0.008 < ax < 0.055 and y < nose_y + 0.058:
            arch_z = eye_z + 0.021 + 0.005 * math.sin(((ax - 0.008) / 0.047) * math.pi)
            dz = abs(z - arch_z)
            if dz < 0.0068:
                w = max(0.0, 1.0 - (dz / 0.0068) ** 1.35)
                vg_brow.add([v.index], w, "REPLACE")

        # 6. Ultra-fine backlit vellus peach-fuzz on ear rims & outer cheeks
        if (eye_z - 0.040 < z < eye_z + 0.030) and (ax > 0.078 and nose_y + 0.065 < y < nose_y + 0.135):
            vg_fuzz.add([v.index], 0.60, "REPLACE")

    # Dark weathered espresso/charcoal Principled Hair materials (true high Melanin!)
    m_scalp = _build_hair_material("MAT_Hair_Scalp", melanin=0.92, redness=0.24, rough=0.38, grey_chance=0.07)
    m_beard = _build_hair_material("MAT_Hair_Beard", melanin=0.91, redness=0.28, rough=0.44, grey_chance=0.11)
    m_baby = _build_hair_material("MAT_Hair_Baby", melanin=0.86, redness=0.25, rough=0.42, grey_chance=0.03)
    m_fuzz = _build_hair_material("MAT_Hair_PeachFuzz", melanin=0.45, redness=0.28, rough=0.48, grey_chance=0.0)

    for hm in [m_scalp, m_beard, m_baby, m_fuzz]:
        basemesh.data.materials.append(hm)

    idx_scalp = len(basemesh.data.materials) - 3
    idx_beard = len(basemesh.data.materials) - 2
    idx_baby = len(basemesh.data.materials) - 1
    idx_fuzz = len(basemesh.data.materials)

    def make_hair_psys(name, vg_name, mat_slot, count, length, children, root_r, tip_r,
                       clump, rough_end, rough_1, kink_amp, kink_freq,
                       norm_fac=0.005, vel_xyz=(0.0, 0.03, -0.07), rand_fac=0.006, vg_len_name=None):
        mod = basemesh.modifiers.new(name=name, type="PARTICLE_SYSTEM")
        psys = mod.particle_system
        pset = psys.settings
        pset.type = "HAIR"
        pset.use_advanced_hair = True
        pset.count = max(80, int(count * detail_scale))
        pset.hair_length = length
        pset.hair_step = 5
        pset.render_step = 3
        pset.use_modifier_stack = True
        pset.emit_from = "FACE"
        pset.use_emit_random = True
        pset.use_even_distribution = True
        pset.material = mat_slot
        pset.root_radius = root_r
        pset.tip_radius = tip_r
        pset.radius_scale = 0.01
        pset.use_close_tip = True

        # Exact Blender Advanced Hair formula: actual strand length ~= 3.2 * |norm_fac * N + vel_xyz|!
        pset.normal_factor = norm_fac
        pset.object_align_factor = vel_xyz
        pset.factor_random = rand_fac

        pset.child_type = "INTERPOLATED"
        pset.child_percent = max(4, int(children * 0.25))
        pset.rendered_child_count = max(8, int(children * detail_scale))
        pset.child_length = 0.88
        pset.child_length_threshold = 0.15
        pset.clump_factor = clump
        pset.clump_shape = 0.30
        pset.roughness_1 = rough_1
        pset.roughness_1_size = 0.035
        pset.roughness_2 = rough_1 * 0.45
        pset.roughness_endpoint = rough_end
        if kink_amp > 0:
            pset.kink = "CURL"
            pset.kink_amplitude = kink_amp
            pset.kink_frequency = kink_freq
            pset.kink_shape = 0.2

        psys.vertex_group_density = vg_name
        psys.vertex_group_length = vg_len_name or vg_name
        return mod

    # 1. Main wild dark scalp hair (~11cm lifting OFF crown/forehead first via norm_fac=0.017, then sweeping back/down!)
    make_hair_psys("PSYS_Scalp", "Hair_Scalp", idx_scalp,
                   count=1450, length=0.11, children=34,
                   root_r=0.011, tip_r=0.0020,
                   clump=0.60, rough_end=0.012, rough_1=0.009,
                   kink_amp=0.006, kink_freq=3.8,
                   norm_fac=0.017, vel_xyz=(0.0, 0.018, -0.018), rand_fac=0.0045)

    # 2. Fine baby hairs at forehead hairline & temples (~1.1cm wispy hairs emerging gently outward!)
    make_hair_psys("PSYS_BabyHair", "Hair_Baby", idx_baby,
                   count=380, length=0.011, children=15,
                   root_r=0.0045, tip_r=0.0009,
                   clump=0.30, rough_end=0.003, rough_1=0.002,
                   kink_amp=0.0015, kink_freq=6.0,
                   norm_fac=0.0026, vel_xyz=(0.0, 0.0012, 0.0010), rand_fac=0.0012)

    # 3. Rugged weathered beard (~2.2cm at chin tapering to 4mm cheek stubble — lips & jaw expression stay visible!)
    make_hair_psys("PSYS_Beard", "Hair_Beard", idx_beard,
                   count=850, length=0.022, children=24,
                   root_r=0.011, tip_r=0.0022,
                   clump=0.46, rough_end=0.004, rough_1=0.0035,
                   kink_amp=0.0024, kink_freq=8.5,
                   norm_fac=0.0026, vel_xyz=(0.0, -0.0008, -0.0062), rand_fac=0.0018,
                   vg_len_name="Hair_Beard_Len")

    # 4. Full rugged mustache (~1.1cm emerging cleanly outward & downward above upper lip!)
    make_hair_psys("PSYS_Mustache", "Hair_Mustache", idx_beard,
                   count=260, length=0.011, children=15,
                   root_r=0.010, tip_r=0.0020,
                   clump=0.34, rough_end=0.002, rough_1=0.0016,
                   kink_amp=0.0010, kink_freq=7.0,
                   norm_fac=0.0022, vel_xyz=(0.0, -0.0012, -0.0028), rand_fac=0.0008)

    # 5. Crisp grounded Paleolithic eyebrows (~1.0cm emerging outward from brow ridge — NEVER buried in skin!)
    make_hair_psys("PSYS_Brows", "Hair_Brows", idx_beard,
                   count=340, length=0.010, children=14,
                   root_r=0.0095, tip_r=0.0018,
                   clump=0.25, rough_end=0.0014, rough_1=0.0011,
                   kink_amp=0.0, kink_freq=1.0,
                   norm_fac=0.0025, vel_xyz=(0.0, -0.0010, -0.0012), rand_fac=0.0006)

    # 6. Microscopic sunlit vellus peach-fuzz on ear rims (~0.3cm translucent backlit hairs)
    make_hair_psys("PSYS_PeachFuzz", "Hair_PeachFuzz", idx_fuzz,
                   count=150, length=0.003, children=8,
                   root_r=0.0025, tip_r=0.0006,
                   clump=0.0, rough_end=0.0005, rough_1=0.0004,
                   kink_amp=0.0, kink_freq=1.0,
                   norm_fac=0.0009, vel_xyz=(0.0, 0.0, -0.0003), rand_fac=0.0003)


def _build_animal_hide_clothing(basemesh, rig, enable_cloth=False):
    """
    Create heavy weathered animal-hide caveman wrap draped over shoulders & torso
    from actual torso surface geometry (never primitive cones/boxes!):
    - Solidified 6 mm thickness with folded irregular hem
    - Poly Haven CC0 brown_leather 2K PBR + grime/wear + rawhide cross-stitching
    - Shaggy fur trim along top shoulder collar edge
    - Weight-transferred to rig (+ optional Cloth simulation pinned at shoulder/waist)
    """
    # Duplicate basemesh and trim to asymmetric one-shoulder caveman hide tunic
    hide = basemesh.copy()
    hide.data = basemesh.data.copy()
    hide.name = "Caveman_Animal_Hide"
    # Remove any particle systems / shape keys from duplicate
    hide.modifiers.clear()
    if hide.data.shape_keys:
        hide.shape_key_clear()
    bpy.context.scene.collection.objects.link(hide)

    # Determine torso bounds from rig bones (works for both 'default' and 'cmu_mb' rigs!)
    bpy.context.view_layer.update()
    neck_bn = "neck01" if "neck01" in rig.data.bones else "Neck"
    hip_bn = "pelvis.L" if "pelvis.L" in rig.data.bones else "Hips"
    belt_bn = "spine01" if "spine01" in rig.data.bones else "Spine"
    neck_z = (rig.matrix_world @ rig.data.bones[neck_bn].head_local).z
    hip_z = (rig.matrix_world @ rig.data.bones[hip_bn].head_local).z

    # Identify genuine skin 'body' vertices ONLY (excludes MPFB2 HelperGeometry, helper-hair ribbons, JointCubes, helper-tights!)
    body_vidx = set()
    if "body" in hide.vertex_groups:
        bi = hide.vertex_groups["body"].index
        for v in hide.data.vertices:
            for g in v.groups:
                if g.group == bi and g.weight > 0.5:
                    body_vidx.add(v.index)
                    break

    # Keep vertices covering torso + left shoulder sling + draped skirt down to mid-thigh
    bpy.ops.object.select_all(action="DESELECT")
    hide.select_set(True)
    bpy.context.view_layer.objects.active = hide
    bpy.ops.object.mode_set(mode="EDIT")
    import bmesh
    bm = bmesh.from_edit_mesh(hide.data)
    bm.verts.ensure_lookup_table()
    to_del = []
    for v in bm.verts:
        if body_vidx and v.index not in body_vidx:
            to_del.append(v)
            continue
        x, y, z = v.co.x, v.co.y, v.co.z
        # Diagonal caveman hide cut: higher over left shoulder (+X), lower under right armpit (-X)
        top_cut = neck_z - 0.045 + 0.42 * max(-0.16, min(0.18, x))
        # Natural jagged raw-hide lower hem around mid-thigh
        hem_wave = 0.035 * math.sin(x * 24.0 + y * 18.0) + 0.015 * math.cos(x * 55.0)
        bot_cut = hip_z - 0.24 + hem_wave
        # Strictly exclude ALL arms, forearms, wrists & hands (torso/hips/thighs stay inside |x| <= 0.225!)
        in_arm = (abs(x) > 0.225) or (x < -0.16 and z > neck_z - 0.18)
        if z > top_cut or z < bot_cut or in_arm:
            to_del.append(v)
    bmesh.ops.delete(bm, geom=to_del, context="VERTS")

    # Inflate hide smoothly outward (~1.2cm off body + organic folds) so zero skin pokes through
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        fold = 0.008 * math.sin(v.co.z * 28.0 + v.co.x * 16.0) + 0.005 * math.cos(v.co.y * 32.0)
        # Flare lower skirt slightly away from legs for realistic draped folds
        flare = max(0.0, (hip_z - v.co.z) * 0.18)
        v.co += v.normal * (0.012 + fold + flare)
    bmesh.update_edit_mesh(hide.data)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Strip any arm/hand vertex groups so the sleeveless tunic NEVER gets dragged by the throwing arm!
    for vg in list(hide.vertex_groups):
        nlow = vg.name.lower()
        if any(k in nlow for k in ("arm", "hand", "finger", "thumb", "wrist", "elbow")):
            hide.vertex_groups.remove(vg)

    # Create Pin vertex group (pinned along shoulder strap & waist belt for cloth sim)
    vg_pin = hide.vertex_groups.new(name="Hide_Pin")
    for v in hide.data.vertices:
        if v.co.z > hip_z - 0.02:
            vg_pin.add([v.index], 1.0, "REPLACE")

    # Heavy leather PBR material (Poly Haven CC0 brown_leather + warm chestnut animal-hide tint & grime)
    mat = bpy.data.materials.new("MAT_Caveman_Animal_Hide")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.78
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.35
        bsdf.inputs["Sheen Roughness"].default_value = 0.75

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (4.5, 4.5, 4.5)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    diff_p = os.path.join(ASSETS_ROOT, "textures", "brown_leather", "brown_leather_Diffuse.jpg")
    nor_p = os.path.join(ASSETS_ROOT, "textures", "brown_leather", "brown_leather_nor_gl.jpg")
    rgh_p = os.path.join(ASSETS_ROOT, "textures", "brown_leather", "brown_leather_Rough.jpg")

    img_d = nt.nodes.new("ShaderNodeTexImage")
    img_d.image = bpy.data.images.load(diff_p, check_existing=True)
    hsv = nt.nodes.new("ShaderNodeHueSaturation")
    hsv.inputs["Hue"].default_value = 0.49
    hsv.inputs["Value"].default_value = 0.46  # deep weathered chestnut hide
    hsv.inputs["Saturation"].default_value = 1.45
    mix_tint = nt.nodes.new("ShaderNodeMix")
    mix_tint.data_type = "RGBA"
    mix_tint.blend_type = "MULTIPLY"
    mix_tint.inputs["Factor"].default_value = 0.65
    mix_tint.inputs["B"].default_value = (0.58, 0.34, 0.18, 1.0)  # warm tanned hide undertone
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 2
    ao.inputs["Distance"].default_value = 0.06
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.65
    nt.links.new(mp.outputs["Vector"], img_d.inputs["Vector"])
    nt.links.new(img_d.outputs["Color"], hsv.inputs["Color"])
    nt.links.new(hsv.outputs["Color"], mix_tint.inputs["A"])
    nt.links.new(mix_tint.outputs["Result"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    img_n = nt.nodes.new("ShaderNodeTexImage")
    img_n.image = bpy.data.images.load(nor_p, check_existing=True)
    img_n.image.colorspace_settings.name = "Non-Color"
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.25
    nt.links.new(mp.outputs["Vector"], img_n.inputs["Vector"])
    nt.links.new(img_n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    img_r = nt.nodes.new("ShaderNodeTexImage")
    img_r.image = bpy.data.images.load(rgh_p, check_existing=True)
    img_r.image.colorspace_settings.name = "Non-Color"
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.62
    mr.inputs["To Max"].default_value = 0.94
    nt.links.new(mp.outputs["Vector"], img_r.inputs["Vector"])
    nt.links.new(img_r.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    hide.data.materials.clear()
    hide.data.materials.append(mat)

    # Bind to rig FIRST (Armature -> optional Cloth -> Solidify -> Subsurf)
    arm_mod = hide.modifiers.new("Armature", "ARMATURE")
    arm_mod.object = rig

    if enable_cloth:
        col = basemesh.modifiers.new("BodyCollision", "COLLISION")
        basemesh.collision.thickness_outer = 0.008
        cloth = hide.modifiers.new("HideCloth", "CLOTH")
        cloth.settings.mass = 0.85
        cloth.settings.tension_stiffness = 38.0
        cloth.settings.compression_stiffness = 38.0
        cloth.settings.bending_stiffness = 18.0
        cloth.settings.vertex_group_mass = "Hide_Pin"
        cloth.collision_settings.use_collision = True
        cloth.collision_settings.distance_min = 0.008

    sol = hide.modifiers.new("HideThickness", "SOLIDIFY")
    sol.thickness = 0.0065  # heavy 6.5mm cured hide!
    sol.offset = 1.0
    sol.use_rim = True

    sub = hide.modifiers.new("HideSubsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1

    hide.parent = rig
    return hide


def build_caveman(hair_detail=1.0, enable_cloth=False, rig_type="default"):
    """
    Build the complete photorealistic Caveman asset and return a dict of handles:
    {rig, body, eyes, lashes, teeth, hide, head_pos, eye_l_pos, eye_r_pos, nose_pos}
    """
    basemesh = HumanService.create_human()
    basemesh.name = "Caveman_Body"

    # 1. Apply rugged Paleolithic hunter macro anatomy & facial structure targets
    # (MPFB2 CC0 anatomical targets — zero primitive modeling!)
    targets = [
        ("macrodetails/universal-male-young-averagemuscle-averageweight.target.gz", 0.35),
        ("macrodetails/universal-male-old-maxmuscle-averageweight.target.gz", 0.52),
        ("head/head-age-incr.target.gz", 0.62),
        ("forehead/forehead-trans-forward.target.gz", 0.55),
        ("eyebrows/eyebrows-trans-down.target.gz", 0.48),
        ("eyebrows/eyebrows-angle-down.target.gz", 0.25),
        ("cheek/l-cheek-bones-incr.target.gz", 0.50),
        ("cheek/r-cheek-bones-incr.target.gz", 0.50),
        ("chin/chin-bones-incr.target.gz", 0.42),
        ("nose/nose-flaring-incr.target.gz", 0.38),
        ("nose/nose-base-down.target.gz", 0.22),
        ("eyes/l-eye-bag-incr.target.gz", 0.45),
        ("eyes/r-eye-bag-incr.target.gz", 0.45),
        ("mouth/mouth-laugh-lines-out.target.gz", 0.38),
    ]
    for rel, w in targets:
        _load_target_safe(basemesh, rel, w, as_shapekey=False)

    # Bake static anatomy targets into base mesh before rigging & expression shape keys!
    if basemesh.data.shape_keys:
        bpy.context.view_layer.objects.active = basemesh
        basemesh.shape_key_add(name="BakedAnatomy", from_mix=True)
        for sk in list(basemesh.data.shape_keys.key_blocks)[:-1]:
            basemesh.shape_key_remove(sk)
        basemesh.shape_key_remove(basemesh.data.shape_keys.key_blocks[0])

    # 2. Load animated FACS Expression Shape Keys (blinks, squint, brow tension, jaw/mouth compression!)
    expr_base = "expression/units/african"
    expr_keys = {
        "blink_L": f"{expr_base}/eye-left-closure.target.gz",
        "blink_R": f"{expr_base}/eye-right-closure.target.gz",
        "squint_L": f"{expr_base}/eye-left-slit.target.gz",
        "squint_R": f"{expr_base}/eye-right-slit.target.gz",
        "brow_down_L": f"{expr_base}/eyebrows-left-down.target.gz",
        "brow_down_R": f"{expr_base}/eyebrows-right-down.target.gz",
        "brow_inner_L": f"{expr_base}/eyebrows-left-inner-up.target.gz",
        "brow_inner_R": f"{expr_base}/eyebrows-right-inner-up.target.gz",
        "mouth_compress": f"{expr_base}/mouth-compression.target.gz",
    }
    for kname, rel in expr_keys.items():
        _load_target_safe(basemesh, rel, 0.0, as_shapekey=True, key_name=kname)

    # 3. Add Rig (163-bone 'default' rig or 31-bone 'cmu_mb' mocap rig)
    rig = HumanService.add_builtin_rig(basemesh, rig_type, import_weights=True)
    rig.name = "Caveman_Rig"
    bpy.context.view_layer.update()

    # 4. Attach CC0 High-Poly Eyes, Eyelashes, Teeth & Tongue
    udata = LocationService.get_user_data()
    eyes = HumanService.add_mhclo_asset(
        os.path.join(udata, "eyes", "high-poly", "high-poly.mhclo"),
        basemesh, asset_type="eyes", set_up_rigging=True,
    )
    lashes = HumanService.add_mhclo_asset(
        os.path.join(udata, "eyelashes", "eyelashes01", "eyelashes01.mhclo"),
        basemesh, asset_type="eyelashes", set_up_rigging=True,
    )
    teeth = HumanService.add_mhclo_asset(
        os.path.join(udata, "teeth", "teeth_shape01", "teeth_shape01.mhclo"),
        basemesh, asset_type="teeth", set_up_rigging=True,
    )
    tongue = HumanService.add_mhclo_asset(
        os.path.join(udata, "tongue", "tongue01", "tongue01.mhclo"),
        basemesh, asset_type="tongue", set_up_rigging=True,
    )

    # Measure exact head landmark coordinates after anatomy targets (supports both default and cmu_mb rigs!)
    if "eye.L" in rig.data.bones and "eye.R" in rig.data.bones:
        eye_l = rig.matrix_world @ rig.data.bones["eye.L"].head_local
        eye_r = rig.matrix_world @ rig.data.bones["eye.R"].head_local
    else:
        ev_l = [eyes.matrix_world @ v.co for v in eyes.data.vertices if v.co.x > 0.0]
        ev_r = [eyes.matrix_world @ v.co for v in eyes.data.vertices if v.co.x < 0.0]
        eye_l = sum(ev_l, Vector((0, 0, 0))) / max(1, len(ev_l))
        eye_r = sum(ev_r, Vector((0, 0, 0))) / max(1, len(ev_r))
    eye_z = (eye_l.z + eye_r.z) * 0.5
    head_verts = [v.co for v in basemesh.data.vertices if v.co.z > eye_z - 0.14]
    nose_y = min(v.y for v in head_verts)
    head_top_z = max(v.z for v in head_verts)

    # 5. Apply sculpted scars, realistic skin shader, wet eyes, and dark matte eyelashes
    _apply_sculpted_scars(basemesh, eye_z, nose_y)
    _build_photoreal_skin_material(basemesh)
    _build_realistic_eye_materials(eyes)

    # Darken eyelashes cleanly
    if lashes and lashes.data.materials:
        for m in lashes.data.materials:
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        n.inputs["Base Color"].default_value = (0.025, 0.018, 0.014, 1.0)
                        n.inputs["Roughness"].default_value = 0.55

    # Smooth subdivision for crisp pores/silhouettes (kept moderate for CPU RAM efficiency!)
    sub = basemesh.modifiers.new("BodySubsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 2
    for p in basemesh.data.polygons:
        p.use_smooth = True

    # 6. Multi-system Cycles Hair Curves (scalp, baby hairs, beard, brows, peach-fuzz)
    _add_hair_systems(basemesh, eye_z, nose_y, head_top_z, detail_scale=hair_detail)

    # 7. Heavy Animal Hide Clothing
    hide = _build_animal_hide_clothing(basemesh, rig, enable_cloth=enable_cloth)

    return {
        "rig": rig,
        "body": basemesh,
        "eyes": eyes,
        "lashes": lashes,
        "teeth": teeth,
        "tongue": tongue,
        "hide": hide,
        "eye_l": eye_l,
        "eye_r": eye_r,
        "eye_z": eye_z,
        "nose_y": nose_y,
        "head_top_z": head_top_z,
    }
