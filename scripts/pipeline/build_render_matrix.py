#!/usr/bin/env python3
"""
EVOLUTION — Full 60-Second (1,440 Frames @ 24 fps) GitHub Actions Chunk Matrix Builder
Splits all 15 film shots (S01..S15 = 1,440 frames exact) into balanced parallel CPU chunks
guaranteed well under GitHub Actions' 6-hour limit (~25-55 min per job on 4 vCPU runners).
"""

import argparse
import json
import subprocess

# Exact ordered 15-shot timeline totaling 1,440 frames (60.000s @ 24 fps)
SHOT_ORDER = [
    "S01", "S02", "S03", "S04", "S05", "S06", "S07", "S08",
    "S09", "S10", "S11", "S12", "S13", "S14", "S15",
]

SHOT_SPECS = {
    "S01": {"frames":  60, "chunk": 12, "samples": 48},  # 0.0-2.5s: Macro dawn savanna pickup
    "S02": {"frames":  84, "chunk": 12, "samples": 56},  # 2.5-6.0s: Caveman living close-up
    "S03": {"frames":  96, "chunk": 12, "samples": 48},  # 6.0-10.0s: Caveman full-body CMU mocap throw
    "S04": {"frames": 120, "chunk": 20, "samples": 48},  # 10.0-15.0s: Flint spear, cave art, standing stones, pyramids
    "S05": {"frames": 108, "chunk": 18, "samples": 48},  # 15.0-19.5s: Medieval siege castle, windmills, burning arrows
    "S06": {"frames": 108, "chunk": 18, "samples": 48},  # 19.5-24.0s: Naval broadside warships & cannonball
    "S07": {"frames": 120, "chunk": 20, "samples": 48},  # 24.0-29.0s: Macro copper bullet across rainy industrial city
    "S08": {"frames": 108, "chunk": 18, "samples": 48},  # 29.0-33.5s: Steam wall -> prop fighter, biplane & airship
    "S09": {"frames": 144, "chunk": 18, "samples": 48},  # 33.5-39.5s: Climbing rocket -> night megacity stealth jet
    "S10": {"frames": 132, "chunk": 22, "samples": 48},  # 39.5-45.0s: Saturn V Moon rocket, stage sep, ISS, Earth
    "S11": {"frames":  96, "chunk": 24, "samples": 48},  # 45.0-49.0s: Starship & 3D relativistic light-speed jump
    "S12": {"frames": 144, "chunk": 24, "samples": 48},  # 49.0-55.0s: Silent ringed world NASA astronaut low-g throw
    "S13": {"frames":  60, "chunk": 20, "samples": 48},  # 55.0-57.5s: Space drift & atmospheric shooting-star burn
    "S14": {"frames":  28, "chunk": 14, "samples": 48},  # 57.5-58.67s: Pixel-locked savanna grass landing & hand loop
    "S15": {"frames":  32, "chunk": 32, "samples": 32},  # 58.67-60.0s: Cut to black + EVOLUTION title card
}

assert sum(SHOT_SPECS[s]["frames"] for s in SHOT_ORDER) == 1440


def _list_existing_release_assets(tag):
    if not tag:
        return set()
    try:
        r = subprocess.run(["gh", "release", "view", tag, "--json", "assets"], capture_output=True, text=True, timeout=20)
        if r.returncode == 0 and r.stdout.strip():
            return {a["name"] for a in json.loads(r.stdout).get("assets", [])}
    except Exception:
        pass
    return set()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", required=True, help="Single shot ID (e.g. S02), comma-separated list, or ALL")
    ap.add_argument("--quality", default="final")
    ap.add_argument("--release-tag", default="evolution-final-v1")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    q = args.quality.lower()
    sample_mult = 0.35 if q == "preview" else (0.55 if q == "lookdev" else 1.0)
    existing = _list_existing_release_assets(args.release_tag)

    raw_s = args.shot.upper().strip()
    if raw_s in ("ALL", "FULL"):
        target_shots = list(SHOT_ORDER)
    else:
        target_shots = [p.strip() for p in raw_s.split(",") if p.strip() in SHOT_SPECS]

    include = []
    skipped = 0
    for s in target_shots:
        spec = SHOT_SPECS[s]
        total = spec["frames"]
        chunk = spec["chunk"]
        spp = max(24, int(round(spec["samples"] * sample_mult)))
        for f0 in range(1, total + 1, chunk):
            f1 = min(total, f0 + chunk - 1)
            arch = f"{s.lower()}_f{f0:04d}_{f1:04d}.tar.gz"
            if arch in existing:
                skipped += 1
                continue
            include.append({
                "shot": s,
                "frame_start": f0,
                "frame_end": f1,
                "samples": spp,
            })

    has_chunks = len(include) > 0
    if not has_chunks:
        include = [{"shot": "NONE", "frame_start": 0, "frame_end": 0, "samples": 0}]
    payload = json.dumps({"include": include})
    print(f"Generated {len(include) if has_chunks else 0} pending matrix jobs (skipped {skipped} finished chunks in {args.release_tag}): has_chunks={has_chunks}")
    if args.out:
        with open(args.out, "a") as fh:
            fh.write(f"has_chunks={'true' if has_chunks else 'false'}\n")
            fh.write(f"matrix={payload}\n")


if __name__ == "__main__":
    main()
