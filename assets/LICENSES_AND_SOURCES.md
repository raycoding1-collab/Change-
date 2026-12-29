# EVOLUTION — Complete Asset Sources, Licenses & Required Attributions

All assets used in **EVOLUTION** are freely licensed for commercial and non-commercial redistribution, modification, and rendering. **Zero AI-generated images, videos, textures, or 3D meshes** were used anywhere in this production.

## 1. Software & Frameworks
| Tool | Version | License | Source |
|---|---|---|---|
| Blender (Cycles CPU + AgX + OpenImageDenoise) | 4.2.9 LTS | GNU GPL v2+ | https://www.blender.org/ |
| MPFB2 (MakeHuman Plugin for Blender 2) | 2.0.18 | AGPL-3.0 | https://extensions.blender.org/add-ons/mpfb/ |
| MakeHuman System Assets Pack | CC0 System Pack | CC0 1.0 Public Domain | https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/ |
| FFmpeg (encoding, EBU R128 mastering, spectrogram) | 6.1.1 | LGPL/GPL | https://ffmpeg.org/ |

## 2. Human Characters, Scans & Motion Capture
| Asset | Used In | Source | License & Attribution |
|---|---|---|---|
| MPFB2 Anatomical Male Base + FACS Shape Keys + Eyes/Lashes/Teeth | S01, S02, S03, S14 | MakeHuman Community / MPFB2 | **CC0 1.0 Universal** (Public Domain) |
| Lee Perry-Smith 4K Skin Micro-Displacement & Specular Maps (`Infinite-Level_02_Disp_NoSmoothUV-4096.jpg`, `Map-SPEC.jpg`) | S01, S02, S03, S14 | Lee Perry-Smith / Ten24 (hosted via `mrdoob/three.js`) | **CC-BY 3.0** — Required Credit: *"3D Head Scan maps by Lee Perry-Smith (Infinite-Realities), licensed under CC BY 3.0"* |
| NASA EVA Astronaut 3D Model (`Astronaut.glb`) | S12 | NASA 3D Resources (`nasa/NASA-3D-Resources`) | **Public Domain** (U.S. Government Work; NASA logos removed per NASA media guidelines) |
| CMU Graphics Lab Motion Capture (`111_33.bvh` — grounded overhand throw) | S03 | Carnegie Mellon University Graphics Lab Motion Capture Database (`una-dinosauria/cmu-mocap`) | **Free Research/Creative Use** — Required Credit: *"The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."* |
| CMU Graphics Lab Motion Capture (`124_12.bvh` — distinct low-gravity underhand lift & toss) | S12 | Carnegie Mellon University Graphics Lab Motion Capture Database (`una-dinosauria/cmu-mocap`) | **Free Research/Creative Use** — Required Credit: *"The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."* |

## 3. Photographed 4K HDRI Skies (Poly Haven — CC0 1.0)
| HDRI Asset | Used In | Source | License |
|---|---|---|---|
| `qwantani_dawn_puresky_4k.exr` | S01, S02, S03, S14 | https://polyhaven.com/a/qwantani_dawn_puresky | CC0 1.0 |
| `kloofendal_48d_partly_cloudy_puresky_4k.exr` | S04, S09A | https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky | CC0 1.0 |
| `overcast_soil_puresky_4k.exr` | S05 | https://polyhaven.com/a/overcast_soil_puresky | CC0 1.0 |
| `kloppenheim_02_puresky_4k.exr` | S06 | https://polyhaven.com/a/kloppenheim_02_puresky | CC0 1.0 |
| `bloem_train_track_cloudy_4k.exr` | S07, S08 (entry) | https://polyhaven.com/a/bloem_train_track_cloudy | CC0 1.0 |
| `wasteland_clouds_puresky_4k.exr` | S08 (exit sky) | https://polyhaven.com/a/wasteland_clouds_puresky | CC0 1.0 |
| `moonless_golf_4k.exr` | S09B | https://polyhaven.com/a/moonless_golf | CC0 1.0 |

## 4. Photo-Scanned 3D Models & 2K PBR Textures (Poly Haven — CC0 1.0)
| Asset | Used In | Source | License |
|---|---|---|---|
| `boulder_01` (photo-scanned rock mesh — base for `HERO_ROCK_MASTER` & alien boulders) | S01, S03, S04, S12, S13, S14 | https://polyhaven.com/a/boulder_01 | CC0 1.0 |
| `brown_leather` (2K PBR Diffuse/Normal/Roughness) | S01, S02, S03, S04, S14 | https://polyhaven.com/a/brown_leather | CC0 1.0 |
| `aerial_grass_rock` (2K PBR) | S01, S03, S04, S05, S14 | https://polyhaven.com/a/aerial_grass_rock | CC0 1.0 |
| `sandstone_blocks_05` (2K PBR) | S04 | https://polyhaven.com/a/sandstone_blocks_05 | CC0 1.0 |
| `wood_planks_grey` (2K PBR) | S04, S05, S06 | https://polyhaven.com/a/wood_planks_grey | CC0 1.0 |
| `castle_brick_02_red` (2K PBR) | S05 | https://polyhaven.com/a/castle_brick_02_red | CC0 1.0 |
| `brick_4` (2K PBR) | S07, S08 | https://polyhaven.com/a/brick_4 | CC0 1.0 |
| `asphalt_02` (2K PBR) | S09B | https://polyhaven.com/a/asphalt_02 | CC0 1.0 |
| `aerial_rocks_02` (2K PBR) | S12 | https://polyhaven.com/a/aerial_rocks_02 | CC0 1.0 |

## 5. Original Procedural Geometry, Shaders & Soundtrack
- **Vehicles, Weapons & Environments:** All transforming hero projectiles/vehicles (flint spear, bodkin arrow, cast-iron cannonball, lathed rifled copper bullet, elliptical WWII propeller fighter, climbing rocket, stealth jet, Saturn V multi-stage Moon rocket, interstellar starship, volumetric smoke/steam/plasma/clouds, ringed gas giant, orbital Earth) are built deterministically in Python via Blender `bmesh` & Cycles shader nodes inside this repository (original work, zero third-party copyrighted models).
- **Soundtrack & SFX (`scripts/audio/generate_soundtrack.py`):** 100% original deterministic DSP synthesis in Python + NumPy + FFmpeg EBU R128 broadcast mastering (original work, zero third-party samples or AI audio).
