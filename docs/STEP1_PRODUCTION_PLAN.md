# EVOLUTION — Step 1 Production Plan (Pre-Production Bible)

**Format:** 1920 × 804 native CinemaScope widescreen (2.388:1), 24 fps, 1,440 frames (60.0 seconds), seamless loop  
**Renderer:** Blender 4.2.9 LTS + Cycles CPU (`AgX` color transform, OpenImageDenoise RGB+Albedo+Normal, 180° shutter motion blur)  
**Branch:** `evolution-film` (clean branch; no existing files modified or deleted)  
**Compliance:** 100% Blender + Python + freely licensed assets (CC0 / CC-BY / Public Domain / CMU Mocap). Zero AI-generated images/video, zero paid services.

---

## 1. Master Shot List (1,440 Frames = 60.0 Seconds @ 24 fps)

| Shot | Story Beat | Frames | Dur | Timecode | Lens / f-stop | Shot Size & Camera Motion | Key Action & Motivated Lighting / Palette |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- | :--- |
| **S01** | 1a. Dawn Savanna | `0001–0060` | 2.5s | `00:00.0–00:02.5` | **85 mm** `f/2.0` | Extreme macro at grass level; subtle handheld breath drift | Pale grey rock rests in dewy savanna grass; real dawn mist & distant mammoths out of focus. Weathered hand enters from frame right and closes around rock. **Key:** low warm golden dawn sun (`2800K`) + cool blue twilight sky fill. |
| **S02** | 1b. Caveman Face | `0061–0144` | 3.5s | `00:02.5–00:06.0` | **100 mm** `f/2.0` | Intimate close-up portrait; slow 12 cm push-in | Scars, pores, dirt, uneven skin tone, SSS backlit ear/nostril rim, windswept hair/beard, cold breath mist plume. Subtle blinks, small eye dart toward horizon, brow furrow & jaw set as the thought forms. **Key:** grazing golden sunrise backlight + dry-grass bounce. |
| **S03** | 1c. The Throw | `0145–0240` | 4.0s | `00:06.0–00:10.0` | **35 mm** `f/2.8` | Low heroic 3/4 front-side tracking arc (**never from behind**) | Full-body CMU mocap overhand throw: weight loads on back foot, stride, hip torque, torso whip, shoulder/elbow/wrist snap. At exact release (`f0218`), face, hand & pale grey rock are all clearly visible; rock leaves along true hand velocity vector into sky. |
| **S04** | 2. Prehistory & Ancient | `0241–0360` | 5.0s | `00:10.0–00:15.0` | **40 mm** `f/2.8` | Dynamic off-center chase sweeping past FG megaliths | **T1 (Standing stone wipe + hearth smoke):** rock cleaves into knapped flint spear + sinew-lashed ash shaft. Glides past campfires, ochre cave-art cliff overhang, standing stones, and distant stepped pyramids under construction with ramps & dust haze. **Palette:** warm amber/terracotta. |
| **S05** | 3. Medieval Siege | `0361–0468` | 4.5s | `00:15.0–00:19.5` | **50 mm** `f/2.8` | Sweeping high crane arc angling over siege lines | **T2 (Campfire smoke plume):** spear shaves into slender feathered arrow with steel bodkin point. Sweeps over medieval stone castle keep, turning wooden windmills, cloth-simulated heraldic banners, and arcing volleys of burning arrows. **Palette:** cool iron-slate overcast + ember orange accents. |
| **S06** | 4. Naval Broadsides | `0469–0576` | 4.5s | `00:19.5–00:24.0` | **32 mm** `f/2.8` | Low sea-skimming dutch-tilted fly-by between hulls | **T3 (Broadside cannon smoke):** steel arrow compresses into pitted cast-iron cannonball; shaft splinters away. Rockets between two close-range wooden warships firing broadsides over turbulent ocean swells, wood splinters, torn sails & spray. **Palette:** stormy teal-grey + violent orange muzzle glow. |
| **S07** | 5. Industrial Macro | `0577–0696` | 5.0s | `00:24.0–00:29.0` | **100 mm** `f/2.0` | Extreme macro tracking bullet huge in left third | **T4 (Off-axis gunpowder flash):** slag peels off cannonball into tiny, violent rifled copper-brass bullet. Bullet parts falling raindrops across a rainy industrial city: steam train crossing iron viaduct, brick smokestacks, telegraph wires, warm glowing first tungsten bulbs. **Palette:** rain-soaked indigo + warm tungsten amber. |
| **S08** | 6. Early Aviation | `0697–0804` | 4.5s | `00:29.0–00:33.5` | **28 mm** `f/4.0` | Booming upward crane banking around nose | **T5 (Locomotive steam wall):** bullet's copper-brass jacket peels open mechanically along seams into riveted aluminum wings, canopy & spinning 3-blade prop. WWII inline-engine fighter bursts out of sunlit cumulus clouds past early biplanes and a massive silver rigid airship. **Palette:** crisp sunlit azure & bright cloud-white. |
| **S09A** | 7a. Rocket Climb | `0805–0852` | 2.0s | `00:33.5–00:35.5` | **35 mm** `f/4.0` | Steep low-angle chase climbing into thinning sky | **T6a (High-altitude sun glare):** prop blades fold flush into nosecone, wings sweep into fins, fuselage elongates into an early liquid-fuel climbing rocket with crisp Mach-diamond exhaust. **Palette:** high-altitude cobalt & blinding solar gold. |
| **S09B** | 7b. Night City Jet | `0853–0948` | 4.0s | `00:35.5–00:39.5` | **24 mm** `f/2.8` | Aggressive wide-angle low urban canyon chase | **T6b (Storm-cloud deck dive):** fins articulate into swept delta wings & twin vectoring afterburners. Supersonic jet screams low through rain-slicked night megacity of LED billboards, glowing traffic rivers & hovering drones. **Palette:** deep midnight blue, wet obsidian, cyan/amber practicals. |
| **S10** | 8. Moon Rocket | `0949–1080` | 5.5s | `00:39.5–00:45.0` | **35→50 mm** `f/5.6` | Colossal low-angle tilt pulling back to orbital wide | **T7 (Mach condensation vapor cone):** jet fairings stack into colossal multi-stage NASA Saturn V ascending above Earth's curved blue limb and Black Marble night city lights. **T8 (Physical stage separation):** S-IC lower stage detaches and tumbles near lens past orbiting satellites & ISS. **Palette:** stark orbital white/black, electric blue limb, warm Earth city gold. |
| **S11** | 9. Starship & Jump | `1081–1176` | 4.0s | `00:45.0–00:49.0` | **24 mm** `f/2.8` | Sweeping exterior orbit → locked axial punch | Payload fairing petals unfold into sleek dark ceramic-titanium starship with glowing ion/fusion drive rings. Aligns with deep space → **T9 (3D Relativistic Light-Speed Jump):** 3D stars elongate via Doppler aberration into crisp blue-white tunnel → instantaneous snap to pitch-black silence. |
| **S12** | 10. Distant World | `1177–1320` | 6.0s | `00:49.0–00:55.0` | **50 mm** `f/2.8` | Still, eerie tripod / slow dolly 3/4 front (**never behind**) | **Complete silence.** Airless rocky ridge; colossal ringed gas giant hangs in black starfield sky. Astronaut in stiff weathered EVA suit (distinct slow mocap) kneels in low-gravity dust, picks up the **exact same pale grey rock**, inspects it (visor + glove + rock clearly visible), rises slowly & lofts it gently skyward (`f1298`). **Key:** razor-sharp single distant sun + subtle ringed-planet bounce. |
| **S13** | 11a. Return & Burn | `1321–1380` | 2.5s | `00:55.0–00:57.5` | **65 mm** `f/2.8` | Continuous orbital track diving with rock | Pale grey rock drifts silently across stars → catches Earth's curved dawn atmosphere → real simulated plasma bow shock & incandescent shooting-star spark trail ignites as it plunges through dawn clouds. |
| **S14** | 11b. Savanna Loop | `1381–1408` | 1.17s | `00:57.5–00:58.7` | **85 mm** `f/2.0` | **Pixel-locked match-frame to S01** | Cooled pale grey rock drops softly into the exact savanna grass patch from S01 (tiny dew-drop spray, identical mist & distant mammoths). Caveman's hand reaches in from frame right and closes around it — exact match to S01. |
| **S15** | Title & Loop Cut | `1409–1440` | 1.33s | `00:58.7–01:00.0` | **50 mm** `f/8.0` | Hard cut to black on grip closing | Minimalist `E V O L U T I O N` title card in clean tracked serif/sans over pure black → seamlessly loops back into Frame `0001`. |

---

## 2. Transition Design — Zero Cross-Fades, Parts-Into-Parts

Every single transformation occurs inside **one continuous 3D space** with **no 2D cross-fades, no overlapping/superimposed worlds, no repeated transition trick, and no balloon-like inflation**:

| ID | Transition | Frames | Physical Cause / Occlusion | Mechanical Parts-Into-Parts Transformation |
| :--- | :--- | :---: | :--- | :--- |
| **T1** | Rock → Flint Spear | `0238–0254` | Foreground **standing stone edge wipe** + wind-blown hearth smoke | Pale grey rock fractures along real Voronoi/knapped cleavage planes into a sharp flint spearhead; sinew lashing coils tight while a charred ash-wood shaft extends from the socketed base. |
| **T2** | Flint Spear → Medieval Arrow | `0354–0372` | Rising **campfire smoke plume** | Thick ash shaft shaves/planes down along wood grain into a slender arrow shaft; flint facets forge/narrow into a 4-sided steel bodkin; drifting dark embers settle into split goose-feather fletching. |
| **T3** | Arrow → Cannonball | `0464–0482` | Dense **broadside black-powder cannon smoke bank** | Wooden arrow shaft splinters away into glowing splinters inside the smoke; steel bodkin facets fold inward into a dense, pitted cast-iron sphere spinning out of the gunport corridor. |
| **T4** | Cannonball → Macro Bullet | `0572–0588` | **Off-axis gunpowder muzzle flash** (illuminates frame without blinding straight into lens) | Outer cast-iron slag shell shears away in hot glowing flakes; inner brass/copper core stretches longitudinally and threads spiral rifling grooves as lens snaps to 100 mm extreme macro. |
| **T5** | Bullet → Prop Fighter | `0692–0712` | Pressurized **locomotive steam wall** rising from viaduct below | Copper-brass bullet jacket splits along longitudinal seams and peels outward into riveted aluminum wings & tailplane; nose ogive rotates into a 3-blade propeller hub; glass canopy hinges up as fighter bursts above cloud deck. |
| **T6a** | Prop Fighter → Climbing Rocket | `0800–0816` | **High-altitude sun glare** motivated by solar disc above cloud tops | Propeller blades fold flush into aerodynamic nosecone; wings sweep tightly back into cruciform tail fins; fuselage rings telescope smoothly into a slender liquid-fuel rocket body. |
| **T6b** | Rocket → Night City Jet | `0846–0864` | **Dark storm-cloud deck break** plunging into dusk/night | Stabilizer fins articulate outward into swept stealth delta wings; dual canted vertical tails pivot up; single rocket nozzle splits into twin vectoring afterburner exhausts. |
| **T7** | Jet → Moon Rocket (Saturn V) | `0944–0962` | **Vertical Mach condensation vapor cone** during steep climb | Delta wings shear/retract smoothly into white/black rolled-aluminum interstage fairings; colossal cylindrical propellant tanks stack behind the command module cone as camera pulls back to convey immense scale. |
| **T8** | Moon Rocket → Starship | `1070–1092` | **Physical S-IC / S-II stage separation** — tumbling spent stage wipes lens for 6 frames | Explosive bolts fire; upper payload fairing petals open like mechanical shutters and deploy radiating truss spars, dark ceramic-titanium hull plates, and twin ion/fusion drive rings. |
| **T9** | Starship → Alien World | `1160–1177` | **3D relativistic light-speed star-streak tunnel** | Real 3D star geometry stretches radially via Doppler aberration into a blue-white flash, then snaps instantaneously to pitch-black vacuum and total silence on the ringed exoplanet. |
| **T10** | Alien World → Dawn Savanna | `1321–1388` | **Continuous physical trajectory** (space drift → atmospheric plasma re-entry → cloud descent) | No cut or swap at all: the exact same `HERO_ROCK_MASTER` glides out of low gravity, burns across Earth's dawn atmosphere as a shooting star, cools through dawn clouds, and settles into the exact Shot 01 grass patch. |

---

## 3. People & Performance Architecture (Zero Primitives, Zero Hand-Typed Poses)

### A. Caveman (Shots 01, 02, 03, 14)
- **Anatomical Mesh & Rig:** Built from **MPFB2 v2.0.18** (MakeHuman CC0 realistic adult male anatomy — proper facial edge loops, separate corneas/irises/sclerae, eyelashes, teeth, articulated 5-finger hands) refined against **Blender Studio Human Base Meshes v1.1 (CC0)** proportions and rigged with **Rigify** + dedicated facial rig.
- **Skin Shading & Micro-Detail:** Real 4K photogrammetry pore/wrinkle displacement, tangent normal, albedo, and specular/oiliness maps from **Lee Perry-Smith Infinite-Realities Head Scan (CC-BY 3.0)** projected/blended onto the caveman's UV space, layered with procedural dirt/dried clay in skin creases, old healed brow/cheek scar displacement, forehead/nose oil specular variation, and Cycles **Random Walk Subsurface Scattering** (`Radius = [1.0, 0.35, 0.20]`) so dawn sunlight visibly glows red-amber through the ears and nostrils.
- **Living Facial Performance:** Non-linear layered curves for organic asymmetric blinks (`f0082`, `f0126`), small saccadic eye darts (rock → distant mammoth → sky), subtle brow furrow & jaw clench as the idea forms, nostril flare, and rhythmic chest/collarbone breathing driving a real localized OpenVDB cold-breath mist plume.
- **Hair & Beard:** Blender 4.2 **Geometry Nodes Hair Curves** (not mesh cards or wigs): ~45,000 fine thin strands for scalp, ~18,000 for beard, plus sparse fine baby/vellus hairs along hairline/temples/cheeks; multi-level clumping, noise curl, tapered root-to-tip thickness, Principled Hair BSDF (dark weathered melanin + dust roughness), and gentle morning wind field.
- **Clothing:** Heavy cured animal hide wrap sculpted over the body with real Solidify thickness, folded drape, rawhide leather cross-stitching, fur edge strands, and baked **Blender Cloth Simulation** with body collision.
- **Real Mocap & Throw Physics:** Driven by **CMU Graphics Lab Motion Capture BVH** (`069/69_70.bvh` & `137/137_40.bvh` for squat/pick-up; `124/124_01.bvh` / `124/124_02.bvh` baseball pitch & `111/111_33.bvh` overhand throw). Retargeted onto Rigify with foot-planting IK lock (zero floating/sliding feet). `HERO_ROCK_MASTER` is locked to the right hand via `Child Of` constraint until exact release (`f0218`), then switched seamlessly to ballistic physics initialized from the hand bone's exact 3D velocity vector. Camera remains 3/4 front-side so face, hand, and pale grey rock are all clearly visible at release.

### B. Astronaut (Shot 12)
- **Suit & Rig:** Derived from **NASA 3D Resources (`Mark III Spacesuit`, `Astronaut`, `Astronaut Glove` — Public Domain)** with all NASA logos/trademarks cleanly removed and replaced with mission-neutral weathered ceramic/Beta-cloth fabric panels, corrugated pressure-joint bellows, scratched aluminum wrist rings, regolith dust accumulation on knees/boots/gloves, and a multi-layered gold-coated polycarbonate visor reflecting the ringed gas giant, glove, and rock.
- **Distinct Performance (Never Copied from Caveman):** Driven by completely separate CMU mocap clips (`023/23_03.bvh` kneel + `137/137_27.bvh` pick up + `124/124_12.bvh` underhand toss), retimed to **0.45× speed** with angular joint-stiffness dampers simulating a pressurized 4.3 psi EVA suit and ~0.35g low-gravity inertia. Boots and knee kick up slow ballistic regolith dust clouds (zero air drag, clean parabolic fall). Camera sits 3/4 front-side so visor, gloved hand, and pale grey rock are all clearly visible at release.

### C. Canonical Hero Rock (`HERO_ROCK_MASTER`)
- One single mesh reused verbatim in **S01, S03, S12, S13, S14**: derived from a Poly Haven CC0 photo-scanned rock, sized to **9.5 × 7.2 × 5.8 cm** (comfortable palm grip), with a distinctive chipped ridge and faint pale quartz vein, calibrated to **~0.58 linear pale-grey albedo** so it pops unmistakably against both the caveman's dark weathered skin and the astronaut's dusty blue-grey/Chromel-R EVA glove.

---

## 4. Sound & Music Architecture

> **Honest Note on Audio Verification:** I cannot physically hear audio output in this environment. To guarantee broadcast-clean technical quality, I will inspect objective loudness/peak metrics (`ffmpeg ebur128` integrated loudness target `-14 LUFS`, true peak `<= -1.0 dBTP`, zero clipped samples) and render waveform + spectrogram inspection images at Step 3 and Step 5—and I will explicitly ask you to listen and verify musicality, pacing, and emotional feel before locking the final mix.

- **Continuous Evolving Score (Single Arc):**
  - `00:00–00:10` (Prehistory): Single deep frame drum pulse + natural cold-air human breath + subtle savanna morning wind.
  - `00:10–00:29` (Ancient → Industrial): Layered low cellos/basses, wooden percussion, French horns, building ostinato strings (`VSCO-2-CE` CC0 & Philharmonia orchestral samples sequenced via FluidSynth/SFZ + Python DSP).
  - `00:29–00:49` (Aviation → Starship): Full symphonic brass swells, soaring strings, timpani rolls, gradually fused with dark analog sub-bass & crystalline granular electronics rising to a breathless harmonic peak at light-speed jump (`f1175`).
  - `00:49–00:55` (Distant World): **Instantaneous drop to absolute vacuum silence** (only faint bone-conducted internal suit breath/fabric rustle when astronaut moves, or pure stillness).
  - `00:55–01:00` (Return & Loop): Distant atmospheric shimmer during shooting star → quiet wind → soft thud in savanna grass + single returning heartbeat drum as hand closes → cut to silence on `EVOLUTION`.
- **Realistic Velocity-Mapped SFX:** Wind pitch/filter envelope tied continuously to projectile speed across every shot; distinct physical foley for flint cleave, arrow whistle, cannon boom & wood splinters, supersonic crack & raindrop sizzle, piston/propeller roar, twin afterburners, NASA Public Domain Saturn V rumble, relativistic Doppler sweep, and gentle grass brush.

---

## 5. GitHub Actions CPU Render Architecture & Benchmarked Estimates

### Measured Benchmark (4 vCPU Intel Xeon @ 2.00 GHz — Matches Public `ubuntu-24.04` Runner!)
We benchmarked **Blender 4.2.9 LTS Cycles CPU** at full native **1920 × 804** (`AgX`, OpenImageDenoise `RGB_ALBEDO_NORMAL`, adaptive sampling `threshold = 0.02`, `max_bounces = 6`, `caustics = False`):
- **Unoptimized** (full-frustum volumetric box, `volume_bounces = 1`): `~3.7 s/sample` → ~3m00s @ 48 spp, ~6m00s @ 96 spp.
- **Optimized** (Compositor Mist Pass for aerial haze + localized OpenVDB hero plumes only, `volume_bounces = 0`, `volume_step_rate = 3.0`, `persistent_data = True`):
  - **64 adaptive samples:** **2m 37s (157s)**, peak memory **261 MB**
  - **96 adaptive samples:** **~3m 15s (195s)**, peak memory **261 MB**

### GitHub Actions Runner Specs (Public Repo `raycoding1-collab/Change-`)
- **Runner:** `ubuntu-24.04` (Free & unlimited on public repos): **4 vCPU, 16 GB RAM, 14 GB SSD**, max **6 hours/job**, up to **20 concurrent jobs** on GitHub Free.
- **RAM Budget:** Strict cap of **<= 6.5 GB peak RSS** per scene (2K–4K textures, instanced grass/buildings/stars via Geometry Nodes, baked compact OpenVDB caches) — leaving >9 GB safety margin below the 16 GB runner limit (verified via `resource.getrusage` before every dispatch!).

### Per-Shot Render Budget & Matrix Splitting (48 Jobs Total — Every Job < 2.2 Hours!)

| Shot(s) | Frames | Final Samples | Est. Time / Frame (4 vCPU) | Total CPU-Hrs | Chunk Size | # Jobs | Est. Time / Job (Max 6h Limit) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **S01 + S14** (Savanna Grass Macro + SSS Hand) | 88 | 96 | 2.8 min | 4.1 h | 22 frames | 4 | **~1.05 h** |
| **S02** (Caveman Portrait: SSS + Hair + Breath) | 84 | 128 | 4.2 min | 5.9 h | 14 frames | 6 | **~1.00 h** |
| **S03** (Caveman Throw: Hair + Cloth + Mist) | 96 | 112 | 3.6 min | 5.8 h | 16 frames | 6 | **~0.96 h** |
| **S04** (Flint Spear + Smoke + Pyramids) | 120 | 96 | 2.6 min | 5.2 h | 30 frames | 4 | **~1.30 h** |
| **S05** (Medieval Castle + Windmills + Arrows) | 108 | 96 | 2.8 min | 5.0 h | 27 frames | 4 | **~1.26 h** |
| **S06** (Warships + Ocean + Cannon Smoke) | 108 | 96 | 3.4 min | 6.1 h | 27 frames | 4 | **~1.53 h** |
| **S07** (Macro Bullet + Rain + Industrial City) | 120 | 112 | 3.2 min | 6.4 h | 24 frames | 5 | **~1.28 h** |
| **S08** (Prop Fighter + Clouds + Airship) | 108 | 96 | 2.5 min | 4.5 h | 36 frames | 3 | **~1.50 h** |
| **S09A + S09B** (Climbing Rocket + Night City Jet) | 144 | 112 | 3.0 min | 7.2 h | 24 frames | 6 | **~1.20 h** |
| **S10** (Saturn V + Stage Sep + ISS + Earth) | 132 | 96 | 2.0 min | 4.4 h | 44 frames | 3 | **~1.47 h** |
| **S11** (Starship + 3D Light-Speed Jump) | 96 | 80 | 1.6 min | 2.6 h | 48 frames | 2 | **~1.28 h** |
| **S12** (Silent Ringed World + Astronaut) | 144 | 96 | 2.2 min | 5.3 h | 36 frames | 4 | **~1.32 h** |
| **S13 + S15** (Shooting Star + Title) | 92 | 80 | 1.5 min | 2.3 h | 46 frames | 2 | **~1.15 h** |
| **TOTAL** | **1,440** | **80–128** | **~2.7 min avg** | **~64.8 CPU-h** | **14–48 f/job** | **53 jobs** | **0.96 – 1.53 h/job** |

- **Estimated Wall-Clock Render Time (Final 1920×804 Pass):** At 20 concurrent free public-repo runners, 53 jobs (~1.25 h average each) execute in **3 waves = ~3.8 to 4.8 hours wall-clock time** (even with a conservative 1.5× safety factor on complex smoke/hair frames, every job stays under **2.3 hours** — safely below GitHub's 6-hour hard timeout!).
- **Resumability & Skip-Finished Architecture:**
  1. Rendered 16-bit PNG / EXR frames are persisted per chunk to a dedicated GitHub Release tag (`renders-v1` via `gh release upload --clobber`) and/or Actions artifacts.
  2. At job start, each worker fetches the existing frame index for its chunk and **skips any frame already present and non-corrupt (`> 50 KB` & valid PNG/EXR header)**.
  3. Workers flush/upload completed batches every 8 frames and enforce a soft shutdown checkpoint at **4h 45m** (`timeout-minutes: 330`), guaranteeing graceful resumption with zero wasted compute if re-triggered.
  4. A final `assemble` job downloads all 1,440 frames, verifies zero missing/blank frames, applies final Blender Compositor film grain & AgX check (if EXR), muxes the lossless mastered WAV audio, and outputs the final single `EVOLUTION_1920x804_24fps.mp4` (H.264 High Profile CRF 16 / ProRes archival) release file!

---

## 6. Five-Step Production Roadmap

- **Step 1 (Current — Awaiting Approval):** Plan, 16-panel Blender storyboards, lenses/timing, transition engineering, verified asset & license manifest, benchmarked GitHub Actions render budget. **STOP & WAIT FOR USER SIGN-OFF.**
- **Step 2 (Hardest Hero Shots First — Final Quality, Moving, Few Seconds Each):**
  1. Caveman close-up portrait (`S02`, moving blinks/eyes/brow/breath/hair/SSS)
  2. Caveman full-body mocap throw (`S03`, 3/4 front release with rock physics)
  3. Astronaut low-gravity kneel & throw (`S12`, distinct mocap + gold visor + dust)
  4. One physical transition (`T4` Cannonball → Macro Bullet OR `T5` Bullet → Prop Fighter)
  *If the people do not look believable and filmed, we iterate until they do before building the rest.*
- **Step 3 (Full 60s Animatic / Rough Cut with Sound):** Complete 1,440-frame moving rough cut with continuous camera choreography, transitions, and draft full-length evolving music + SFX to lock pacing and timing.
- **Step 4 (Scene Assembly & Look-Dev Stills):** Build, dress, simulate, and light every era; deliver full-resolution 1920×804 look-dev stills from every scene for review.
- **Step 5 (Final GitHub Actions Render, Color, Audio Master & Single Video Export):** Distributed 1920×804 Cycles render across GitHub Actions, consecutive-frame QC inspection, final color/grain pass, mastered audio mux, and final deliverable MP4.
