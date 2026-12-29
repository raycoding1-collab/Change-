# EVOLUTION — Verified Asset Sources, Licenses & Required Credits

Every external asset selected for **EVOLUTION** is 100% free, programmatically downloadable without paid subscriptions, and carries a permissive license compatible with public repository distribution and video publication (**CC0 1.0**, **Public Domain**, **CC-BY 3.0**, or **CMU Mocap Free-Use with Citation**).  
**No AI-generated images, video, or 3D meshes are used anywhere in this production.**

---

## 1. Characters, Anatomy & Human Scans

| Asset | Source & Direct URL | Usage in Film | License | Required Credit / Attribution |
| :--- | :--- | :--- | :--- | :--- |
| **MPFB2 (MakeHuman Plugin for Blender 2, v2.0.18)** | `github.com/makehumancommunity/mpfb2` | Full-body realistic male caveman anatomy, Rigify/facial rig, separate eyes/cornea, hands/fingers | Code: **GPLv3**; Bundled human meshes & assets: **CC0 1.0** | No attribution required for CC0 mesh output; crediting MakeHuman / MPFB2 Community as best practice. |
| **Blender Studio Human Base Meshes v1.1** | `blender.org/download/demo-files/` | Anatomical proportion & hand/head sculpture reference | **CC0 1.0 Public Domain** | Optional credit: Blender Studio. |
| **Lee Perry-Smith 3D Head Scan (`LeePerrySmith.glb` + 4K Disp/Normal/Albedo/Spec)** | `github.com/mrdoob/three.js/tree/dev/examples/models/gltf/LeePerrySmith` | Real 4K photogrammetry skin pores, wrinkles, tangent normal & specular/oiliness detail projected onto caveman head | **CC-BY 3.0 Unported** | **Required:** *"Infinite, 3D Head Scan by Lee Perry-Smith (Infinite-Realities, www.triplegangers.com), licensed under CC-BY 3.0."* |
| **NASA 3D Resources — `Mark III Spacesuit`, `Astronaut`, `Astronaut Glove`** | `github.com/nasa/NASA-3D-Resources/tree/master/3D%20Models` | Astronaut EVA suit & gloves in Shot 12 (all NASA insignia/logos removed per NASA Brand Guidelines) | **Public Domain** (U.S. Government work, free & without copyright; no NASA logo misuse) | Credit: *"3D space hardware models courtesy of NASA 3D Resources (nasa.gov)."* |

---

## 2. Real Motion Capture Data (Zero Hand-Typed Poses)

| Asset / Clip IDs | Source & Direct URL | Usage in Film | License | Required Credit / Attribution |
| :--- | :--- | :--- | :--- | :--- |
| **CMU Mocap BVH — Caveman Pickup:** `069/69_70.bvh` (walk, squat, pick up), `137/137_40.bvh` (strong man pick up) | `github.com/una-dinosauria/cmu-mocap` (mirror of `mocap.cs.cmu.edu`, BVH port by Bruce Hahne) | Caveman crouch/reach/pickup in Shots 01 & 14 | **Free for commercial & non-commercial use** (CMU License + Bruce Hahne BVH conversion) | **Required:** *"The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. BVH conversion by Bruce Hahne (cgspeed.com)."* |
| **CMU Mocap BVH — Caveman Throw:** `124/124_01.bvh`, `124/124_02.bvh` (baseball pitch), `111/111_33.bvh` (throwing) | `github.com/una-dinosauria/cmu-mocap/tree/master/data` | Caveman full-body athletic throw (weight shift → step → hips → shoulder → elbow → wrist whip) in Shot 03 | **Free for commercial & non-commercial use** | Same CMU required citation above. |
| **CMU Mocap BVH — Astronaut Performance:** `023/23_03.bvh` (kneel), `137/137_27.bvh` (pick up), `124/124_12.bvh` (underhand toss) | `github.com/una-dinosauria/cmu-mocap/tree/master/data` | Completely separate astronaut kneel, inspect & slow 0.45× low-gravity toss in Shot 12 (never copied from caveman) | **Free for commercial & non-commercial use** | Same CMU required citation above. |

---

## 3. Photographed HDRI Skies (All 100% CC0)

| Era / Shot(s) | Poly Haven HDRI Slug(s) | Source | License |
| :--- | :--- | :--- | :--- |
| **S01, S02, S03, S14 — Dawn Savanna** | `spruit_dawn`, `qwantani_dawn` | `polyhaven.com/hdris` | **CC0 1.0** |
| **S04 — Prehistory / Ancient Pyramids** | `goegap`, `klippad_dawn_1` | `polyhaven.com/hdris` | **CC0 1.0** |
| **S05 — Medieval Siege** | `fort_schanskop_morning`, `kloofendal_overcast_puresky` | `polyhaven.com/hdris` | **CC0 1.0** |
| **S06 — Naval Warships** | `ivy_beach_overcast`, `tucker_wreck` | `polyhaven.com/hdris` | **CC0 1.0** |
| **S07 — Rainy Industrial City** | `bloem_train_track_cloudy`, `kloofendal_overcast_puresky` | `polyhaven.com/hdris` | **CC0 1.0** |
| **S08, S09A — Clouds & High Altitude** | `wasteland_clouds_puresky`, `table_mountain_2_puresky` | `polyhaven.com/hdris` | **CC0 1.0** |
| **S09B — Night Megacity** | `shanghai_bund`, `neuer_zollhof` | `polyhaven.com/hdris` | **CC0 1.0** |
| **S10, S11, S12, S13 — Space & Exoplanet** | Physical directional Sun + procedural starfield + NASA Earth textures (no terrestrial sky) | Blender Cycles + NASA Visible Earth | **Public Domain** |

---

## 4. Photo-Scanned 3D Models, Space Hardware & PBR Surfaces

| Category | Verified Asset IDs | Source | License | Required Credit |
| :--- | :--- | :--- | :--- | :--- |
| **Spacecraft & Orbital Hardware (S10, S11)** | `Saturn V`, `International Space Station (ISS) (C) (High Res)`, `Hubble Space Telescope (A)`, `Earth Observing-1 (EO-1)`, `Cassini-Huygens (A)` | `github.com/nasa/NASA-3D-Resources` | **Public Domain** (NASA) | Courtesy of NASA 3D Resources. |
| **Earth Surface & City Lights (S10, S13)** | *Blue Marble Next Generation* + *Black Marble (Earth at Night 2016)* 8K/16K equirectangular imagery | `visibleearth.nasa.gov` | **Public Domain** (NASA Earth Observatory) | Courtesy of NASA Earth Observatory. |
| **Photo-Scanned Rocks, Foliage & Props** | `boulder_01`, `coast_land_rocks_02..04`, `namaqualand_boulder_02..03`, `coastal_cliff_01..04`, `grass_bermuda_01`, `grass_medium_01..02`, `cannon_01`, `Barrel_01..03`, `Lantern_01`, `dead_tree_trunk`, `fern_02` | `polyhaven.com/models` (API verified) | **CC0 1.0** | None required (credit Poly Haven). |
| **Photo-Scanned PBR Materials (Ground, Hide, Brick, Rust, Wood, Asphalt)** | Poly Haven (`aerial_grass_rock`, `brown_mud`, `aerial_sand`, `brown_leather`, `fabric_leather_01`, `corrugated_iron`, `green_metal_rust`, `cobblestone_01..04`, `brick_4`, `asphalt_01..03`, `bark_brown_01`) + **AmbientCG** CC0 2K/4K metal/rock/concrete/fabric maps | `polyhaven.com/textures` & `ambientcg.com` | **CC0 1.0** | None required (credit Poly Haven & ambientCG). |
| **Hero Vehicles, Historical Structures & Projectiles** | Precision hard-surface Blender Python builds (flint spear, medieval arrow, castle keep, windmills, wooden frigates, steam locomotive & viaduct, rifled bullet, WWII inline propeller fighter, biplane, rigid airship, climbing rocket, stealth twin-nozzle jet, interstellar starship, woolly mammoth herd silhouettes dressed with hair curves) skinned with the verified CC0 photo-scanned PBR maps above | Original Blender Python code in this repository | **Original work (CC0 / MIT)** | Original to this project. |

---

## 5. Audio, Orchestral Samples & Sound Effects

| Asset | Source | Usage | License | Required Credit |
| :--- | :--- | :--- | :--- | :--- |
| **VSCO 2 Community Edition (Versilian Studios)** | `github.com/sgossner/VSCO-2-CE` | Real recorded orchestral strings, French horns, trombones, woodwinds, timpani, drums & percussion | **CC0 1.0 Public Domain** | Optional credit: Versilian Studios LLC (VSCO 2 CE). |
| **Philharmonia Orchestra Sound Samples** | `philharmonia.co.uk/resources/sound-samples/` | Supplemental solo brass/string articulations (used only inside final mixed film audio; raw samples never redistributed) | **Free for commercial & non-commercial works** (no standalone redistribution) | Credit: *"Additional orchestral samples courtesy of the Philharmonia Orchestra (philharmonia.co.uk)."* |
| **NASA Audio Library (Apollo / Saturn V Launch & Spacewalk)** | `nasa.gov/audio-and-ringtones` / Internet Archive NASA collection | Authentic Saturn V ignition/rumble & subtle EVA texture | **Public Domain** (NASA) | Courtesy of NASA. |
| **Procedural & CC0 Foley Layers** | Custom Python/DSP synthesis + CC0 field/foley samples (wind velocity envelopes, fire crackle, rain, cannon & steam layers) | Velocity-tracked air rush, mechanical transitions, ambient beds | **CC0 / Original** | Any third-party CC0/CC-BY foley clips added during Step 3/5 will be appended verbatim to this table before final export. |
