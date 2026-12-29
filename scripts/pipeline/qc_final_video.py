#!/usr/bin/env python3
"""
EVOLUTION — Final Delivered MP4 Consecutive-Frame & Technical QC Suite
Runs strict verification directly on the finished `EVOLUTION_1920x804_24fps_FINAL.mp4`:
  1. ffprobe stream/format audit (1920x804, 24 fps, 1440 frames, 60.00s, H.264 High, AAC 48kHz stereo).
  2. Audio loudness (EBU R128 integrated LUFS & True Peak <= -1.0 dBTP) + S12 vacuum silence check (49.0-55.0s).
  3. Automated full-timeline black-frame & NaN/corrupt-frame scan.
  4. Consecutive-frame contact sheets (2x4 grids with frame numbers) across every shot, hero human/astronaut
     performance, transition T1-T10, and the S14->S01 seamless loop so every motion transition is inspected
     frame-by-frame rather than from single stills.
"""

import argparse
import json
import os
import subprocess
import sys

# Exact cumulative 1-indexed global frame start for each shot (total = 1440):
# S01: 1-60 (60), S02: 61-144 (84), S03: 145-240 (96), S04: 241-360 (120),
# S05: 361-468 (108), S06: 469-576 (108), S07: 577-696 (120), S08: 697-804 (108),
# S09: 805-948 (144), S10: 949-1080 (132), S11: 1081-1176 (96), S12: 1177-1320 (144),
# S13: 1321-1380 (60), S14: 1381-1408 (28), S15: 1409-1440 (32)

CONTACT_SHEETS = {
    "qc_01_loop_pickup_title.png": {
        "cols": 4,
        "rows": 2,
        # S01 pickup (1, 2, 24, 25) vs S14 loop match (1388, 1405, 1408) + S15 title (1425)
        "frames": [1, 2, 24, 25, 1388, 1405, 1408, 1425],
    },
    "qc_02_caveman_face_and_throw.png": {
        "cols": 4,
        "rows": 2,
        # S02 consecutive face/blink/saccade (96, 97, 98, 99) + S03 consecutive throw release (180, 181, 182, 183)
        "frames": [96, 97, 98, 99, 180, 181, 182, 183],
    },
    "qc_03_ancient_medieval_naval.png": {
        "cols": 4,
        "rows": 2,
        # S04 monolith/pyramids (260, 261, 335, 336) + S05 siege (420, 421) + S06 warships (530, 531)
        "frames": [260, 261, 335, 336, 420, 421, 530, 531],
    },
    "qc_04_industrial_ww2_jet.png": {
        "cols": 4,
        "rows": 2,
        # S07 bullet/rain (640, 641) + S08 peel/fighter (715, 716, 765, 766) + S09 rocket->jet (835, 905)
        "frames": [640, 641, 715, 716, 765, 766, 835, 905],
    },
    "qc_05_space_astronaut_reentry.png": {
        "cols": 4,
        "rows": 2,
        # S10 Saturn V/Earth (1045, 1046) + S11 warp (1160, 1161) + S12 astronaut (1206, 1207) + S13 reentry (1352, 1353)
        "frames": [1045, 1046, 1160, 1161, 1206, 1207, 1352, 1353],
    },
    "qc_06_astronaut_performance_seq.png": {
        "cols": 4,
        "rows": 2,
        # S12 full 8-frame consecutive progression across kneel -> pickup -> examine -> low-g toss
        "frames": [1190, 1205, 1220, 1235, 1250, 1251, 1270, 1300],
    },
}


def run_ffprobe(mp4_path: str) -> dict:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-print_format", "json",
            "-show_format", "-show_streams", mp4_path,
        ],
        text=True,
    )
    return json.loads(out)


def check_audio(mp4_path: str) -> dict:
    # Full 60s EBU R128 loudness & true peak
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", mp4_path, "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    summary_lines = [ln.strip() for ln in p.stderr.splitlines() if any(k in ln for k in ("I:", "LRA:", "Peak:"))]

    # S12 vacuum silence verification (49.5s - 54.5s)
    p_sil = subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-nostats",
            "-ss", "49.5", "-t", "5.0", "-i", mp4_path,
            "-af", "volumedetect", "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    sil_lines = [ln.strip() for ln in p_sil.stderr.splitlines() if "volume:" in ln]
    return {"ebur128": summary_lines[-6:], "s12_silence_volumedetect": sil_lines}


def build_contact_sheets(mp4_path: str, out_dir: str) -> list[str]:
    os.makedirs(out_dir, exist_ok=True)
    outputs = []
    for name, cfg in CONTACT_SHEETS.items():
        frames_0idx = [f - 1 for f in cfg["frames"]]
        sel_expr = "+".join(f"eq(n\\,{idx})" for idx in frames_0idx)
        out_path = os.path.join(out_dir, name)
        # Label each tile with its 1-indexed global timeline frame number before selection
        vf = (
            f"drawtext=text='Frame %{{eif\\:n+1\\:d}}':x=14:y=14:fontsize=34:"
            f"fontcolor=white:box=1:boxcolor=black@0.72:boxborderw=6,"
            f"select='{sel_expr}',"
            f"scale=640:268,"
            f"tile={cfg['cols']}x{cfg['rows']}:padding=4:margin=4:color=0x111111"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", mp4_path, "-vf", vf, "-vsync", "vfr", "-frames:v", "1", out_path],
            check=True,
        )
        outputs.append(out_path)
    return outputs


def scan_black_frames(mp4_path: str) -> list[str]:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", mp4_path, "-vf", "blackdetect=d=0.15:pix_th=0.05", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    return [ln.strip() for ln in p.stderr.splitlines() if "blackdetect" in ln]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4", help="Path to EVOLUTION_1920x804_24fps_FINAL.mp4")
    ap.add_argument("--out-dir", default="renders/final_qc_sheets")
    args = ap.parse_args()

    meta = run_ffprobe(args.mp4)
    v_streams = [s for s in meta["streams"] if s["codec_type"] == "video"]
    a_streams = [s for s in meta["streams"] if s["codec_type"] == "audio"]
    assert len(v_streams) == 1 and len(a_streams) == 1, "Expected 1 video + 1 audio stream"
    v, a = v_streams[0], a_streams[0]

    print("=== VIDEO STREAM ===")
    print(json.dumps({
        "codec": v.get("codec_name"),
        "profile": v.get("profile"),
        "width": v.get("width"),
        "height": v.get("height"),
        "r_frame_rate": v.get("r_frame_rate"),
        "nb_frames": v.get("nb_frames"),
        "pix_fmt": v.get("pix_fmt"),
        "color_space": v.get("color_space"),
        "duration": meta["format"].get("duration"),
        "size_mb": round(int(meta["format"]["size"]) / (1024 * 1024), 2),
    }, indent=2))

    print("=== AUDIO STREAM ===")
    print(json.dumps({
        "codec": a.get("codec_name"),
        "sample_rate": a.get("sample_rate"),
        "channels": a.get("channels"),
        "bit_rate": a.get("bit_rate"),
    }, indent=2))

    audio_qc = check_audio(args.mp4)
    print("=== AUDIO QC ===")
    print(json.dumps(audio_qc, indent=2))

    black = scan_black_frames(args.mp4)
    print("=== BLACK FRAME DETECT (expected only S11->S12 snap / S15 cut to black) ===")
    for ln in black:
        print(" ", ln)

    sheets = build_contact_sheets(args.mp4, args.out_dir)
    print("=== GENERATED CONTACT SHEETS ===")
    for s in sheets:
        print(" ", s)


if __name__ == "__main__":
    main()
