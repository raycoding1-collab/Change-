#!/usr/bin/env python3
"""
EVOLUTION — Step 2 Proof 4: Transition T5 — Macro Bullet -> Propeller Fighter
60 frames = 2.5s @ 24 fps, 1920x804 native CinemaScope, 100mm -> 28mm continuous zoom,
Cycles CPU AgX, 180-deg shutter motion blur.

Zero cross-fades. Zero superimposed worlds. One continuous 3D space:
- f01..f20: Extreme macro rifled brass/copper bullet slicing through falling raindrops
  past rainy industrial brick viaduct, steam locomotive, smokestacks, telegraph wires
  and glowing first tungsten bulbs, racing straight into a towering locomotive steam wall.
- f21..f38: Inside the turbulent backlit steam bank, parts mechanically turn into parts:
  the brass/copper bullet jacket splits along longitudinal seams and hinges/peels outward
  into riveted aluminum main wings & tailplane; nose cone splits into 3 spinning propeller
  blades; dorsal seam reveals framed glass canopy. Nothing inflates like a balloon!
- f39..f60: Fully formed WWII inline-engine propeller fighter bursts upward out of bright
  sunlit cumulus clouds into azure sky past an early biplane and colossal silver airship.
"""

import argparse
import math
import os
import random
import sys
import time
import resource
import bpy
from mathutils import Vector, Euler

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.shots.film_common import configure_cycles_film, setup_compositor_film as setup_compositor_film_grain

ASSETS_ROOT = os.path.join(REPO_ROOT, "assets", "downloads")


def _smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def make_weathered_metal_mat(name, col_a, col_b, metal=0.92, rough_min=0.16, rough_max=0.42, morph_mix_frames=None):
    """Physically scratched, rifled/riveted metal with optional smooth brass->riveted aluminum surface shift."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = metal

    tc = nt.nodes.new("ShaderNodeTexCoord")
    # Fine anisotropic rifling scratches + panel grime
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 32.0
    wave.inputs["Distortion"].default_value = 1.4
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 18.0
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

    # Color transition from warm burnished copper-brass (bullet) -> weathered olive-silver aluminum (fighter)
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs["A"].default_value = col_a
    mix_c.inputs["B"].default_value = col_b
    mix_c.inputs["Factor"].default_value = 0.0
    if morph_mix_frames is not None:
        f0, f1 = morph_mix_frames
        mix_c.inputs["Factor"].default_value = 0.0
        mix_c.inputs["Factor"].keyframe_insert("default_value", frame=f0)
        mix_c.inputs["Factor"].default_value = 1.0
        mix_c.inputs["Factor"].keyframe_insert("default_value", frame=f1)

    # Subtle grime/wear darkening
    grime = nt.nodes.new("ShaderNodeMix")
    grime.data_type = "RGBA"
    grime.blend_type = "MULTIPLY"
    grime.inputs["Factor"].default_value = 0.25
    nt.links.new(mix_c.outputs["Result"], grime.inputs["A"])
    nt.links.new(noise.outputs["Color"], grime.inputs["B"])
    nt.links.new(grime.outputs["Result"], bsdf.inputs["Base Color"])

    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.25
    mr.inputs["From Max"].default_value = 0.78
    mr.inputs["To Min"].default_value = rough_min
    mr.inputs["To Max"].default_value = rough_max
    nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_lathed_mesh(name, profile_yr, segments=40, groove_y=None):
    """Build a smooth surface of revolution along the +Y axis from [(y, radius), ...] pairs."""
    import bmesh
    bm = bmesh.new()
    rings = []
    for y, r in profile_yr:
        ring = []
        r_eff = max(0.0015, r)
        for s in range(segments):
            ang = (2.0 * math.pi * s) / segments
            # Subtle helical rifling fluting on cylindrical bearing surface
            flute = 0.0
            if groove_y and groove_y[0] <= y <= groove_y[1]:
                flute = 0.006 * math.sin(6.0 * ang + y * 5.0)
            rr = r_eff + flute
            v = bm.verts.new((rr * math.cos(ang), y, rr * math.sin(ang)))
            ring.append(v)
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    # Cap both ends
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _make_airfoil_wing(name, side_sign, span=2.95, root_chord=1.25, tip_chord=0.46, root_thick=0.14, tip_thick=0.045):
    """Build a realistic multi-station tapered elliptical WWII fighter airfoil wing anchored at X=0 root."""
    import bmesh
    bm = bmesh.new()
    stations = 10
    # NACA-like symmetric/cambered 14-point closed cross-section in normalized (u in [0..1] LE->TE, t in [-0.5..0.5])
    sec_u = [0.0, 0.05, 0.15, 0.30, 0.50, 0.72, 0.90, 1.0, 0.90, 0.72, 0.50, 0.30, 0.15, 0.05]
    sec_z = [0.0, 0.36, 0.50, 0.52, 0.42, 0.25, 0.10, 0.0, -0.06, -0.15, -0.24, -0.32, -0.30, -0.20]

    rings = []
    for i in range(stations):
        f = i / float(stations - 1)
        x = side_sign * span * f
        # Elliptical Spitfire/P-51 planform taper
        ell = math.sqrt(max(0.06, 1.0 - (f ** 2.2) * 0.88))
        chord = tip_chord + (root_chord - tip_chord) * ell
        thick = tip_thick + (root_thick - tip_thick) * ell
        sweep_y = -0.22 * f
        dihedral_z = 0.14 * f
        ring = []
        for u, tz in zip(sec_u, sec_z):
            y = sweep_y + (0.35 - u) * chord  # LE at +0.35*chord, TE at -0.65*chord
            z = dihedral_z + tz * thick
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    n_sec = len(sec_u)
    for i in range(stations - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_sec):
            jn = (j + 1) % n_sec
            if side_sign > 0:
                bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
            else:
                bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_transforming_hero(scene, start_f=1, end_f=60):
    """
    Mechanical articulated Hero assembly where a true lathed rifled copper-brass spitzer bullet (+Y nose)
    physically splits along seams inside the locomotive steam wall and unfolds/extends into a sleek
    WWII inline-engine propeller fighter — ZERO backwards cones, ZERO balloon inflation!
    """
    hero_root = bpy.data.objects.new("Hero_BulletToFighter", None)
    scene.collection.objects.link(hero_root)

    mat_brass_to_alu = make_weathered_metal_mat(
        "MAT_BrassToAluminum",
        col_a=(0.86, 0.48, 0.18, 1.0),  # burnished copper-brass bullet jacket
        col_b=(0.34, 0.37, 0.34, 1.0),  # weathered WWII olive-silver riveted fuselage/wings
        metal=0.88, rough_min=0.14, rough_max=0.38,
        morph_mix_frames=(22, 37),
    )
    mat_nose_spinner = make_weathered_metal_mat(
        "MAT_NoseSpinner",
        col_a=(0.90, 0.54, 0.22, 1.0),  # gleaming copper-brass spitzer tip
        col_b=(0.56, 0.14, 0.10, 1.0),  # classic painted WWII fighter red-iron spinner cone!
        metal=0.84, rough_min=0.15, rough_max=0.36,
        morph_mix_frames=(23, 36),
    )
    mat_dark_steel = make_weathered_metal_mat(
        "MAT_PropExhaustSteel",
        col_a=(0.58, 0.32, 0.14, 1.0),
        col_b=(0.08, 0.09, 0.10, 1.0),
        metal=0.92, rough_min=0.22, rough_max=0.46,
        morph_mix_frames=(23, 35),
    )
    mat_canopy = bpy.data.materials.new("MAT_Fighter_Canopy")
    mat_canopy.use_nodes = True
    cbsdf = mat_canopy.node_tree.nodes["Principled BSDF"]
    cbsdf.inputs["Base Color"].default_value = (0.14, 0.24, 0.32, 1.0)
    cbsdf.inputs["Roughness"].default_value = 0.04
    cbsdf.inputs["Transmission Weight"].default_value = 0.78
    cbsdf.inputs["IOR"].default_value = 1.52

    # 1. TRUE LATHED SPITZER BULLET CORE (+Y nose, boat-tail -Y base, engraved cannelure groove & rifling!)
    bullet_profile = [
        (-1.12, 0.24),  # boat-tail base rim
        (-0.88, 0.34),  # rear heel
        (-0.22, 0.34),  # bearing surface aft
        (-0.18, 0.31),  # engraved cannelure crimping groove!
        (-0.10, 0.31),
        (-0.06, 0.34),  # bearing surface fwd
        ( 0.42, 0.34),  # ogive shoulder
        ( 0.72, 0.31),
        ( 1.05, 0.24),
        ( 1.38, 0.14),
        ( 1.62, 0.05),
        ( 1.72, 0.004), # spitzer point (+Y!)
    ]
    bullet_core = _make_lathed_mesh("Hero_SpitzerBullet", bullet_profile, segments=48, groove_y=(-0.82, 0.38))
    bullet_core.data.materials.append(mat_brass_to_alu)
    bullet_core.parent = hero_root

    # 2. Forward Propeller Spinner Cone (+Y pointing, flush inside nose f1..21, sliding forward into spinner f22..37!)
    spinner_profile = [
        (-0.35, 0.31),
        ( 0.00, 0.30),
        ( 0.28, 0.22),
        ( 0.52, 0.11),
        ( 0.68, 0.005),
    ]
    nose_spinner = _make_lathed_mesh("Hero_NoseSpinner", spinner_profile, segments=36)
    nose_spinner.data.materials.append(mat_nose_spinner)
    nose_spinner.parent = hero_root

    # 3. Aft Sleek Tapered Fighter Fuselage (nested inside bullet f1..21, telescoping backward along -Y f22..38!)
    aft_profile = [
        (-2.65, 0.07),  # sleek fighter tail post
        (-1.85, 0.16),
        (-0.95, 0.27),
        ( 0.00, 0.34),
        ( 0.45, 0.33),
    ]
    aft_fuselage = _make_lathed_mesh("Hero_AftFuselage", aft_profile, segments=36)
    aft_fuselage.data.materials.append(mat_brass_to_alu)
    aft_fuselage.parent = hero_root

    # Chin radiator scoop & side exhaust pipes (emerge from bullet flanks f24..37)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0.2, -0.34))
    scoop = bpy.context.active_object; scoop.name = "Hero_ChinScoop"; scoop.scale = (0.16, 0.52, 0.11)
    scoop.data.materials.append(mat_dark_steel); scoop.parent = hero_root

    # 4. Left & Right Sculpted Elliptical Airfoil Wings (nested flush along bullet sides -> swing & unfold 90 deg!)
    wing_piv_l = bpy.data.objects.new("WingPivot_L", None); scene.collection.objects.link(wing_piv_l); wing_piv_l.parent = hero_root
    wing_piv_r = bpy.data.objects.new("WingPivot_R", None); scene.collection.objects.link(wing_piv_r); wing_piv_r.parent = hero_root
    wing_piv_l.location = (-0.26, 0.38, -0.10)
    wing_piv_r.location = ( 0.26, 0.38, -0.10)

    wing_l = _make_airfoil_wing("Hero_Wing_L", -1.0)
    wing_r = _make_airfoil_wing("Hero_Wing_R",  1.0)
    wing_l.data.materials.append(mat_brass_to_alu); wing_l.parent = wing_piv_l
    wing_r.data.materials.append(mat_brass_to_alu); wing_r.parent = wing_piv_r

    # 5. Swept Vertical Tail Fin & Horizontal Stabilizers
    tail_piv_v = bpy.data.objects.new("TailPivot_V", None); scene.collection.objects.link(tail_piv_v); tail_piv_v.parent = hero_root
    fin_v = _make_airfoil_wing("Hero_VerticalFin", 1.0, span=0.95, root_chord=0.88, tip_chord=0.38, root_thick=0.08, tip_thick=0.03)
    fin_v.rotation_euler = (0.0, math.radians(-90.0), 0.0)
    fin_v.data.materials.append(mat_brass_to_alu); fin_v.parent = tail_piv_v

    tail_piv_h = bpy.data.objects.new("TailPivot_H", None); scene.collection.objects.link(tail_piv_h); tail_piv_h.parent = hero_root
    stab_l = _make_airfoil_wing("Hero_Stab_L", -1.0, span=1.18, root_chord=0.58, tip_chord=0.26, root_thick=0.06, tip_thick=0.025)
    stab_r = _make_airfoil_wing("Hero_Stab_R",  1.0, span=1.18, root_chord=0.58, tip_chord=0.26, root_thick=0.06, tip_thick=0.025)
    stab_l.data.materials.append(mat_brass_to_alu); stab_l.parent = tail_piv_h
    stab_r.data.materials.append(mat_brass_to_alu); stab_r.parent = tail_piv_h

    # 6. 3-Blade Twisted Propeller Hub (emerges from nose spinner and spins fast for real 180-deg motion blur!)
    prop_hub = bpy.data.objects.new("PropHub", None); scene.collection.objects.link(prop_hub); prop_hub.parent = hero_root
    for bi in range(3):
        bp = bpy.data.objects.new(f"BladePiv_{bi}", None); scene.collection.objects.link(bp); bp.parent = prop_hub
        bp.rotation_euler = (0.0, math.radians(bi * 120.0), 0.0)
        blade = _make_airfoil_wing(f"PropBlade_{bi}", 1.0, span=1.12, root_chord=0.14, tip_chord=0.09, root_thick=0.035, tip_thick=0.010)
        blade.rotation_euler = (math.radians(22.0), math.radians(-90.0), 0.0)
        blade.data.materials.append(mat_dark_steel)
        blade.parent = bp

    # 7. Framed Bubble Glass Cockpit Canopy + dark steel canopy hoops
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=1.0, location=(0, -0.35, 0.16))
    canopy = bpy.context.active_object; canopy.name = "Hero_Canopy"
    for p in canopy.data.polygons: p.use_smooth = True
    canopy.data.materials.append(mat_canopy); canopy.parent = hero_root

    # Animate continuous flight path (rainy industrial -> steam wall -> climbing cloud burst) + mechanical deployment!
    for f in range(start_f, end_f + 1):
        u = (f - start_f) / float(end_f - start_f)
        m = _smoothstep(20.0, 37.0, float(f))
        m_tail = _smoothstep(22.0, 38.0, float(f))
        m_prop = _smoothstep(23.0, 34.0, float(f))

        # World trajectory: level & screaming fast in rainy city (f1..25), pitching up & banking out of clouds (f26..60)!
        y_pos = u * 78.0
        climb = _smoothstep(25.0, 60.0, float(f))
        z_pos = 0.0 + climb * 18.5
        x_pos = -math.sin(climb * math.pi * 0.65) * 4.0

        # Scale transitions strictly hidden inside peak locomotive steam occlusion (f23..35)
        s_val = 0.16 + _smoothstep(23.0, 35.0, float(f)) * 1.18

        # Bullet rifling spin (f1..21) braking cleanly into dramatic Spitfire banking roll!
        roll_deg = (f * 32.0) * (1.0 - _smoothstep(18.0, 27.0, float(f))) + (-30.0 * _smoothstep(27.0, 56.0, float(f)))
        pitch_deg = 22.0 * _smoothstep(25.0, 50.0, float(f))
        yaw_deg = 12.0 * _smoothstep(29.0, 58.0, float(f))

        hero_root.location = (x_pos, y_pos, z_pos)
        hero_root.rotation_euler = (math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg))
        hero_root.scale = (s_val, s_val, s_val)
        hero_root.keyframe_insert("location", frame=f)
        hero_root.keyframe_insert("rotation_euler", frame=f)
        hero_root.keyframe_insert("scale", frame=f)

        # Bullet core elongates slightly into engine nose cowling; nose spinner slides forward; aft fuselage telescopes back!
        bullet_core.scale = (1.0 + 0.14 * m, 1.0 + 0.35 * m, 1.0 + 0.20 * m)
        bullet_core.keyframe_insert("scale", frame=f)

        nose_spinner.location = (0.0, 0.95 + 1.25 * m, 0.0)
        nose_spinner.scale = (0.65 + 0.45 * m, 0.65 + 0.45 * m, 0.65 + 0.45 * m)
        nose_spinner.keyframe_insert("location", frame=f)
        nose_spinner.keyframe_insert("scale", frame=f)

        aft_fuselage.location = (0.0, 0.15 - 0.85 * m_tail, 0.02 * m_tail)
        aft_fuselage.scale = (0.72 + 0.36 * m_tail, 0.38 + 0.82 * m_tail, 0.72 + 0.44 * m_tail)
        aft_fuselage.keyframe_insert("location", frame=f)
        aft_fuselage.keyframe_insert("scale", frame=f)

        scoop.location = (0.0, 0.30 * m, -0.10 - 0.26 * m)
        scoop.scale = (0.16 * max(0.01, m), 0.56 * max(0.01, m), 0.12 * max(0.01, m))
        scoop.keyframe_insert("location", frame=f)
        scoop.keyframe_insert("scale", frame=f)

        # Brass bullet jacket peels & sweeps mechanically outward 88 deg into elliptical fighter wings!
        wing_piv_l.rotation_euler = (0.0, math.radians((1.0 - m) * 22.0), math.radians((1.0 - m) * 86.0))
        wing_piv_r.rotation_euler = (0.0, math.radians(-(1.0 - m) * 22.0), math.radians(-(1.0 - m) * 86.0))
        w_s = max(0.005, m)
        wing_piv_l.scale = (w_s, max(0.05, m), max(0.15, m))
        wing_piv_r.scale = (w_s, max(0.05, m), max(0.15, m))
        for wp in (wing_piv_l, wing_piv_r):
            wp.keyframe_insert("rotation_euler", frame=f)
            wp.keyframe_insert("scale", frame=f)

        # Tail fin & stabilizers unfold cleanly at aft fuselage tail post
        tail_piv_v.location = (0.0, -0.55 - 2.35 * m_tail, 0.08 + 0.08 * m_tail)
        tail_piv_v.rotation_euler = (math.radians(-(1.0 - m_tail) * 86.0), 0.0, 0.0)
        tail_piv_v.scale = (max(0.01, m_tail), max(0.01, m_tail), max(0.01, m_tail))
        tail_piv_v.keyframe_insert("location", frame=f)
        tail_piv_v.keyframe_insert("rotation_euler", frame=f)
        tail_piv_v.keyframe_insert("scale", frame=f)

        tail_piv_h.location = (0.0, -0.55 - 2.40 * m_tail, 0.12)
        tail_piv_h.scale = (max(0.01, m_tail), max(0.01, m_tail), max(0.01, m_tail))
        tail_piv_h.keyframe_insert("location", frame=f)
        tail_piv_h.keyframe_insert("scale", frame=f)

        # Canopy emerges cleanly from dorsal hatch
        canopy.location = (0.0, -0.35 - 0.18 * m_tail, 0.04 + 0.28 * m_tail)
        canopy.scale = (0.24 * max(0.01, m_tail), 0.78 * max(0.01, m_tail), 0.24 * max(0.01, m_tail))
        canopy.keyframe_insert("location", frame=f)
        canopy.keyframe_insert("scale", frame=f)

        # 3-blade propeller unfolds at spinner base and spins fast!
        prop_hub.location = (0.0, 1.05 + 1.15 * m, 0.0)
        prop_hub.rotation_euler = (0.0, math.radians(f * 145.0 * m_prop), 0.0)
        ps = max(0.005, m_prop)
        prop_hub.scale = (ps, ps, ps)
        prop_hub.keyframe_insert("location", frame=f)
        prop_hub.keyframe_insert("rotation_euler", frame=f)
        prop_hub.keyframe_insert("scale", frame=f)

    return hero_root


def build_continuous_world_t5(scene, start_f=1, end_f=60):
    """
    One continuous 3D space transitioning seamlessly across Y=0..120:
    - Zone A (Y=0..24): Rainy Victorian industrial city (brick viaduct, steam locomotive,
      factory smokestacks, sagging telegraph wires, warm glowing first tungsten bulbs, falling raindrops).
    - Zone B (Y=20..44): Dense pressurized locomotive steam wall rising seamlessly into sunlit cumulus cloud bank!
    - Zone C (Y=44..140): Bright sunlit upper sky above cumulus deck with early wooden biplane & massive silver airship.
    World HDRI smoothly transitions lighting motivation ONLY when camera is completely buried inside dense steam (f26..34)
    — zero overlapping worlds, zero cross-fade!
    """
    hdri_rain = os.path.join(ASSETS_ROOT, "hdris", "bloem_train_track_cloudy_4k.exr")
    hdri_sky = os.path.join(ASSETS_ROOT, "hdris", "wasteland_clouds_puresky_4k.exr")

    w = bpy.data.worlds.new("T5_ContinuousWorld")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    env_rain = nt.nodes.new("ShaderNodeTexEnvironment")
    env_rain.image = bpy.data.images.load(hdri_rain, check_existing=True)
    env_sky = nt.nodes.new("ShaderNodeTexEnvironment")
    env_sky.image = bpy.data.images.load(hdri_sky, check_existing=True)

    bg_rain = nt.nodes.new("ShaderNodeBackground")
    bg_rain.inputs["Strength"].default_value = 0.32  # moody dark rainy overcast city
    bg_sky = nt.nodes.new("ShaderNodeBackground")
    bg_sky.inputs["Strength"].default_value = 1.25   # crisp sunlit high-altitude aviation sky

    mix_sh = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], env_rain.inputs["Vector"])
    nt.links.new(tc.outputs["Generated"], env_sky.inputs["Vector"])
    nt.links.new(env_rain.outputs["Color"], bg_rain.inputs["Color"])
    nt.links.new(env_sky.outputs["Color"], bg_sky.inputs["Color"])
    nt.links.new(bg_rain.outputs["Background"], mix_sh.inputs[1])
    nt.links.new(bg_sky.outputs["Background"], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

    # Switch exterior sky environment strictly while completely occluded inside the dense steam wall (f26..34)
    mix_sh.inputs["Fac"].default_value = 0.0
    mix_sh.inputs["Fac"].keyframe_insert("default_value", frame=25)
    mix_sh.inputs["Fac"].default_value = 1.0
    mix_sh.inputs["Fac"].keyframe_insert("default_value", frame=34)

    # Single motivated sunlight bursting above the clouds (rises naturally as we emerge above overcast deck!)
    sun_d = bpy.data.lights.new("CloudSunKey", type="SUN")
    sun_d.energy = 1.2
    sun_d.color = (1.0, 0.90, 0.74)
    sun_d.angle = math.radians(1.6)
    sun_o = bpy.data.objects.new("CloudSunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = Vector((-0.6, -0.5, -0.6)).normalized().to_track_quat("-Z", "Y").to_euler()
    sun_d.energy = 0.8; sun_d.keyframe_insert("energy", frame=24)
    sun_d.energy = 7.5; sun_d.keyframe_insert("energy", frame=36)

    # ---- ZONE A: Rainy Industrial City (Y = -4 .. 28) ----
    brick_m = bpy.data.materials.new("MAT_WetIndustrialBrick")
    brick_m.use_nodes = True
    bnt = brick_m.node_tree
    bbsdf = bnt.nodes["Principled BSDF"]
    bd = os.path.join(ASSETS_ROOT, "textures", "brick_4")
    im_bd = bnt.nodes.new("ShaderNodeTexImage"); im_bd.image = bpy.data.images.load(os.path.join(bd, "brick_4_Diffuse.jpg"), check_existing=True)
    hsv_b = bnt.nodes.new("ShaderNodeHueSaturation"); hsv_b.inputs["Value"].default_value = 0.32
    bnt.links.new(im_bd.outputs["Color"], hsv_b.inputs["Color"])
    bnt.links.new(hsv_b.outputs["Color"], bbsdf.inputs["Base Color"])
    bbsdf.inputs["Roughness"].default_value = 0.24  # rain-slicked wet brick!

    iron_m = make_weathered_metal_mat("MAT_WetIron", (0.08, 0.08, 0.09, 1.0), (0.08, 0.08, 0.09, 1.0), metal=0.82, rough_min=0.22, rough_max=0.45)
    bulb_m = bpy.data.materials.new("MAT_FirstLightBulb")
    bulb_m.use_nodes = True
    l_bsdf = bulb_m.node_tree.nodes["Principled BSDF"]
    l_bsdf.inputs["Base Color"].default_value = (1.0, 0.72, 0.30, 1.0)
    l_bsdf.inputs["Emission Color"].default_value = (1.0, 0.64, 0.22, 1.0)
    l_bsdf.inputs["Emission Strength"].default_value = 42.0

    # Viaduct + Steam Train + Factory Silhouettes + Smokestacks + Warm Tungsten Bulbs
    def box(name, loc, scale, mat, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(location=loc)
        o = bpy.context.active_object; o.name = name; o.scale = scale; o.rotation_euler = [math.radians(a) for a in rot]
        o.data.materials.append(mat); return o

    def cyl(name, loc, scale, mat, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cylinder_add(location=loc, vertices=24)
        o = bpy.context.active_object; o.name = name; o.scale = scale; o.rotation_euler = [math.radians(a) for a in rot]
        o.data.materials.append(mat); return o

    box("Ind_Viaduct", (14.0, 18.0, -5.5), (2.8, 22.0, 2.6), brick_m)
    cyl("Ind_TrainBoiler", (13.2, 22.0, -1.6), (1.1, 1.1, 4.2), iron_m, rot=(90, 0, 0))
    cyl("Ind_TrainStack", (13.2, 24.8, 0.4), (0.35, 0.35, 1.2), iron_m)
    box("Ind_TrainCars", (13.2, 11.0, -1.4), (1.2, 6.5, 1.3), iron_m)

    for fi, (fx, fy, fh) in enumerate([(22, 6, 9), (24, 16, 12), (20, 26, 10), (-14, 12, 9), (-16, 22, 11)]):
        box(f"Ind_Factory_{fi}", (fx, fy, fh * 0.5 - 8.0), (4.2, 3.8, fh), brick_m)
        cyl(f"Ind_Stack_{fi}", (fx - 1.5, fy + 1.2, fh - 4.0), (0.55, 0.55, 6.5), brick_m)

    # First tungsten light bulbs glowing warm amber in rainy factory windows & streetlamps (real bokeh!)
    for li, (lx, ly, lz) in enumerate([(8.5, 8.0, 0.6), (10.5, 14.0, -0.4), (7.5, 19.0, 1.4), (12.0, 23.0, 0.2), (-6.5, 12.0, 0.8), (-7.5, 18.0, -0.5)]):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(lx, ly, lz))
        b = bpy.context.active_object; b.name = f"TungstenBulb_{li}"; b.data.materials.append(bulb_m)
        ld = bpy.data.lights.new(f"BulbLight_{li}", type="POINT"); ld.energy = 650.0; ld.color = (1.0, 0.62, 0.20); ld.shadow_soft_size = 0.25
        lo = bpy.data.objects.new(f"BulbLight_{li}", ld); lo.location = (lx - 0.5, ly, lz); scene.collection.objects.link(lo)

    # Sagging telegraph wires crossing industrial corridor
    for wi, wz in enumerate([0.8, 1.35, 1.9]):
        cyl(f"TelegraphWire_{wi}", (3.0, 11.0 + wi * 2.5, wz), (0.012, 0.012, 18.0), iron_m, rot=(0, 90, 8))

    # Falling raindrops near macro bullet corridor (Y=1..18)
    rain_m = bpy.data.materials.new("MAT_Raindrop")
    rain_m.use_nodes = True
    rbsdf = rain_m.node_tree.nodes["Principled BSDF"]
    rbsdf.inputs["Transmission Weight"].default_value = 0.95
    rbsdf.inputs["Roughness"].default_value = 0.02
    rbsdf.inputs["IOR"].default_value = 1.333
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.012, location=(0, 0, -50))
    drop_src = bpy.context.active_object; drop_src.data.materials.append(rain_m)
    rng = random.Random(55)
    for ri in range(65):
        d = bpy.data.objects.new(f"Raindrop_{ri}", drop_src.data)
        scene.collection.objects.link(d)
        d.scale = (0.65, 0.65, 2.2)
        rx, ry, rz0 = rng.uniform(-1.6, 1.6), rng.uniform(0.5, 22.0), rng.uniform(-0.8, 1.8)
        d.location = (rx, ry, rz0); d.keyframe_insert("location", frame=1)
        d.location = (rx - 0.4, ry, rz0 - 5.5); d.keyframe_insert("location", frame=26)

    # ---- ZONE B: Pressurized Locomotive Steam Wall -> Dense Sunlit Cumulus Cloud Bank (Y=22..56) ----
    # Billowing volumetric cloud/steam puffs with Principled Volume (volume_bounces=0, fast CPU!)
    vol_m = bpy.data.materials.new("MAT_SteamCloudVolume")
    vol_m.use_nodes = True
    vnt = vol_m.node_tree
    vnt.nodes.clear()
    vout = vnt.nodes.new("ShaderNodeOutputMaterial")
    pv = vnt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.96, 0.97, 0.99, 1.0)
    pv.inputs["Anisotropy"].default_value = 0.55

    vtc = vnt.nodes.new("ShaderNodeTexCoord")
    vgrad = vnt.nodes.new("ShaderNodeTexGradient"); vgrad.gradient_type = "QUADRATIC_SPHERE"
    vmp = vnt.nodes.new("ShaderNodeMapping"); vmp.inputs["Location"].default_value = (-0.5, -0.5, -0.5); vmp.inputs["Scale"].default_value = (2.0, 2.0, 2.0)
    vnt.links.new(vtc.outputs["Generated"], vmp.inputs["Vector"])
    vnt.links.new(vmp.outputs["Vector"], vgrad.inputs["Vector"])

    vn = vnt.nodes.new("ShaderNodeTexNoise"); vn.inputs["Scale"].default_value = 2.8; vn.inputs["Detail"].default_value = 5.0; vn.inputs["Roughness"].default_value = 0.65
    vnt.links.new(vtc.outputs["Object"], vn.inputs["Vector"])
    vr = vnt.nodes.new("ShaderNodeMapRange"); vr.inputs["From Min"].default_value = 0.28; vr.inputs["From Max"].default_value = 0.72; vr.inputs["To Min"].default_value = 0.0; vr.inputs["To Max"].default_value = 1.6
    vnt.links.new(vn.outputs["Fac"], vr.inputs["Value"])

    vmul = vnt.nodes.new("ShaderNodeMath"); vmul.operation = "MULTIPLY"
    vnt.links.new(vgrad.outputs["Fac"], vmul.inputs[0])
    vnt.links.new(vr.outputs["Result"], vmul.inputs[1])
    vnt.links.new(vmul.outputs["Value"], pv.inputs["Density"])
    vnt.links.new(pv.outputs["Volume"], vout.inputs["Volume"])

    # Streamlined volumetric steam curtain (Y=28..45) + sunlit cumulus deck below fighter climb (fast CPU!)
    steam_puffs = [
        # Locomotive steam bank right across bullet->fighter morph corridor (f22..35)
        (0.5, 34.0, 2.0, 9.0), (-5.5, 38.0, 4.0, 9.5), (6.0, 39.0, 3.8, 9.5),
        (-1.0, 43.0, 6.2, 10.0),
        # Lower sunlit cumulus cloud bank fighter bursts ABOVE (f38..60)
        (-15.0, 62.0, 2.5, 14.0), (2.0, 66.0, 3.0, 14.5), (18.0, 64.0, 2.5, 14.0),
        (-18.0, 88.0, 5.5, 18.0), (14.0, 92.0, 5.0, 18.0),
    ]
    for pi, (px, py, pz, pr) in enumerate(steam_puffs):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=pr, location=(px, py, pz))
        po = bpy.context.active_object
        po.name = f"SteamCloud_{pi}"
        po.scale = (1.25, 1.0, 0.75)
        po.data.materials.append(vol_m)

    # ---- ZONE C: Early Aviation Sky — Early Biplane & Massive Silver Rigid Airship ----
    airship_m = make_weathered_metal_mat("MAT_RigidAirship", (0.76, 0.78, 0.80, 1.0), (0.76, 0.78, 0.80, 1.0), metal=0.55, rough_min=0.32, rough_max=0.55)
    biplane_m = make_weathered_metal_mat("MAT_BiplaneCanvas", (0.58, 0.50, 0.36, 1.0), (0.58, 0.50, 0.36, 1.0), metal=0.10, rough_min=0.65, rough_max=0.85)

    # Colossal rigid airship cruising high upper-left!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=(-28.0, 138.0, 38.0))
    zep = bpy.context.active_object; zep.name = "RigidAirship"
    zep.scale = (5.5, 26.0, 5.5); zep.rotation_euler = (math.radians(4), 0, math.radians(-22))
    for p in zep.data.polygons: p.use_smooth = True
    zep.data.materials.append(airship_m)
    box("ZepFinV", (-35.0, 156.0, 41.5), (0.3, 4.5, 4.8), airship_m, rot=(0, 0, -22))

    # Early wooden biplane banking in mid-distance right
    bp_root = bpy.data.objects.new("EarlyBiplane", None); scene.collection.objects.link(bp_root)
    bp_root.location = (13.0, 96.0, 22.0); bp_root.rotation_euler = (math.radians(8), math.radians(24), math.radians(-18))
    for n, pr, l, s in [
        ("BP_Fus", "CYL", (0, 0, 0), (0.35, 0.35, 2.4)),
        ("BP_WingTop", "CUBE", (0, 0.4, 0.55), (3.4, 0.65, 0.06)),
        ("BP_WingBot", "CUBE", (0, 0.4, -0.35), (3.2, 0.62, 0.06)),
        ("BP_Tail", "CUBE", (0, -2.1, 0.15), (1.1, 0.4, 0.05)),
    ]:
        if pr == "CYL":
            bpy.ops.mesh.primitive_cylinder_add(location=l, rotation=(math.radians(90), 0, 0))
        else:
            bpy.ops.mesh.primitive_cube_add(location=l)
        o = bpy.context.active_object; o.name = n; o.scale = s; o.data.materials.append(biplane_m); o.parent = bp_root


def setup_camera_t5(scene, hero_root, start_f=1, end_f=60):
    """
    Continuous dynamic lens transition from 85mm f/2.2 extreme macro (entire gleaming rifled spitzer
    bullet slicing right-ward across rainy industrial city!) -> 28mm f/4.5 booming aviation wide
    sweeping around the WWII propeller fighter bursting upward out of sunlit clouds!
    """
    target = bpy.data.objects.new("CamTarget_T5", None)
    scene.collection.objects.link(target)

    cd = bpy.data.cameras.new("Cam_T5")
    cd.sensor_width = 36.0
    cd.clip_start = 0.01
    cd.clip_end = 2000.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_blades = 7

    co = bpy.data.objects.new("Cam_T5", cd)
    scene.collection.objects.link(co)
    scene.camera = co

    tt = co.constraints.new("TRACK_TO")
    tt.target = target
    tt.track_axis = "TRACK_NEGATIVE_Z"
    tt.up_axis = "UP_Y"

    for f in range(start_f, end_f + 1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        hp = hero_root.location.copy()

        m = _smoothstep(18.0, 42.0, float(f))
        # Lens smoothly widens from 85mm extreme macro -> 28mm booming aviation wide!
        cd.lens = 85.0 * (1.0 - m) + 28.0 * m
        cd.keyframe_insert("lens", frame=f)
        cd.dof.aperture_fstop = 2.4 * (1.0 - m) + 4.8 * m
        cd.dof.keyframe_insert("aperture_fstop", frame=f)

        # Macro bullet phase (m=0): 3/4 front-left showing full spitzer bullet + rifling + warm bokeh city!
        off_macro = Vector((-1.55, 0.85, 0.12))
        # Fighter cloud-burst phase (m=1): sweeping 3/4 rear-right chase looking FORWARD (+Y) into azure sky, clouds, biplane & airship!
        off_fighter = Vector((6.8, -5.8, 2.5))

        cam_pos = hp + off_macro.lerp(off_fighter, m)
        turb = math.sin(f * 1.4) * 0.07 * math.sin(m * math.pi)
        cam_pos.z += turb
        co.location = cam_pos
        co.keyframe_insert("location", frame=f)

        tgt_off = Vector((0.0, 0.12, 0.01)).lerp(Vector((-0.4, 2.2, 0.45)), m)
        target.location = hp + tgt_off
        target.keyframe_insert("location", frame=f)

    return co


def build_scene(samples=80, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=60)
    scene.cycles.volume_step_rate = 5.5
    scene.cycles.volume_max_steps = 64
    scene.view_settings.exposure = 0.0
    setup_compositor_film_grain(scene)

    hero_root = build_transforming_hero(scene, start_f=1, end_f=60)
    build_continuous_world_t5(scene, start_f=1, end_f=60)
    setup_camera_t5(scene, hero_root, start_f=1, end_f=60)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
        print(f"Saved T5 scene: {save_blend}")
    return scene


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res-scale", type=int, default=100)
    ap.add_argument("--frames", type=str, default="10,28,48")
    ap.add_argument("--out-dir", type=str, default="/home/antigravity/raycoding1-collab/Change-/renders/step2_qc/t5")
    ap.add_argument("--save-blend", type=str, default="")
    args = ap.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    scene = build_scene(
        samples=args.samples,
        res_scale=args.res_scale,
        save_blend=args.save_blend or None,
    )

    frame_list = []
    for part in args.frames.split(","):
        part = part.strip()
        if "-" in part:
            a, b = map(int, part.split("-"))
            frame_list.extend(range(a, b + 1))
        elif part:
            frame_list.append(int(part))

    for f in frame_list:
        scene.frame_set(f)
        out_path = os.path.join(args.out_dir, f"t5_f{f:04d}.png")
        scene.render.filepath = out_path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        print(f"T5 frame {f:04d}: {dt:.1f}s | peak_rss={rss_mb:.0f} MB -> {out_path}")


if __name__ == "__main__":
    main()
