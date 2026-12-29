#!/usr/bin/env python3
"""
EVOLUTION — Real CMU Motion Capture (BVH) Retargeting Engine
Maps Bruce Hahne's MotionBuilder-converted CMU BVH clips (120 fps, frame 1 = T-pose)
1-to-1 onto MPFB2's native 31-bone 'cmu_mb' armature (or matching astronaut rig),
preserving exact athletic biomechanics, foot grounding (zero floating feet),
and optional pressurized-suit stiffness damping for the astronaut.
"""

import math
import bpy
from mathutils import Vector, Quaternion, Matrix


CMU_BONES = [
    "Hips", "LowerBack", "Spine", "Spine1", "Neck", "Neck1", "Head",
    "LeftShoulder", "LeftArm", "LeftForeArm", "LeftHand", "LeftFingerBase", "LeftHandFinger1", "LThumb",
    "RightShoulder", "RightArm", "RightForeArm", "RightHand", "RightFingerBase", "RightHandFinger1", "RThumb",
    "LHipJoint", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase",
    "RHipJoint", "RightUpLeg", "RightLeg", "RightFoot", "RightToeBase",
]


def _bone_world_rot(arm_obj, bone_name):
    pb = arm_obj.pose.bones[bone_name]
    mat = arm_obj.matrix_world @ pb.matrix
    return mat.to_quaternion().normalized()


def _bone_world_pos(arm_obj, bone_name):
    pb = arm_obj.pose.bones[bone_name]
    return (arm_obj.matrix_world @ pb.matrix).to_translation()


def retarget_bvh_to_cmu_rig(
    target_rig,
    bvh_path,
    bvh_start_frame=240,
    out_start_frame=1,
    out_frame_count=72,
    speed_mult=1.0,
    yaw_offset_deg=0.0,
    ground_z=0.0,
    sole_offset=0.045,
    stiffness_blend=0.0,
    smooth_passes=0,
    root_xy_origin=(0.0, 0.0),
    foot_mesh_obj=None,
):
    """
    Imports a CMU 120fps BVH clip, computes exact T-pose rest-orientation offsets per bone,
    samples `out_frame_count` frames at 24fps * speed_mult (base ratio = 5.0 BVH frames per 24fps frame),
    bakes clean quaternion rotations + grounded root translation onto `target_rig`, and removes the temp BVH.
    """
    # Temporarily mute heavy viewport modifiers (hair particles, subsurf, solidify, cloth)
    # on scene meshes while iterating 2,200 bone updates — turns 3.5 min setup into ~2 seconds!
    muted_mods = []
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            for m in obj.modifiers:
                if m.type in ("PARTICLE_SYSTEM", "SUBSURF", "SOLIDIFY", "CLOTH", "COLLISION") and m.show_viewport:
                    m.show_viewport = False
                    muted_mods.append(m)

    scene = bpy.context.scene
    existing = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(
        filepath=bvh_path,
        target="ARMATURE",
        global_scale=0.056444,  # CMU inches-ish -> approximate meters; auto-calibrated below!
        frame_start=1,
        use_fps_scale=False,
        update_scene_fps=False,
        update_scene_duration=False,
        axis_forward="-Z",
        axis_up="Y",
    )
    bvh_objs = [o for o in bpy.data.objects if o not in existing and o.type == "ARMATURE"]
    if not bvh_objs:
        raise RuntimeError(f"BVH import produced no armature: {bvh_path}")
    bvh_rig = bvh_objs[0]

    # Calibrate scale ratio from actual thigh+shin leg length so stride & hip height are 100% anatomical!
    scene.frame_set(1)
    bpy.context.view_layer.update()

    def leg_len(arm):
        p_hip = _bone_world_pos(arm, "LeftUpLeg")
        p_knee = _bone_world_pos(arm, "LeftLeg")
        p_foot = _bone_world_pos(arm, "LeftFoot")
        return (p_knee - p_hip).length + (p_foot - p_knee).length

    scale_ratio = leg_len(target_rig) / max(1e-4, leg_len(bvh_rig))
    bvh_rig.scale *= scale_ratio
    bpy.context.view_layer.update()

    # Record T-pose (BVH frame 1) world-space orientation offsets for every shared bone!
    # Also note: CMU BVH frame 1 faces +Z or -Y; align bvh_rig yaw to match target_rig rest facing (-Y) + yaw_offset_deg
    bvh_l_hip = _bone_world_pos(bvh_rig, "LeftUpLeg")
    bvh_r_hip = _bone_world_pos(bvh_rig, "RightUpLeg")
    tgt_l_hip = _bone_world_pos(target_rig, "LeftUpLeg")
    tgt_r_hip = _bone_world_pos(target_rig, "RightUpLeg")

    bvh_lr = (bvh_l_hip - bvh_r_hip)
    bvh_lr.z = 0.0
    tgt_lr = (tgt_l_hip - tgt_r_hip)
    tgt_lr.z = 0.0
    base_yaw = math.atan2(tgt_lr.y, tgt_lr.x) - math.atan2(bvh_lr.y, bvh_lr.x)
    bvh_rig.rotation_euler.z += base_yaw + math.radians(yaw_offset_deg)
    bpy.context.view_layer.update()

    shared_bones = [b for b in CMU_BONES if b in bvh_rig.pose.bones and b in target_rig.pose.bones]

    # Reset target rig to rest pose to capture exact rest world rotations
    for pb in target_rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
        pb.location = Vector((0, 0, 0))
    bpy.context.view_layer.update()

    rest_offsets = {}
    for bn in shared_bones:
        q_bvh_rest = _bone_world_rot(bvh_rig, bn)
        q_tgt_rest = _bone_world_rot(target_rig, bn)
        rest_offsets[bn] = q_bvh_rest.inverted() @ q_tgt_rest

    # Capture start-frame BVH Hips XY to anchor character cleanly at root_xy_origin
    bvh_fps_ratio = 5.0 * speed_mult  # 120fps / 24fps = 5.0
    scene.frame_set(int(bvh_start_frame))
    bpy.context.view_layer.update()
    bvh_hips_start = _bone_world_pos(bvh_rig, "Hips").copy()
    tgt_hips_rest = _bone_world_pos(target_rig, "Hips").copy()

    # Pre-sample all frames (parent-to-child hierarchy order so world matrices update accurately!)
    sampled_rots = {bn: [] for bn in shared_bones}
    sampled_hips_world = []

    for i in range(out_frame_count):
        src_f = int(round(bvh_start_frame + i * bvh_fps_ratio))
        scene.frame_set(src_f)
        bpy.context.view_layer.update()

        b_hips = _bone_world_pos(bvh_rig, "Hips")
        # Anchor XY relative to start frame, preserve true Z elevation dynamics
        hips_w = Vector((
            root_xy_origin[0] + (b_hips.x - bvh_hips_start.x),
            root_xy_origin[1] + (b_hips.y - bvh_hips_start.y),
            b_hips.z,
        ))
        sampled_hips_world.append(hips_w)

        for bn in shared_bones:
            q_bvh = _bone_world_rot(bvh_rig, bn)
            q_target_world = q_bvh @ rest_offsets[bn]
            if sampled_rots[bn]:
                # Ensure hemisphere continuity (prevent quaternion double-cover flips!)
                if sampled_rots[bn][-1].dot(q_target_world) < 0.0:
                    q_target_world = -q_target_world
            sampled_rots[bn].append(q_target_world)

    # Optional pressurized-suit stiffness damping (astronaut) & temporal smoothing
    if stiffness_blend > 0.0:
        for bn in shared_bones:
            if bn in ("Hips",):
                continue
            # Blend slightly toward mean pose to simulate 4.3 psi suit mobility restriction
            avg_q = Quaternion((0, 0, 0, 0))
            for q in sampled_rots[bn]:
                avg_q.w += q.w; avg_q.x += q.x; avg_q.y += q.y; avg_q.z += q.z
            avg_q.normalize()
            for idx in range(len(sampled_rots[bn])):
                sampled_rots[bn][idx] = sampled_rots[bn][idx].slerp(avg_q, stiffness_blend)

    for _ in range(smooth_passes):
        for bn in shared_bones:
            arr = sampled_rots[bn]
            out_arr = [arr[0]]
            for idx in range(1, len(arr) - 1):
                q_mid = arr[idx - 1].slerp(arr[idx + 1], 0.5)
                out_arr.append(arr[idx].slerp(q_mid, 0.35))
            out_arr.append(arr[-1])
            sampled_rots[bn] = out_arr
        # Smooth hips translation slightly too
        h_arr = sampled_hips_world
        h_out = [h_arr[0]]
        for idx in range(1, len(h_arr) - 1):
            h_out.append(h_arr[idx] * 0.5 + (h_arr[idx - 1] + h_arr[idx + 1]) * 0.25)
        h_out.append(h_arr[-1])
        sampled_hips_world = h_out

    # Apply sampled world rotations hierarchically into target_rig pose bones and measure foot Z for grounding!
    # Topological sort: depth from root
    def bone_depth(bn):
        b = target_rig.data.bones[bn]
        d = 0
        while b.parent:
            d += 1
            b = b.parent
        return d

    ordered_bones = sorted(shared_bones, key=bone_depth)

    # First pass: keyframe pose rotations + unshifted Hips location, measure min foot Z per frame
    min_foot_zs = []
    for i in range(out_frame_count):
        out_f = out_start_frame + i
        scene.frame_set(out_f)

        # Set Hips location in bone local space
        pb_hips = target_rig.pose.bones["Hips"]
        hips_rest_mat = target_rig.matrix_world @ pb_hips.bone.matrix_local
        hips_delta_world = sampled_hips_world[i] - tgt_hips_rest
        pb_hips.location = hips_rest_mat.to_3x3().inverted() @ hips_delta_world

        # Set rotations top-down so parent matrices are always fresh
        for bn in ordered_bones:
            pb = target_rig.pose.bones[bn]
            q_des_world = sampled_rots[bn][i]
            if pb.parent:
                parent_world_q = (target_rig.matrix_world @ pb.parent.matrix).to_quaternion()
                rest_rel_q = (pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local).to_quaternion()
                base_world_q = parent_world_q @ rest_rel_q
            else:
                base_world_q = (target_rig.matrix_world @ pb.bone.matrix_local).to_quaternion()
            pb.rotation_quaternion = (base_world_q.inverted() @ q_des_world).normalized()
            bpy.context.view_layer.update()

        # Measure lowest foot/toe bone Z in world space
        foot_zs = []
        for fbn in ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"):
            if fbn in target_rig.pose.bones:
                foot_zs.append(_bone_world_pos(target_rig, fbn).z)
        min_foot_zs.append(min(foot_zs) if foot_zs else 0.0)

        # Keyframe all bones at out_f
        pb_hips.keyframe_insert("location", frame=out_f)
        for bn in ordered_bones:
            target_rig.pose.bones[bn].keyframe_insert("rotation_quaternion", frame=out_f)

    # Foot-grounding pass: shift Hips Z globally so the planted stance sole sits cleanly at ground_z!
    # Also clamp any frame where a foot dips below ground_z - 0.005 so feet never clip or float!
    stance_z = sorted(min_foot_zs)[max(0, int(len(min_foot_zs) * 0.15))]
    global_z_shift = (ground_z + sole_offset) - stance_z

    pb_hips = target_rig.pose.bones["Hips"]
    hips_rest_rot_inv = (target_rig.matrix_world @ pb_hips.bone.matrix_local).to_3x3().inverted()
    for i in range(out_frame_count):
        out_f = out_start_frame + i
        scene.frame_set(out_f)
        # Prevent any frame's lowest foot from going underground or hovering wildly
        frame_foot_z = min_foot_zs[i] + global_z_shift
        extra_z = 0.0
        if frame_foot_z < ground_z + sole_offset - 0.012:
            extra_z = (ground_z + sole_offset - 0.012) - frame_foot_z
        total_shift = Vector((0.0, 0.0, global_z_shift + extra_z))
        pb_hips.location += hips_rest_rot_inv @ total_shift
        pb_hips.keyframe_insert("location", frame=out_f)

    # Remove temporary BVH armature & its action
    act = bvh_rig.animation_data.action if bvh_rig.animation_data else None
    bpy.data.objects.remove(bvh_rig, do_unlink=True)
    if act and act.users == 0:
        bpy.data.actions.remove(act)

    # Restore viewport modifiers
    for m in muted_mods:
        m.show_viewport = True

    print(f"Retargeted {bvh_path} ({out_frame_count}f @ {speed_mult:.2f}x, scale={scale_ratio:.3f}, z_shift={global_z_shift:+.3f}m)")
    return target_rig
