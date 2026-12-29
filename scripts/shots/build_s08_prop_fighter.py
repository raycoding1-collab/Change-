#!/usr/bin/env python3
"""
EVOLUTION — Shot S08: Early Aviation Prop Fighter (108 frames = 4.5s @ 24 fps)
85mm -> 28mm continuous booming crane sweeping around our WWII propeller fighter bursting
out of pressurized locomotive steam & sunlit cumulus clouds!

Physical Transition T5 (f01..f28):
- Bullet enters towering steam bank -> copper-brass jacket splits along seams and peels outward
  into sculpted elliptical WWII fighter wings, tailplane, canopy & spinning 3-blade propeller.
- f29..f108: Fighter bursts upward out of bright sunlit cumulus cloud deck into crisp azure sky,
  banking dynamically past an early wooden biplane and a colossal silver rigid airship, climbing
  toward blinding high-altitude sun glare at f96..f108 (entry into T6a)!
"""

import math
import os
import sys
import bpy
from mathutils import Vector

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.shots.build_t5_bullet_to_fighter import (
    _smoothstep, build_transforming_hero, build_continuous_world_t5,
)
from scripts.shots.film_common import (
    configure_cycles_film, setup_compositor_film, run_shot_cli,
)


def build_scene(samples=88, res_scale=100, save_blend=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_cycles_film(scene, samples=samples, res_scale=res_scale, start_f=1, end_f=108, exposure=0.02)
    scene.cycles.volume_step_rate = 5.5
    scene.cycles.volume_max_steps = 64
    setup_compositor_film(scene, glare_thresh=1.4, glare_mix=-0.78)

    # Reuse our QC-verified lathed bullet -> sculpted WWII fighter + continuous steam/cloud/biplane/airship world,
    # timed cleanly across 108 frames (f1..26 steam morph -> f27..108 soaring cloud-burst climb past biplane & airship!)
    hero_root = build_transforming_hero(scene, start_f=1, end_f=108)
    build_continuous_world_t5(scene, start_f=1, end_f=108)

    # Smooth 85mm -> 28mm forward-looking chase camera so industrial city stays strictly behind steam wall!
    target = bpy.data.objects.new("CamTarget_S08", None); scene.collection.objects.link(target)
    cd = bpy.data.cameras.new("Cam_S08_Aviation")
    cd.sensor_width = 36.0; cd.clip_start = 0.01; cd.clip_end = 2500.0
    cd.dof.use_dof = True; cd.dof.focus_object = target; cd.dof.aperture_blades = 7
    co = bpy.data.objects.new("Cam_S08_Aviation", cd); scene.collection.objects.link(co); scene.camera = co
    tt = co.constraints.new("TRACK_TO"); tt.target = target; tt.track_axis = "TRACK_NEGATIVE_Z"; tt.up_axis = "UP_Y"

    for f in range(1, 109):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        hp = hero_root.location.copy()
        m = _smoothstep(16.0, 44.0, float(f))
        u_sky = _smoothstep(44.0, 108.0, float(f))
        cd.lens = 85.0 * (1.0 - m) + 28.0 * m
        cd.keyframe_insert("lens", frame=f)
        cd.dof.aperture_fstop = 2.4 * (1.0 - m) + 4.8 * m
        cd.dof.keyframe_insert("aperture_fstop", frame=f)

        off_macro = Vector((-1.55, 0.85, 0.12))
        off_climb = Vector((6.6, -5.8, 2.4)).lerp(Vector((-5.2, -7.2, 1.6)), u_sky)
        cam_pos = hp + off_macro.lerp(off_climb, m)
        cam_pos.z += math.sin(f * 0.9) * 0.06 * math.sin(m * math.pi)
        co.location = cam_pos
        co.keyframe_insert("location", frame=f)

        tgt_off = Vector((0.0, 0.12, 0.01)).lerp(Vector((-0.5, 2.4, 0.55)), m)
        target.location = hp + tgt_off
        target.keyframe_insert("location", frame=f)

    if save_blend:
        os.makedirs(os.path.dirname(save_blend), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=save_blend)
    return scene


if __name__ == "__main__":
    run_shot_cli("S08", build_scene, default_frames="24,62,98")
