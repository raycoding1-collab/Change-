#!/usr/bin/env python3
"""
EVOLUTION — Shot S14: Savanna Loop Match-Frame (28 frames = 1.17s @ 24 fps)
Pixel-locked identical environment, camera, grass, dawn mist, mammoths & caveman hand as S01!
Cooled HERO_ROCK_MASTER drops softly into the exact S01 grass patch and the hand closes around it.
"""

import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.shots.build_s01_savanna_pickup import build_savanna_macro_scene
from scripts.shots.film_common import run_shot_cli


def build_scene(samples=88, res_scale=100, save_blend=None):
    return build_savanna_macro_scene(samples=samples, res_scale=res_scale, loop_mode=True, save_blend=save_blend)


if __name__ == "__main__":
    run_shot_cli("S14", build_scene, default_frames="6,26")
