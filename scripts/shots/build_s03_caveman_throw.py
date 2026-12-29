#!/usr/bin/env python3
"""
EVOLUTION — Step 2 Proof 2: Shot S03 — Caveman Full-Body Mocap Throw (72 frames = 3.0s @ 24 fps)
1920x804 native CinemaScope, 35mm f/2.8, Cycles CPU AgX, 180-deg motion blur.

Features:
- Real MPFB2 + Lee Perry-Smith 4K skin + 5 hair systems + heavy cloth-simulated animal hide.
- Real CMU Graphics Lab Motion Capture ('124_01.bvh' — full-body athletic overhand throw:
  weight on back foot, step, hip turn, shoulder/elbow/wrist whip, release) retargeted 1-to-1
  onto MPFB2's native 'cmu_mb' armature with automatic foot grounding (zero floating feet!).
- Canonical HERO_ROCK_MASTER stays locked in hand until exact peak-velocity release frame,
  then launches seamlessly along the hand's true 3D velocity vector + gravity + natural spin.
- Camera positioned at a low heroic 3/4 FRONT-SIDE angle (NEVER from behind!) so face, hand,
  and pale grey rock are all clearly visible at release.
- Real dawn savanna environment: Poly Haven CC0 'spruit_dawn_4k.exr', instanced CC0
  'grass_bermuda_01' tufts, dawn mist pass, and distant woolly mammoths.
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

from scripts.characters.build_caveman import build_caveman
from scripts.characters.build_hero_rock import build_hero_rock
from scripts.characters.retarget_cmu_bvh import retarget_bvh_to_cmu_rig
from scripts.shots.build_s02_caveman_closeup import configure_cycles_film, setup_compositor_film_grain

ASSETS_ROOT = os.path.join(REPO_ROOT, "assets", "downloads")


def build_savanna_environment(scene, throw_dir_xy):
    """Pure wilderness CC0 dawn sky HDRI (zero power lines!), photo-scanned ground, lush savanna grass & distant mammoths."""
    hdri_path = os.path.join(ASSETS_ROOT, "hdris", "qwantani_dawn_puresky_4k.exr")
    w = bpy.data.worlds.new("SavannaThrowWorld")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(115.0))
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri_path, check_existing=True)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.85
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # One clear motivated low golden dawn sunrise sun lamp
    sun_d = bpy.data.lights.new("DawnSunKey", type="SUN")
    sun_d.energy = 6.8
    sun_d.color = (1.0, 0.70, 0.38)
    sun_d.angle = math.radians(1.8)
    sun_o = bpy.data.objects.new("DawnSunKey", sun_d)
    scene.collection.objects.link(sun_o)
    sun_dir = Vector((-0.65, -0.55, -0.24)).normalized()
    sun_o.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()

    # Subdivided undulating prehistoric savanna plains + distant rolling ridge horizon (flat around feet [-3..3])
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=72, y_subdivisions=72, size=240.0, location=(0, 0, 0))
    gnd = bpy.context.active_object
    gnd.name = "SavannaTerrain"
    for v in gnd.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if r > 3.5:
            blend = min(1.0, (r - 3.5) / 18.0)
            ridge = max(0.0, (r - 55.0) / 60.0) * 6.5 * (0.5 + 0.5 * math.sin(v.co.x * 0.04 + 0.7))
            v.co.z = blend * (0.75 * math.sin(v.co.x * 0.07) * math.cos(v.co.y * 0.06) + 0.28 * math.sin(v.co.x * 0.20 + v.co.y * 0.16)) + ridge
    gnd.data.update()
    for p in gnd.data.polygons:
        p.use_smooth = True

    gm = bpy.data.materials.new("MAT_Savanna_Terrain")
    gm.use_nodes = True
    gnt = gm.node_tree
    gnt.nodes.clear()
    gout = gnt.nodes.new("ShaderNodeOutputMaterial")
    gbsdf = gnt.nodes.new("ShaderNodeBsdfPrincipled")
    gtc = gnt.nodes.new("ShaderNodeTexCoord")
    gmp = gnt.nodes.new("ShaderNodeMapping")
    gmp.inputs["Scale"].default_value = (55.0, 55.0, 55.0)
    gnt.links.new(gtc.outputs["UV"], gmp.inputs["Vector"])

    td = os.path.join(ASSETS_ROOT, "textures", "aerial_grass_rock")
    for ch, sock, cs in [
        ("aerial_grass_rock_Diffuse.jpg", "Base Color", "sRGB"),
        ("aerial_grass_rock_Rough.jpg", "Roughness", "Non-Color"),
    ]:
        im = gnt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(os.path.join(td, ch), check_existing=True)
        im.image.colorspace_settings.name = cs
        gnt.links.new(gmp.outputs["Vector"], im.inputs["Vector"])
        gnt.links.new(im.outputs["Color"], gbsdf.inputs[sock])
    imn = gnt.nodes.new("ShaderNodeTexImage")
    imn.image = bpy.data.images.load(os.path.join(td, "aerial_grass_rock_nor_gl.jpg"), check_existing=True)
    imn.image.colorspace_settings.name = "Non-Color"
    nm = gnt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 0.9
    gnt.links.new(gmp.outputs["Vector"], imn.inputs["Vector"])
    gnt.links.new(imn.outputs["Color"], nm.inputs["Color"])
    gnt.links.new(nm.outputs["Normal"], gbsdf.inputs["Normal"])
    gnt.links.new(gbsdf.outputs["BSDF"], gout.inputs["Surface"])
    gnd.data.materials.append(gm)

    # Realistic golden-olive sunlit dawn savanna grass field using Cycles Hair Curves (zero black polygon cards!)
    g_grass_mat = bpy.data.materials.new("MAT_Savanna_Grass_Blades")
    g_grass_mat.use_nodes = True
    gn = g_grass_mat.node_tree
    gbs = gn.nodes["Principled BSDF"]
    gbs.inputs["Base Color"].default_value = (0.34, 0.28, 0.12, 1.0)
    gbs.inputs["Roughness"].default_value = 0.65
    gbs.inputs["Subsurface Weight"].default_value = 0.35
    gbs.inputs["Subsurface Scale"].default_value = 0.015
    gnd.data.materials.append(g_grass_mat)

    # Localized lush golden savanna grass field around thrower & midground (radius ~24m)
    vg_g = gnd.vertex_groups.new(name="SavannaGrassZone")
    for v in gnd.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if 0.45 < r < 24.0:
            vg_g.add([v.index], max(0.0, 1.0 - (r - 0.45) / 23.55), "REPLACE")
    gmod = gnd.modifiers.new("PSYS_SavannaGrass", "PARTICLE_SYSTEM")
    gps = gmod.particle_system
    gset = gps.settings
    gset.type = "HAIR"
    gset.use_advanced_hair = True
    gset.count = 2800
    gset.hair_length = 0.48
    gset.hair_step = 4
    gset.material = 2
    gset.root_radius = 0.018
    gset.tip_radius = 0.0025
    gset.radius_scale = 0.14
    gset.normal_factor = 0.165
    gset.object_align_factor = (0.045, 0.025, 0.015)  # golden dawn breeze lean!
    gset.factor_random = 0.055
    gset.child_type = "INTERPOLATED"
    gset.rendered_child_count = 16
    gset.clump_factor = 0.42
    gset.roughness_endpoint = 0.08
    gps.vertex_group_density = "SavannaGrassZone"

    # Distant woolly mammoth herd + flat-top savanna acacia silhouettes on horizon (~55-85m!)
    mam_mat = bpy.data.materials.new("MAT_DistantMammoth")
    mam_mat.use_nodes = True
    mbsdf = mam_mat.node_tree.nodes["Principled BSDF"]
    mbsdf.inputs["Base Color"].default_value = (0.12, 0.09, 0.07, 1.0)
    mbsdf.inputs["Roughness"].default_value = 0.94

    side = throw_dir_xy.cross(Vector((0, 0, 1))).normalized()
    for mi, (dist_f, dist_s, sc, yaw) in enumerate([
        (-112.0, -24.0, 1.05, 35), (-124.0, -14.0, 0.88, 52), (-132.0, -32.0, 0.72, 20),
        (-128.0, 26.0, 1.08, -28), (-138.0, 38.0, 0.82, -15),
    ]):
        base_p = throw_dir_xy * dist_f + side * dist_s
        mroot = bpy.data.objects.new(f"DistantMammoth_{mi}", None)
        scene.collection.objects.link(mroot)
        mroot.location = (base_p.x, base_p.y, 1.0)
        mroot.rotation_euler = (0, 0, math.radians(yaw))
        mroot.scale = (sc, sc, sc)
        for pname, loc, scl in [
            ("Shoulder", (0.0, 0.5, 2.35), (0.95, 1.35, 1.25)),
            ("Rump",     (0.0, -0.9, 1.95), (0.85, 1.15, 1.05)),
            ("Head",     (0.0, 1.85, 2.60), (0.58, 0.65, 0.82)),
            ("Trunk",    (0.0, 2.45, 1.45), (0.18, 0.24, 1.05)),
            ("LegFL",    (0.42, 0.8, 0.95), (0.24, 0.28, 1.05)),
            ("LegFR",    (-0.42, 0.8, 0.95), (0.24, 0.28, 1.05)),
            ("LegBL",    (0.38, -0.9, 0.90), (0.22, 0.26, 0.98)),
            ("LegBR",    (-0.38, -0.9, 0.90), (0.22, 0.26, 0.98)),
        ]:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1.0, location=loc)
            po = bpy.context.active_object; po.name = f"M{mi}_{pname}"; po.scale = scl
            for p in po.data.polygons: p.use_smooth = True
            po.data.materials.append(mam_mat); po.parent = mroot

    # Atmospheric dawn savanna mist pass
    scene.view_layers[0].use_pass_mist = True
    scene.world.mist_settings.use_mist = True
    scene.world.mist_settings.start = 18.0
    scene.world.mist_settings.depth = 115.0
    scene.world.mist_settings.falloff = "QUADRATIC"


def attach_and_launch_hero_rock(scene, rig, rock, start_f=1, end_f=72):
    """
    Inspects the retargeted CMU mocap RightHand trajectory to find the exact peak-speed
    overhand release frame, locks HERO_ROCK_MASTER into the palm until that exact frame,
    and launches it along the hand's true 3D velocity vector + gravity + realistic spin!
    """
    hand_positions = {}
    for f in range(start_f, end_f + 1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        pb_h = rig.pose.bones["RightHand"]
        hand_mat = rig.matrix_world @ pb_h.matrix
        grip_pos = hand_mat @ Vector((0.0, 0.055, -0.025))
        hand_positions[f] = (grip_pos.copy(), hand_mat.to_quaternion().normalized())

    r_lo = max(start_f + 8, int(end_f * 0.40))
    r_hi = min(end_f - 14, int(end_f * 0.78))
    best_f = (r_lo + r_hi) // 2
    best_speed = -1.0
    for f in range(r_lo, r_hi):
        v_prev = (hand_positions[f][0] - hand_positions[f - 1][0]) * 24.0
        v_next = (hand_positions[f + 1][0] - hand_positions[f][0]) * 24.0
        speed = (v_prev + v_next).length * 0.5
        if hand_positions[f][0].z > 1.05 and speed > best_speed:
            best_speed = speed
            best_f = f

    p_rel, q_rel = hand_positions[best_f]
    v_hand = (hand_positions[best_f][0] - hand_positions[best_f - 2][0]) / (2.0 / 24.0)
    horiz = Vector((v_hand.x, v_hand.y, 0.0))
    if horiz.length < 0.8:
        horiz = Vector((0.0, -1.0, 0.0))
    horiz.normalize()
    speed_mag = max(14.0, min(21.0, v_hand.length * 1.45))
    elev_angle = max(math.radians(24.0), min(math.radians(34.0), math.atan2(max(2.0, v_hand.z), max(1.0, Vector((v_hand.x, v_hand.y, 0)).length))))
    v_launch = horiz * (speed_mag * math.cos(elev_angle)) + Vector((0.0, 0.0, speed_mag * math.sin(elev_angle)))

    print(f"Caveman Throw exact release frame: f={best_f} | p_rel=({p_rel.x:.2f},{p_rel.y:.2f},{p_rel.z:.2f}) | v_hand={v_hand.length:.1f} m/s -> v_launch=({v_launch.x:.1f},{v_launch.y:.1f},{v_launch.z:.1f})")

    for fbn in ("RightFingerBase", "RightHandFinger1", "RThumb"):
        if fbn in rig.pose.bones:
            pb = rig.pose.bones[fbn]
            pb.rotation_mode = "XYZ"
            for f in (start_f, best_f - 2, best_f, best_f + 4, end_f):
                curl = math.radians(42.0) if f <= best_f - 1 else (math.radians(15.0) if f == best_f else math.radians(-8.0))
                pb.rotation_euler = Euler((curl, 0.0, 0.0), "XYZ")
                pb.keyframe_insert("rotation_euler", frame=f)

    rock.rotation_mode = "QUATERNION"
    g = Vector((0.0, 0.0, -9.81))
    spin_axis = horiz.cross(Vector((0, 0, 1))).normalized()

    for f in range(start_f, end_f + 1):
        if f <= best_f:
            pos, quat = hand_positions[f]
            rock.location = pos
            rock.rotation_quaternion = quat
        else:
            dt = (f - best_f) / 24.0
            rock.location = p_rel + v_launch * dt + 0.5 * g * (dt * dt)
            spin_q = Euler(spin_axis * (dt * 15.0), "XYZ").to_quaternion()
            rock.rotation_quaternion = (spin_q @ q_rel).normalized()
        rock.keyframe_insert("location", frame=f)
        rock.keyframe_insert("rotation_quaternion", frame=f)

    return best_f, p_rel, v_launch


def setup_hero_throw_camera(scene, rig, rock, release_f, p_rel, v_launch, start_f=1, end_f=72):
    """
    Crisp, steady 35mm f/3.2 cinema crane camera at a 3/4 FRONT-RIGHT angle (NEVER from behind!):
    - Holds face + torso + striding legs + throwing hand + pale grey rock sharp at release_f
      (zero violent whip-pan blur!), then gracefully tracks the climbing rock into the golden dawn sky!
    """
    scene.frame_set(release_f)
    bpy.context.view_layer.update()
    hips_pos = (rig.matrix_world @ rig.pose.bones["Hips"].matrix).to_translation()

    fwd = Vector((v_launch.x, v_launch.y, 0.0)).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()

    cam_base = hips_pos + fwd * 2.80 + right * 2.15 + Vector((0.0, 0.0, 0.28))
    cam_end = hips_pos + fwd * 3.35 + right * 1.95 + Vector((0.0, 0.0, 0.65))

    target = bpy.data.objects.new("CamTarget_Throw", None)
    scene.collection.objects.link(target)

    cd = bpy.data.cameras.new("Cam_S03_35mm")
    cd.lens = 35.0
    cd.sensor_width = 36.0
    cd.clip_start = 0.05
    cd.clip_end = 1000.0
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    cd.dof.aperture_fstop = 3.2
    cd.dof.aperture_blades = 7

    co = bpy.data.objects.new("Cam_S03_35mm", cd)
    scene.collection.objects.link(co)
    scene.camera = co

    tt = co.constraints.new("TRACK_TO")
    tt.target = target
    tt.track_axis = "TRACK_NEGATIVE_Z"
    tt.up_axis = "UP_Y"

    raw_tgts = {}
    for f in range(start_f, end_f + 1):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        h_p = (rig.matrix_world @ rig.pose.bones["Head"].matrix).to_translation()
        r_p = rock.location.copy()
        if f <= release_f + 4:
            raw_tgts[f] = h_p.lerp(r_p, 0.20) + Vector((0, 0, -0.22))
        else:
            u_p = min(1.0, (f - (release_f + 4)) / 20.0)
            s_p = u_p * u_p * (3.0 - 2.0 * u_p)
            base_t = h_p.lerp(r_p, 0.20) + Vector((0, 0, -0.22))
            raw_tgts[f] = base_t.lerp(r_p, s_p)

    tgts = [raw_tgts[f] for f in range(start_f, end_f + 1)]
    for _ in range(4):
        sm = [tgts[0]]
        for i in range(1, len(tgts) - 1):
            sm.append(tgts[i] * 0.5 + (tgts[i - 1] + tgts[i + 1]) * 0.25)
        sm.append(tgts[-1])
        tgts = sm

    for idx, f in enumerate(range(start_f, end_f + 1)):
        u = (f - start_f) / max(1.0, float(end_f - start_f))
        pos = cam_base.lerp(cam_end, u * u * (3.0 - 2.0 * u))
        pos.z += 0.02 * math.sin(u * math.pi * 2.2)
        co.location = pos
        co.keyframe_insert("location", frame=f)
        target.location = tgts[idx]
        target.keyframe_insert("location", frame=f)

    return co, fwd


def build_scene(samples=96, res_scale=100, hair_detail=0.85, enable_cloth=False, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=96)
    scene.render.motion_blur_shutter = 0.42
    setup_compositor_film_grain(scene)

    # Build real Caveman on native 'cmu_mb' rig + grounded CMU mocap athletic throw ('111_33.bvh' — zero leg kick!)
    caveman = build_caveman(hair_detail=hair_detail, enable_cloth=enable_cloth, rig_type="cmu_mb")
    rig = caveman["rig"]

    muted = []
    for obj in (caveman["body"], caveman["hide"]):
        if obj:
            for m in obj.modifiers:
                if m.type in ("PARTICLE_SYSTEM", "SUBSURF", "SOLIDIFY", "CLOTH", "COLLISION") and m.show_viewport:
                    m.show_viewport = False
                    muted.append(m)

    bvh_path = os.path.join(ASSETS_ROOT, "mocap", "111_33.bvh")
    retarget_bvh_to_cmu_rig(
        rig,
        bvh_path=bvh_path,
        bvh_start_frame=110,  # planted stance -> weight shift -> hip turn -> overhand release ~f62 -> soaring arc!
        out_start_frame=1,
        out_frame_count=96,
        speed_mult=0.45,
        yaw_offset_deg=0.0,
        ground_z=0.0,
        sole_offset=0.055,
        smooth_passes=1,
    )

    # Canonical HERO_ROCK_MASTER locked in hand until exact release frame, then ballistic!
    rock = build_hero_rock("HERO_ROCK_MASTER")
    release_f, p_rel, v_launch = attach_and_launch_hero_rock(scene, rig, rock, start_f=1, end_f=96)

    # Hero 3/4 FRONT camera + dawn savanna world & grass
    _, fwd = setup_hero_throw_camera(scene, rig, rock, release_f, p_rel, v_launch, start_f=1, end_f=96)
    build_savanna_environment(scene, fwd)

    for m in muted:
        m.show_viewport = True

    # Bake cloth sim if enabled
    if enable_cloth:
        scene.frame_set(1)
        bpy.ops.ptcache.bake_all(bake=True)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
        print(f"Saved S03 scene: {save_blend}")

    return scene, release_f


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--res-scale", type=int, default=100)
    ap.add_argument("--hair-detail", type=float, default=0.85)
    ap.add_argument("--cloth", action="store_true")
    ap.add_argument("--frames", type=str, default="20,42,50")
    ap.add_argument("--out-dir", type=str, default="/home/antigravity/raycoding1-collab/Change-/renders/step2_qc/s03")
    ap.add_argument("--save-blend", type=str, default="")
    args = ap.parse_args(argv)

    os.makedirs(args.out_dir, exist_ok=True)
    scene, release_f = build_scene(
        samples=args.samples,
        res_scale=args.res_scale,
        hair_detail=args.hair_detail,
        enable_cloth=args.cloth,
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
        out_path = os.path.join(args.out_dir, f"s03_f{f:04d}.png")
        scene.render.filepath = out_path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        print(f"S03 frame {f:04d}: {dt:.1f}s | peak_rss={rss_mb:.0f} MB -> {out_path}")


if __name__ == "__main__":
    main()
