#!/usr/bin/env python3
"""
EVOLUTION — Deterministic Asset Fetcher (CC0 / CC-BY 3.0 / Public Domain / CMU Mocap)
Downloads & caches all required freely-licensed assets on GitHub Actions runners
(or local dev VM) and installs MPFB2 v2.0.18 + MakeHuman CC0 system assets into Blender 4.2.
"""

import argparse
import json
import os
import subprocess
import urllib.request
import zipfile

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS_ROOT = os.path.join(REPO_ROOT, "assets", "downloads")


def dl(url, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        return
    print(f"Downloading {url} -> {dst}", flush=True)
    req = urllib.request.Request(url, headers={"User-Agent": "EvolutionFilmPipeline/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r, open(dst, "wb") as f:
        while True:
            chunk = r.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "EvolutionFilmPipeline/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def fetch_polyhaven_hdri(slug):
    dst = os.path.join(ASSETS_ROOT, "hdris", f"{slug}_4k.exr")
    if os.path.exists(dst) and os.path.getsize(dst) > 10000:
        return
    files = get_json(f"https://api.polyhaven.com/files/{slug}")
    dl(files["hdri"]["4k"]["exr"]["url"], dst)


def fetch_polyhaven_model(slug):
    out_dir = os.path.join(ASSETS_ROOT, "models", slug)
    gltf_dst = os.path.join(out_dir, f"{slug}.gltf")
    if os.path.exists(gltf_dst) and os.path.getsize(gltf_dst) > 500:
        return
    files = get_json(f"https://api.polyhaven.com/files/{slug}")
    gltf = files["gltf"]["2k"]["gltf"]
    dl(gltf["url"], gltf_dst)
    for rel, info in gltf.get("include", {}).items():
        dl(info["url"], os.path.join(out_dir, rel))


def fetch_polyhaven_tex(slug):
    out_dir = os.path.join(ASSETS_ROOT, "textures", slug)
    if os.path.exists(os.path.join(out_dir, f"{slug}_Diffuse.jpg")):
        return
    files = get_json(f"https://api.polyhaven.com/files/{slug}")
    for ch in ["Diffuse", "nor_gl", "Rough", "Displacement"]:
        if ch in files and "2k" in files[ch]:
            fmt = "jpg" if "jpg" in files[ch]["2k"] else list(files[ch]["2k"].keys())[0]
            dl(files[ch]["2k"][fmt]["url"], os.path.join(out_dir, f"{slug}_{ch}.{fmt}"))


def ensure_mpfb2(blender_bin):
    mpfb_zip = os.path.join(ASSETS_ROOT, "mpfb2", "mpfb_ext.zip")
    sys_zip = os.path.join(ASSETS_ROOT, "mpfb2", "makehuman_system_assets.zip")

    if not os.path.exists(mpfb_zip):
        dl(
            "https://extensions.blender.org/download/sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/add-on-mpfb-v2.0.18.zip",
            mpfb_zip,
        )
    if not os.path.exists(sys_zip):
        dl(
            "https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip",
            sys_zip,
        )

    ext_dir = os.path.expanduser("~/.config/blender/4.2/extensions/user_default/mpfb")
    if not os.path.exists(ext_dir):
        subprocess.run(
            [blender_bin, "--command", "extension", "install-file", "-r", "user_default", "--enable", mpfb_zip],
            check=True,
        )

    user_data = os.path.expanduser("~/.config/blender/4.2/extensions/.user/user_default/mpfb/data")
    if not os.path.exists(os.path.join(user_data, "skins")):
        os.makedirs(user_data, exist_ok=True)
        with zipfile.ZipFile(sys_zip, "r") as zf:
            zf.extractall(user_data)
    print("MPFB2 + MakeHuman CC0 System Assets ready.", flush=True)


def fetch_for_shot(shot, blender_bin):
    s = shot.upper()
    all_flag = s in ("ALL", "FULL")

    # Canonical hero rock scan (used in S01, S03, S04, S12, S13, S14)
    if all_flag or s in ("S01", "S03", "S04", "S12", "S13", "S14"):
        fetch_polyhaven_model("boulder_01")

    # Caveman shots (MPFB2 + Lee Perry-Smith 4K pore/spec + Dawn PureSky + Leather/Grass)
    if all_flag or s in ("S01", "S02", "S03", "S14"):
        ensure_mpfb2(blender_bin)
        base_lps = "https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/models/gltf/LeePerrySmith"
        for fn in ["Infinite-Level_02_Disp_NoSmoothUV-4096.jpg", "Map-SPEC.jpg", "LeePerrySmith_License.txt"]:
            dl(f"{base_lps}/{fn}", os.path.join(ASSETS_ROOT, "scans", fn))
        fetch_polyhaven_hdri("qwantani_dawn_puresky")
        fetch_polyhaven_tex("brown_leather")
        fetch_polyhaven_tex("aerial_grass_rock")

    if all_flag or s == "S03":
        dl("https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/111/111_33.bvh",
           os.path.join(ASSETS_ROOT, "mocap", "111_33.bvh"))

    if all_flag or s == "S04":
        fetch_polyhaven_hdri("kloofendal_48d_partly_cloudy_puresky")
        fetch_polyhaven_tex("aerial_grass_rock")
        fetch_polyhaven_tex("sandstone_blocks_05")
        fetch_polyhaven_tex("wood_planks_grey")
        fetch_polyhaven_tex("brown_leather")

    if all_flag or s == "S05":
        fetch_polyhaven_hdri("overcast_soil_puresky")
        fetch_polyhaven_tex("aerial_grass_rock")
        fetch_polyhaven_tex("castle_brick_02_red")
        fetch_polyhaven_tex("wood_planks_grey")

    if all_flag or s == "S06":
        fetch_polyhaven_hdri("kloppenheim_02_puresky")
        fetch_polyhaven_tex("wood_planks_grey")

    if all_flag or s in ("S07", "S08", "T5"):
        fetch_polyhaven_hdri("bloem_train_track_cloudy")
        fetch_polyhaven_tex("brick_4")
    if all_flag or s in ("S08", "T5"):
        fetch_polyhaven_hdri("wasteland_clouds_puresky")

    if all_flag or s == "S09":
        fetch_polyhaven_hdri("kloofendal_48d_partly_cloudy_puresky")
        fetch_polyhaven_hdri("moonless_golf")
        fetch_polyhaven_tex("asphalt_02")

    if all_flag or s == "S12":
        ensure_mpfb2(blender_bin)
        dl("https://raw.githubusercontent.com/nasa/NASA-3D-Resources/master/3D%20Models/Astronaut/Astronaut.glb",
           os.path.join(ASSETS_ROOT, "nasa", "Astronaut.glb"))
        dl("https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/124/124_12.bvh",
           os.path.join(ASSETS_ROOT, "mocap", "124_12.bvh"))
        fetch_polyhaven_tex("aerial_rocks_02")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", default="ALL")
    ap.add_argument("--blender", default=os.path.expanduser("~/tools/blender-4.2.9-linux-x64/blender"))
    args = ap.parse_args()
    fetch_for_shot(args.shot, args.blender)
    print(f"Assets ready for {args.shot}.")


if __name__ == "__main__":
    main()
