# EVOLUTION — Pipeline Scripts Layout

Scripts are built incrementally across Steps 1–5:

- `scripts/storyboard/` *(Step 1 — Complete)*
  - `render_storyboards.py`: Renders all 16 cinema-widescreen (`1920:804`) color-scripted Blender Cycles (`AgX`) storyboard frames.
  - `assemble_sheets.py`: Composites the 16 panels into 4 annotated `2×2` director's storyboard sheets.
- `scripts/characters/` *(Step 2 — Pending Approval)*
  - Caveman builder (`MPFB2` CC0 + `Lee Perry-Smith` 4K scan maps + Geometry Nodes Hair Curves + Cloth Sim + Facial Rig + `CMU Mocap` retargeting).
  - Astronaut builder (`NASA Mark III` Public Domain + distinct `CMU Mocap` low-gravity performance + regolith dust).
- `scripts/pipeline/` *(Steps 2–5 — Pending Approval)*
  - `fetch_assets.py`: Deterministic, checksum-verified downloader for all CC0/PD/CC-BY assets.
  - `build_render_matrix.py`, `render_worker.py`, `assemble_film.py`: Resumable GitHub Actions distributed CPU Cycles orchestration.
- `scripts/audio/` *(Steps 3 & 5 — Pending Approval)*
  - Single continuous evolving score (`VSCO 2 CE` CC0 + Philharmonia + electronics) + velocity-mapped SFX + `ebur128` mastering & waveform QC.
