#!/usr/bin/env python3
"""
EVOLUTION — Resumable GitHub Actions CPU Cycles Render Worker (All 15 Shots)
- Checks GitHub Release (`--release-tag`) for completed chunk archives and SKIPS finished chunks!
- Renders missing frames in a single persistent Blender 4.2.9 LTS Cycles CPU session.
- Verifies every rendered PNG is valid and uploads chunk archive idempotently (`--clobber`).
"""

import argparse
import json
import os
import subprocess
import tarfile
import time

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

SHOT_SCRIPTS = {
    "S01": "scripts/shots/build_s01_savanna_pickup.py",
    "S02": "scripts/shots/build_s02_caveman_closeup.py",
    "S03": "scripts/shots/build_s03_caveman_throw.py",
    "S04": "scripts/shots/build_s04_ancient_spear.py",
    "S05": "scripts/shots/build_s05_medieval_arrow.py",
    "S06": "scripts/shots/build_s06_naval_cannonball.py",
    "S07": "scripts/shots/build_s07_industrial_bullet.py",
    "S08": "scripts/shots/build_s08_prop_fighter.py",
    "S09": "scripts/shots/build_s09_rocket_and_jet.py",
    "S10": "scripts/shots/build_s10_moon_rocket.py",
    "S11": "scripts/shots/build_s11_starship_jump.py",
    "S12": "scripts/shots/build_s12_astronaut_throw.py",
    "S13": "scripts/shots/build_s13_shooting_star.py",
    "S14": "scripts/shots/build_s14_savanna_loop.py",
    "S15": "scripts/shots/build_s15_title.py",
}


def ensure_release(tag):
    r = subprocess.run(["gh", "release", "view", tag], capture_output=True, text=True)
    if r.returncode != 0:
        subprocess.run(
            ["gh", "release", "create", tag, "--title", f"EVOLUTION Film ({tag})", "--notes", "Automated resumable 1920x804 Cycles CPU render archive."],
            check=False,
        )


def list_existing_assets(tag):
    r = subprocess.run(["gh", "release", "view", tag, "--json", "assets"], capture_output=True, text=True)
    if r.returncode != 0:
        return set()
    data = json.loads(r.stdout)
    return {a["name"] for a in data.get("assets", [])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--blender", required=True)
    ap.add_argument("--shot", required=True)
    ap.add_argument("--start", type=int, required=True)
    ap.add_argument("--end", type=int, required=True)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--quality", default="final")
    ap.add_argument("--release-tag", required=True)
    ap.add_argument("--soft-timeout-min", type=int, default=285)
    ap.add_argument("--max-ram-mb", type=int, default=12000)
    args = ap.parse_args()

    t_start = time.time()
    shot = args.shot.upper()
    script_path = os.path.join(REPO_ROOT, SHOT_SCRIPTS[shot])
    res_scale = 50 if args.quality.lower() == "preview" else 100

    ensure_release(args.release_tag)
    existing = list_existing_assets(args.release_tag)

    chunk_archive = f"{shot.lower()}_f{args.start:04d}_{args.end:04d}.tar.gz"
    if chunk_archive in existing:
        print(f"SKIP: Chunk archive {chunk_archive} already exists in release {args.release_tag}!", flush=True)
        return

    out_dir = os.path.join(REPO_ROOT, "renders", shot.lower())
    os.makedirs(out_dir, exist_ok=True)

    frames = list(range(args.start, args.end + 1))
    frames_arg = ",".join(str(f) for f in frames)
    cmd = [
        args.blender, "--background", "--python-exit-code", "1", "--python", script_path, "--",
        "--samples", str(args.samples),
        "--res-scale", str(res_scale),
        "--frames", frames_arg,
        "--out-dir", out_dir,
    ]
    if shot == "S03":
        cmd.append("--cloth")

    print("Running:", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)

    # Verify all rendered frames are valid non-empty PNGs (dark title/black-cut frames can be ~8 KB in 16-bit PNG)
    min_bytes = 2000 if shot in ("S11", "S15") else 15000
    rendered_files = []
    for f in frames:
        fpath = os.path.join(out_dir, f"{shot.lower()}_f{f:04d}.png")
        if not os.path.exists(fpath) or os.path.getsize(fpath) < min_bytes:
            raise RuntimeError(f"Missing or corrupt frame output: {fpath} (size={os.path.getsize(fpath) if os.path.exists(fpath) else -1})")
        rendered_files.append(fpath)

    archive_path = os.path.join(out_dir, chunk_archive)
    with tarfile.open(archive_path, "w:gz") as tf:
        for fp in rendered_files:
            tf.add(fp, arcname=os.path.basename(fp))

    # Retry upload up to 3 times in case of parallel GitHub Release API contention
    for attempt in range(1, 4):
        r = subprocess.run(["gh", "release", "upload", args.release_tag, archive_path, "--clobber"])
        if r.returncode == 0:
            break
        print(f"Upload retry {attempt}/3 for {chunk_archive}...", flush=True)
        time.sleep(5 * attempt)
    else:
        raise RuntimeError(f"Failed to upload {chunk_archive} after 3 attempts")

    elapsed_min = (time.time() - t_start) / 60.0
    print(f"Uploaded {chunk_archive} ({len(rendered_files)} frames) in {elapsed_min:.1f} min.", flush=True)


if __name__ == "__main__":
    main()
