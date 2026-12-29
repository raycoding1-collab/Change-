#!/usr/bin/env python3
"""
EVOLUTION — Shot S10: Moon Rocket (Saturn V) & Orbital Stage Separation (132 frames = 5.5s @ 24 fps)
35mm -> 50mm colossal scale reveal pulling back as multi-stage Moon rocket ascends above Earth's
curved electric-blue atmospheric limb and glittering night city lights!

Physical Transitions T7 & T8:
- T7 (f01..f18): Vertical Mach condensation vapor cone shrouds the climbing jet; wings fold into
  rolled black-and-white aluminum interstage fairings as the colossal multi-stage Saturn V stacks
  to full towering 110m scale!
- T8 (f64..f94): Physical S-IC / S-II stage separation! Explosive bolts flash; spent lower stage
  detaches and tumbles dynamically past the lens while the upper orbital vehicle fires its J-2
  engine gliding past solar-winged satellites and a modular space station above glowing Earth!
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

from scripts.shots.build_t5_bullet_to_fighter import _make_lathed_mesh
from scripts.shots.film_common import (
    configure_cycles_film, setup_compositor_film, make_volume_plume_mat,
    make_weathered_metal_mat, make_emissive_mat, smoothstep, run_shot_cli,
)


def build_orbital_earth(scene):
    """Curved giant Earth far below the ascending Moon rocket with glowing golden city lights & electric-blue atmospheric limb!"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=920.0, location=(440.0, 680.0, -760.0))
    earth = bpy.context.active_object; earth.name = "OrbitalEarth"
    for p in earth.data.polygons: p.use_smooth = True

    mat = bpy.data.materials.new("MAT_EarthNightLights")
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.65

    tc = nt.nodes.new("ShaderNodeTexCoord")
    cont = nt.nodes.new("ShaderNodeTexNoise"); cont.inputs["Scale"].default_value = 3.2; cont.inputs["Detail"].default_value = 8.0
    cities = nt.nodes.new("ShaderNodeTexVoronoi"); cities.inputs["Scale"].default_value = 68.0
    nt.links.new(tc.outputs["Object"], cont.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], cities.inputs["Vector"])

    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.44; cr.color_ramp.elements[0].color = (0.015, 0.040, 0.095, 1.0)
    cr.color_ramp.elements[1].position = 0.56; cr.color_ramp.elements[1].color = (0.030, 0.042, 0.038, 1.0)
    nt.links.new(cont.outputs["Fac"], cr.inputs["Fac"])
    nt.links.new(cr.outputs["Color"], bsdf.inputs["Base Color"])

    land_m = nt.nodes.new("ShaderNodeMapRange"); land_m.inputs["From Min"].default_value = 0.48; land_m.inputs["From Max"].default_value = 0.56
    nt.links.new(cont.outputs["Fac"], land_m.inputs["Value"])
    city_r = nt.nodes.new("ShaderNodeMapRange")
    city_r.inputs["From Min"].default_value = 0.0; city_r.inputs["From Max"].default_value = 0.16
    city_r.inputs["To Min"].default_value = 1.0; city_r.inputs["To Max"].default_value = 0.0
    nt.links.new(cities.outputs["Distance"], city_r.inputs["Value"])
    mul_c = nt.nodes.new("ShaderNodeMath"); mul_c.operation = "MULTIPLY"
    nt.links.new(land_m.outputs["Result"], mul_c.inputs[0])
    nt.links.new(city_r.outputs["Result"], mul_c.inputs[1])
    em_str = nt.nodes.new("ShaderNodeMath"); em_str.operation = "MULTIPLY"; em_str.inputs[1].default_value = 11.0
    nt.links.new(mul_c.outputs["Value"], em_str.inputs[0])
    bsdf.inputs["Emission Color"].default_value = (1.0, 0.72, 0.30, 1.0)
    nt.links.new(em_str.outputs["Value"], bsdf.inputs["Emission Strength"])

    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.28
    add_sh = nt.nodes.new("ShaderNodeAddShader")
    em_limb = nt.nodes.new("ShaderNodeEmission"); em_limb.inputs["Color"].default_value = (0.16, 0.54, 1.0, 1.0)
    limb_mul = nt.nodes.new("ShaderNodeMath"); limb_mul.operation = "POWER"; limb_mul.inputs[1].default_value = 2.8
    nt.links.new(lw.outputs["Facing"], limb_mul.inputs[0])
    limb_sc = nt.nodes.new("ShaderNodeMath"); limb_sc.operation = "MULTIPLY"; limb_sc.inputs[1].default_value = 5.5
    nt.links.new(limb_mul.outputs["Value"], limb_sc.inputs[0])
    nt.links.new(limb_sc.outputs["Value"], em_limb.inputs["Strength"])

    nt.links.new(bsdf.outputs["BSDF"], add_sh.inputs[0])
    nt.links.new(em_limb.outputs["Emission"], add_sh.inputs[1])
    nt.links.new(add_sh.outputs["Shader"], out.inputs["Surface"])
    earth.data.materials.append(mat)
    return earth


def build_scene(samples=88, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=132, exposure=0.05)
    setup_compositor_film(scene, glare_thresh=1.25, glare_mix=-0.74)

    w = bpy.data.worlds.new("OrbitalSpaceWorld"); scene.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord"); vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 280.0
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.color_ramp.elements[0].position = 0.0; rmp.color_ramp.elements[0].color = (2.6, 2.8, 3.2, 1.0)
    rmp.color_ramp.elements[1].position = 0.036; rmp.color_ramp.elements[1].color = (0.0004, 0.0008, 0.0018, 1.0)
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    sd = bpy.data.lights.new("OrbitalSun", type="SUN"); sd.energy = 8.5; sd.color = (1.0, 0.97, 0.93); sd.angle = math.radians(0.55)
    so = bpy.data.objects.new("OrbitalSun", sd); scene.collection.objects.link(so)
    so.rotation_euler = Vector((-0.65, -0.45, -0.52)).normalized().to_track_quat("-Z", "Y").to_euler()

    build_orbital_earth(scene)

    mat_white = make_weathered_metal_mat("MAT_SaturnWhite", (0.86, 0.85, 0.83), metal=0.18, rough_min=0.28, rough_max=0.44, bump_str=0.04)
    mat_black = make_weathered_metal_mat("MAT_SaturnRollBlack", (0.05, 0.05, 0.06), metal=0.25, rough_min=0.30, rough_max=0.50, bump_str=0.04)
    mat_gold = make_weathered_metal_mat("MAT_SolarFoilGold", (0.85, 0.62, 0.16), metal=0.95, rough_min=0.14, rough_max=0.28, bump_str=0.08)
    mat_solar = make_weathered_metal_mat("MAT_SolarArrayBlue", (0.06, 0.12, 0.28), metal=0.72, rough_min=0.10, rough_max=0.22, bump_str=0.03)
    mat_fire = make_emissive_mat("MAT_F1EngineFlame", (1.0, 0.64, 0.22), strength=36.0)
    mat_j2 = make_emissive_mat("MAT_J2HydrogenGlow", (0.45, 0.72, 1.0), strength=28.0)
    mat_vapor = make_volume_plume_mat("MAT_MachVaporCone", color=(0.94, 0.96, 1.0), density=2.0, anisotropy=0.65)

    # ---- COLOSSAL MULTI-STAGE MOON ROCKET (UPPER STAGE + DETACHING LOWER S-IC STAGE!) ----
    upper_root = bpy.data.objects.new("SaturnV_UpperStage", None); scene.collection.objects.link(upper_root)
    lower_root = bpy.data.objects.new("SaturnV_LowerStage", None); scene.collection.objects.link(lower_root)

    # Upper S-II + S-IVB + Apollo Command/Service Module + Launch Escape Tower (+Y axis forward!)
    up_prof = [
        (-5.0, 1.35), (1.0, 1.35), (2.2, 0.92), (5.2, 0.92), (6.5, 0.58), (8.2, 0.58), (9.6, 0.08), (11.2, 0.04),
    ]
    up_body = _make_lathed_mesh("Saturn_UpperBody", up_prof, segments=40)
    up_body.data.materials.append(mat_white); up_body.parent = upper_root
    # Iconic black interstage band
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.38, depth=1.6, location=(0, -4.2, 0), rotation=(math.radians(90), 0, 0))
    band_u = bpy.context.active_object; band_u.data.materials.append(mat_black); band_u.parent = upper_root
    # Upper J-2 engine plume (ignites right after stage separation f74!)
    j2_plume = _make_lathed_mesh("J2_Plume", [(-6.5, 0.02), (-3.0, 0.75), (0.0, 0.55)], segments=20)
    j2_plume.location = (0, -5.2, 0); j2_plume.data.materials.append(mat_j2); j2_plume.parent = upper_root

    # Detaching S-IC Lower Stage + 5 F-1 Engine Bells + Black Roll-Pattern Stripes + Stabilizer Fins!
    lo_prof = [(-9.0, 1.48), (-8.5, 1.42), (0.0, 1.38)]
    lo_body = _make_lathed_mesh("Saturn_LowerStage", lo_prof, segments=40)
    lo_body.data.materials.append(mat_white); lo_body.parent = lower_root
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.45, depth=2.8, location=(0, -7.2, 0), rotation=(math.radians(90), 0, 0))
    bpy.context.active_object.data.materials.append(mat_black); bpy.context.active_object.parent = lower_root
    # 5 F-1 Engine nozzles + blinding fiery plume (f1..66)
    f1_plume = _make_lathed_mesh("F1_Exhaust", [(-16.0, 0.05), (-6.0, 2.2), (0.0, 1.35)], segments=24)
    f1_plume.location = (0, -9.2, 0); f1_plume.data.materials.append(mat_fire); f1_plume.parent = lower_root

    # T7 Mach condensation vapor cone shrouding initial climb (f1..18)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=4.8, depth=7.5, location=(0, 3.0, 0), rotation=(math.radians(-90), 0, 0))
    vcone = bpy.context.active_object; vcone.name = "T7_MachVaporCone"; vcone.data.materials.append(mat_vapor); vcone.parent = upper_root

    # T8 Explosive stage-separation bolt flash (f64..74)
    sep_l = bpy.data.lights.new("T8_SepFlash", type="POINT"); sep_l.color = (1.0, 0.75, 0.35); sep_l.shadow_soft_size = 1.2
    sep_o = bpy.data.objects.new("T8_SepFlash", sep_l); sep_o.location = (0, -5.0, 0); sep_o.parent = upper_root; scene.collection.objects.link(sep_o)

    # Animate colossal ascent & physical stage separation at f66!
    for f in range(1, 133):
        u = (f - 1) / 131.0
        pos_u = Vector((0.0, u * 165.0, 6.0 + u * 34.0))
        pitch = math.radians(24.0 - 16.0 * u)
        upper_root.location = pos_u
        upper_root.rotation_euler = (pitch, math.radians(u * 28.0), 0.0)
        upper_root.keyframe_insert("location", frame=f)
        upper_root.keyframe_insert("rotation_euler", frame=f)

        # Vapor cone peaks f1..10 then dissipates cleanly by f20
        vc_s = max(0.001, 1.0 - smoothstep(6.0, 20.0, float(f)))
        vcone.scale = (vc_s, vc_s, vc_s); vcone.keyframe_insert("scale", frame=f)

        # Physical stage separation at f66: S-IC drops back & tumbles dramatically past camera!
        if f < 66:
            lower_root.location = pos_u + Vector((0.0, -5.0 * math.cos(pitch), -5.0 * math.sin(pitch)))
            lower_root.rotation_euler = (pitch, math.radians(u * 28.0), 0.0)
            f1_s = 1.0
            j2_s = 0.001
            sep_e = 0.0
        else:
            dt = (f - 66) / 24.0
            sep_d = 5.0 + 18.0 * (dt ** 1.35)
            lower_root.location = pos_u + Vector((-3.5 * dt, -sep_d * math.cos(pitch), -sep_d * math.sin(pitch) - 2.2 * dt))
            lower_root.rotation_euler = (pitch - dt * 0.85, math.radians(u * 28.0) + dt * 1.1, dt * 0.45)
            f1_s = max(0.001, 1.0 - smoothstep(66.0, 72.0, float(f)))
            j2_s = smoothstep(72.0, 82.0, float(f))
            sep_e = 260000.0 * math.exp(-((f - 68.0) / 3.0) ** 2)

        lower_root.keyframe_insert("location", frame=f)
        lower_root.keyframe_insert("rotation_euler", frame=f)
        f1_plume.scale = (f1_s, f1_s, f1_s); f1_plume.keyframe_insert("scale", frame=f)
        j2_plume.scale = (j2_s, j2_s, j2_s); j2_plume.keyframe_insert("scale", frame=f)
        sep_l.energy = sep_e; sep_l.keyframe_insert("energy", frame=f)

    # ---- ORBITING SATELLITES & MODULAR SPACE STATION (Y=110..175!) ----
    # Solar-winged communications satellite gliding left of rocket
    sat = bpy.data.objects.new("OrbitSatellite", None); scene.collection.objects.link(sat)
    sat.location = (-16.0, 118.0, 32.0); sat.rotation_euler = (math.radians(18), math.radians(-22), math.radians(30))
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0), scale=(0.9, 0.9, 1.2)); bpy.context.active_object.data.materials.append(mat_gold); bpy.context.active_object.parent = sat
    bpy.ops.mesh.primitive_cube_add(location=(4.2, 0, 0), scale=(3.0, 0.05, 0.85)); bpy.context.active_object.data.materials.append(mat_solar); bpy.context.active_object.parent = sat
    bpy.ops.mesh.primitive_cube_add(location=(-4.2, 0, 0), scale=(3.0, 0.05, 0.85)); bpy.context.active_object.data.materials.append(mat_solar); bpy.context.active_object.parent = sat

    # Modular Space Station (ISS-inspired truss + pressurized habitats + 4 pairs of giant solar wings!)
    iss = bpy.data.objects.new("ModularSpaceStation", None); scene.collection.objects.link(iss)
    iss.location = (24.0, 152.0, 36.0); iss.rotation_euler = (math.radians(-12), math.radians(20), math.radians(-25))
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0), scale=(16.0, 0.55, 0.55)); bpy.context.active_object.data.materials.append(mat_white); bpy.context.active_object.parent = iss
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.2, depth=12.0, location=(0, 0, 0), rotation=(math.radians(90), 0, 0))
    bpy.context.active_object.data.materials.append(mat_white); bpy.context.active_object.parent = iss
    for sx in (-13.0, -9.0, 9.0, 13.0):
        bpy.ops.mesh.primitive_cube_add(location=(sx, 0, 0), scale=(1.4, 8.5, 0.06))
        bpy.context.active_object.data.materials.append(mat_solar); bpy.context.active_object.parent = iss

    # ---- 35mm -> 50mm COLOSSAL SCALE PULL-BACK CAMERA ----
    target = bpy.data.objects.new("CamTarget_S10", None); scene.collection.objects.link(target)
    cd = bpy.data.cameras.new("Cam_S10_Orbital")
    cd.sensor_width = 36.0; cd.clip_end = 3000.0
    cd.dof.use_dof = True; cd.dof.focus_object = target; cd.dof.aperture_fstop = 5.6
    co = bpy.data.objects.new("Cam_S10_Orbital", cd); scene.collection.objects.link(co); scene.camera = co
    tt = co.constraints.new("TRACK_TO"); tt.target = target; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"

    for f in range(1, 133):
        scene.frame_set(f)
        hp = upper_root.location.copy()
        u = (f - 1) / 131.0
        cd.lens = 35.0 + 15.0 * u
        cd.keyframe_insert("lens", frame=f)
        # Dramatic low-angle scale reveal pulling wide to show towering Saturn V, tumbling S-IC, ISS & curved Earth below!
        off = Vector((-12.0, -14.0, -4.0)).lerp(Vector((-22.0, -24.0, 7.5)), smoothstep(0.0, 1.0, u))
        co.location = hp + off
        co.keyframe_insert("location", frame=f)
        target.location = hp + Vector((2.0, 1.5, -2.0))
        target.keyframe_insert("location", frame=f)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


if __name__ == "__main__":
    run_shot_cli("S10", build_scene, default_frames="12,72,118")
