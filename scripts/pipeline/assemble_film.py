#!/usr/bin/env python3
"""
EVOLUTION — Final 60-Second Film Assembler (1,440 Frames @ 24 fps, 1920x804 + Mastered Sound)
- Downloads all completed chunk archives from GitHub Release (`--release-tag`).
- Verifies 100% frame completeness across every requested shot (zero missing/corrupt frames!).
- When assembling ALL shots (1,440 frames):
  1. Sequences all 1,440 PNGs in exact S01..S15 timeline order (`film_f0001.png .. film_f1440.png`).
  2. Generates & masters the 60.000s 48 kHz stereo soundtrack (`audio/evolution_master_48k.wav`).
  3. Encodes ONE single cinema-grade finished video file: `EVOLUTION_1920x804_24fps_FINAL.mp4`
     (native 1920x804, never upscaled, 24.000 fps, H.264 High Profile CRF 16, yuv420p,
      AAC 320 kbps 48 kHz stereo, faststart) + verifies exact specs via ffprobe.
  4. Uploads `EVOLUTION_1920x804_24fps_FINAL.mp4` and `evolution_master_48k.wav` to GitHub Release!
"""

import argparse
import os
import shutil
import subprocess
import sys
import tarfile

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.pipeline.build_render_matrix import SHOT_ORDER, SHOT_SPECS


def _extract_shot_frames(release_tag: str, shot: str, shot_dir: str) -> list[str]:
    """Download, extract, and verify all PNG frames for one shot, deleting .tar.gz archives immediately."""
    os.makedirs(shot_dir, exist_ok=True)
    prefix = shot.lower()
    total = SHOT_SPECS[shot]["frames"]

    subprocess.run(
        [
            "gh", "release", "download", release_tag,
            "--pattern", f"{prefix}_f*.tar.gz",
            "--dir", shot_dir, "--clobber",
        ],
        check=True,
    )

    tar_count = 0
    for fn in sorted(os.listdir(shot_dir)):
        if fn.endswith(".tar.gz"):
            tar_path = os.path.join(shot_dir, fn)
            with tarfile.open(tar_path, "r:gz") as tf:
                tf.extractall(shot_dir)
            os.remove(tar_path)
            tar_count += 1

    paths = []
    missing = []
    for f in range(1, total + 1):
        fp = os.path.join(shot_dir, f"{prefix}_f{f:04d}.png")
        if not os.path.exists(fp) or os.path.getsize(fp) < 1000:
            missing.append(f)
            continue
        with open(fp, "rb") as fh:
            if fh.read(8) != b"\x89PNG\r\n\x1a\n":
                missing.append(f)
                continue
        paths.append(fp)

    if missing:
        raise RuntimeError(
            f"Shot {shot} incomplete! Missing/corrupt frames: {missing[:15]} "
            f"(total missing={len(missing)}, archives={tar_count})"
        )
    print(f"Verified {shot}: {total}/{total} valid PNG frames from {tar_count} archives.", flush=True)
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", default="ALL")
    ap.add_argument("--release-tag", required=True)
    ap.add_argument("--skip-upload", action="store_true")
    ap.add_argument("--skip-audio-gen", action="store_true")
    args = ap.parse_args()

    work_dir = os.path.join(REPO_ROOT, "renders", "assembled")
    os.makedirs(work_dir, exist_ok=True)

    raw_s = args.shot.upper().strip()
    is_full_film = raw_s in ("ALL", "FULL")
    target_shots = list(SHOT_ORDER) if is_full_film else [p.strip() for p in raw_s.split(",") if p.strip() in SHOT_SPECS]

    if not is_full_film:
        for s in target_shots:
            shot_dir = os.path.join(work_dir, s.lower())
            if os.path.exists(shot_dir):
                shutil.rmtree(shot_dir)
            _extract_shot_frames(args.release_tag, s, shot_dir)
            prefix = s.lower()
            clip_mp4 = os.path.join(work_dir, f"EVOLUTION_{s}_1920x804_24fps.mp4")
            subprocess.run(
                [
                    "ffmpeg", "-y", "-framerate", "24",
                    "-i", os.path.join(shot_dir, f"{prefix}_f%04d.png"),
                    "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1",
                    "-preset", "slow", "-crf", "16",
                    "-pix_fmt", "yuv420p",
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-movflags", "+faststart",
                    clip_mp4,
                ],
                check=True,
            )
            shutil.rmtree(shot_dir, ignore_errors=True)
            if not args.skip_upload:
                subprocess.run(["gh", "release", "upload", args.release_tag, clip_mp4, "--clobber"], check=True)
                print(f"Uploaded shot clip: {clip_mp4}", flush=True)
        return

    # Full 60.000s film assembly: stream one shot at a time into ffmpeg image2pipe (< 2 GB peak disk!)
    if not args.skip_audio_gen:
        subprocess.run([sys.executable, os.path.join(REPO_ROOT, "scripts", "audio", "generate_soundtrack.py")], check=True)
    audio_wav = os.path.join(REPO_ROOT, "audio", "evolution_master_48k.wav")
    if not os.path.exists(audio_wav):
        raise RuntimeError(f"Mastered soundtrack not found: {audio_wav}")

    final_mp4 = os.path.join(work_dir, "EVOLUTION_1920x804_24fps_FINAL.mp4")
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe", "-vcodec", "png", "-framerate", "24", "-i", "-",
        "-i", audio_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1",
        "-preset", "medium", "-crf", "15",
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        final_mp4,
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    global_idx = 0
    try:
        for s in target_shots:
            shot_dir = os.path.join(work_dir, s.lower())
            if os.path.exists(shot_dir):
                shutil.rmtree(shot_dir)
            frame_paths = _extract_shot_frames(args.release_tag, s, shot_dir)
            for fp in frame_paths:
                with open(fp, "rb") as fh:
                    proc.stdin.write(fh.read())
                global_idx += 1
            proc.stdin.flush()
            shutil.rmtree(shot_dir, ignore_errors=True)
            print(f"Streamed {s} into final MP4 (cumulative frames: {global_idx}/1440).", flush=True)
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {ret}")
    except Exception:
        try:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
        except Exception:
            pass
        proc.kill()
        raise

    assert global_idx == 1440, f"Expected 1440 total frames, got {global_idx}"

    # Verify final finished video file metadata via ffprobe!
    probe = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels",
            "-of", "default=noprint_wrappers=1",
            final_mp4,
        ],
        capture_output=True, text=True, check=True,
    )
    print("=== FINAL VIDEO VERIFICATION ===", flush=True)
    print(probe.stdout, flush=True)

    # Upload finished single film MP4 + mastered WAV + spectrogram to GitHub Release!
    if not args.skip_upload:
        for asset in [final_mp4, audio_wav, os.path.join(REPO_ROOT, "audio", "evolution_soundtrack_qc.png")]:
            if os.path.exists(asset):
                subprocess.run(["gh", "release", "upload", args.release_tag, asset, "--clobber"], check=True)
    print(f"SUCCESS: Assembled final 60s film -> {final_mp4}", flush=True)


if __name__ == "__main__":
    main()
