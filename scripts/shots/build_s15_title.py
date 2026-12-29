#!/usr/bin/env python3
"""
EVOLUTION — Shot S15: Cut to Black & Title Card (32 frames = 1.33s @ 24 fps)
1920x804 native CinemaScope. Hard cut to pure black on caveman grip closing -> clean tracked
'E V O L U T I O N' title fades smoothly in and out to black for seamless looping back to S01.
"""

import os
import sys
import bpy
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.shots.film_common import configure_cycles_film, smoothstep, run_shot_cli


def build_scene(samples=32, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=32, exposure=0.0)
    scene.render.use_motion_blur = False

    # Pure deep cinema black world
    w = bpy.data.worlds.new("TitleBlackWorld")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.0

    # Clean CinemaScope tracked 3D title typography
    bpy.ops.object.text_add(location=(0.0, 0.0, 0.0))
    txt = bpy.context.active_object
    txt.name = "Title_EVOLUTION"
    txt.data.body = "EVOLUTION"
    txt.data.align_x = "CENTER"
    txt.data.align_y = "CENTER"
    txt.data.space_character = 2.05
    txt.data.size = 0.68
    txt.data.extrude = 0.008
    txt.rotation_euler = (1.5707963, 0.0, 0.0)

    mat = bpy.data.materials.new("MAT_Title_Ivory")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.94, 0.91, 0.85, 1.0)
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    txt.data.materials.append(mat)

    # f1..5 pure black beat -> f6..12 crisp fade in -> f13..24 dignified hold -> f25..30 fade out -> f31..32 pure black
    for f in range(1, 33):
        fade_in = smoothstep(5.0, 12.0, float(f))
        fade_out = 1.0 - smoothstep(24.0, 30.0, float(f))
        em.inputs["Strength"].default_value = 1.45 * fade_in * fade_out
        em.inputs["Strength"].keyframe_insert("default_value", frame=f)

    cd = bpy.data.cameras.new("Cam_S15_Title")
    cd.lens = 50.0
    cd.sensor_width = 36.0
    co = bpy.data.objects.new("Cam_S15_Title", cd)
    scene.collection.objects.link(co)
    scene.camera = co
    co.location = (0.0, -10.0, 0.0)
    co.rotation_euler = (1.5707963, 0.0, 0.0)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


if __name__ == "__main__":
    run_shot_cli("S15", build_scene, default_frames="16")
