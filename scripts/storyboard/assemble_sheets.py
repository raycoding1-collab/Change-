#!/usr/bin/env python3
"""
Assembles the 16 Blender-rendered storyboard panels into 4 high-resolution
2x2 director's storyboard sheets with shot numbers, timecodes, frame ranges,
focal lengths, f-stops, camera choreography, and physical transition notes.
"""

import os
from PIL import Image, ImageDraw, ImageFont

PANELS_DIR = "/home/antigravity/raycoding1-collab/Change-/docs/storyboards/panels"
OUT_DIR = "/home/antigravity/raycoding1-collab/Change-/docs/storyboards"
ARTIFACT_DIR = "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/5c29128f-863c-4823-af2d-4ca747ddd157"

os.makedirs(OUT_DIR, exist_ok=True)

SHEETS = [
    (
        "storyboard_sheet_1_prehistory_ancient.png",
        "EVOLUTION — STORYBOARD SHEET 1 / 4 : PREHISTORY & ANCIENT WORLD (00:00.0 – 00:15.0)",
        [
            {
                "file": "S01_savanna_pickup.png",
                "title": "SHOT 01 | 00:00.0–00:02.5 (f0001–f0060, 2.5s) | 85mm f/2.0 Macro",
                "line1": "CAM: Locked low grass-level macro, subtle handheld micro-drift.",
                "line2": "ACTION: Pale grey rock in dewy savanna grass; distant mammoths in dawn mist; hand closes around rock.",
            },
            {
                "file": "S02_caveman_portrait.png",
                "title": "SHOT 02 | 00:02.5–00:06.0 (f0061–f0144, 3.5s) | 100mm f/2.0 Close-Up",
                "line1": "CAM: Intimate portrait push-in; warm dawn rim light through ears/nostrils.",
                "line2": "ACTION: Pores, scars, dirt, wild hair, cold breath plume; blinks, eye dart, brow tension — thought forms.",
            },
            {
                "file": "S03_caveman_throw.png",
                "title": "SHOT 03 | 00:06.0–00:10.0 (f0145–f0240, 4.0s) | 35mm f/2.8 Hero 3/4 Front",
                "line1": "CAM: Low 3/4 front-side tracking arc (NEVER behind) — face, hand & rock visible at release.",
                "line2": "ACTION: Real mocap throw (weight back -> step -> hips -> wrist whip); pale rock launches cleanly.",
            },
            {
                "file": "S04_flint_spear_pyramids.png",
                "title": "SHOT 04 | 00:10.0–00:15.0 (f0241–f0360, 5.0s) | 40mm f/2.8 Dynamic Chase",
                "line1": "TRANSITION T1: Standing stone FG edge wipe + hearth smoke -> rock cleaves into flint spear + ash shaft.",
                "line2": "ACTION: Spear arcs past campfires, cave-art cliff overhang, standing stones & pyramids under construction.",
            },
        ],
    ),
    (
        "storyboard_sheet_2_medieval_industrial.png",
        "EVOLUTION — STORYBOARD SHEET 2 / 4 : MEDIEVAL, NAVAL & INDUSTRIAL ERAS (00:15.0 – 00:33.5)",
        [
            {
                "file": "S05_medieval_siege_arrow.png",
                "title": "SHOT 05 | 00:15.0–00:19.5 (f0361–f0468, 4.5s) | 50mm f/2.8 Wide Crane Sweep",
                "line1": "TRANSITION T2: Campfire smoke plume -> spear shaft shaves into arrow, flint forges into steel bodkin.",
                "line2": "ACTION: Sweeps over medieval siege: stone castle keep, turning windmills, banners & burning arrow volleys.",
            },
            {
                "file": "S06_warships_cannonball.png",
                "title": "SHOT 06 | 00:19.5–00:24.0 (f0469–f0576, 4.5s) | 32mm f/2.8 Low Sea Fly-By",
                "line1": "TRANSITION T3: Dense broadside cannon smoke -> bodkin compacts into pitted cast-iron cannonball.",
                "line2": "ACTION: Rockets between two close-range wooden warships firing broadsides; spray, splinters & torn sails.",
            },
            {
                "file": "S07_macro_bullet_industrial.png",
                "title": "SHOT 07 | 00:24.0–00:29.0 (f0577–f0696, 5.0s) | 100mm f/2.0 Extreme Macro",
                "line1": "TRANSITION T4: Off-axis gunpowder muzzle flash -> slag shears off, rifled copper-brass bullet emerges huge.",
                "line2": "ACTION: Tiny violent scale; parts raindrops past steam train viaduct, smokestacks, telegraph wires & light bulbs.",
            },
            {
                "file": "S08_prop_fighter_clouds.png",
                "title": "SHOT 08 | 00:29.0–00:33.5 (f0697–f0804, 4.5s) | 28mm f/4.0 Booming Rise",
                "line1": "TRANSITION T5: Pressurized locomotive steam wall -> brass jacket peels into riveted aluminum wings & prop.",
                "line2": "ACTION: WWII propeller fighter bursts upward out of sunlit clouds past early biplanes & giant rigid airship.",
            },
        ],
    ),
    (
        "storyboard_sheet_3_modern_space.png",
        "EVOLUTION — STORYBOARD SHEET 3 / 4 : JET AGE, MOON ROCKET & STARSHIP (00:33.5 – 00:49.0)",
        [
            {
                "file": "S09A_climbing_rocket.png",
                "title": "SHOT 09A | 00:33.5–00:35.5 (f0805–f0852, 2.0s) | 35mm f/4.0 Vertical Climb",
                "line1": "TRANSITION T6a: High-altitude sun glare -> prop folds into nosecone, fuselage elongates into climbing rocket.",
                "line2": "ACTION: Early liquid-fuel rocket climbs into darkening cobalt sky with Mach-diamond exhaust plume.",
            },
            {
                "file": "S09B_night_city_jet.png",
                "title": "SHOT 09B | 00:35.5–00:39.5 (f0853–f0948, 4.0s) | 24mm f/2.8 Low Urban Dive",
                "line1": "TRANSITION T6b: Dark storm-cloud deck -> fins sweep into delta wings & twin afterburner nozzles.",
                "line2": "ACTION: Supersonic jet races low down rain-slicked night megacity of LED screens, traffic rivers & drones.",
            },
            {
                "file": "S10_saturnv_stage_sep.png",
                "title": "SHOT 10 | 00:39.5–00:45.0 (f0949–f1080, 5.5s) | 35mm->50mm f/5.6 Colossal Scale",
                "line1": "TRANSITION T7: Vertical Mach vapor cone -> Saturn V tanks stack; T8: S-IC stage separates & wipes lens.",
                "line2": "ACTION: Enormous Moon rocket climbs past Earth's curved limb, Black Marble city lights, satellites & ISS.",
            },
            {
                "file": "S11_starship_lightspeed.png",
                "title": "SHOT 11 | 00:45.0–00:49.0 (f1081–f1176, 4.0s) | 24mm f/2.8 Deep Space Wide",
                "line1": "TRANSITION T8->T9: Fairing petals unfold into dark starship hull + drive rings -> 3D relativistic light-speed jump.",
                "line2": "ACTION: Stars stretch into 3D blue-white Doppler tunnel -> instantaneous cut to pitch-black silence.",
            },
        ],
    ),
    (
        "storyboard_sheet_4_alien_loop.png",
        "EVOLUTION — STORYBOARD SHEET 4 / 4 : SILENT DISTANT WORLD & SEAMLESS LOOP (00:49.0 – 01:00.0)",
        [
            {
                "file": "S12_astronaut_ringed_world.png",
                "title": "SHOT 12 | 00:49.0–00:55.0 (f1177–f1320, 6.0s) | 50mm f/2.8 Silent Hero 3/4",
                "line1": "CAM: Still, eerie tripod/slow-dolly 3/4 front view (NEVER behind) — gold visor, glove & pale rock visible.",
                "line2": "ACTION: Complete silence. Ringed gas giant in sky; distinct heavy EVA mocap kneel, inspect & low-gravity loft.",
            },
            {
                "file": "S13_shooting_star_reentry.png",
                "title": "SHOT 13 | 00:55.0–00:57.5 (f1321–f1380, 2.5s) | 65mm f/2.8 Orbital Track",
                "line1": "CAM: Continuous track following the pale grey rock drifting through silent stars into Earth's dawn limb.",
                "line2": "ACTION: Atmospheric friction ignites real plasma bow shock & incandescent shooting-star ablation trail.",
            },
            {
                "file": "S14_savanna_loop_match.png",
                "title": "SHOT 14 | 00:57.5–00:58.7 (f1381–f1408, 1.17s) | 85mm f/2.0 Match-Frame Loop",
                "line1": "CAM: Pixel-locked match to Shot 01 (same grass, pale grey rock, dawn mist & distant mammoths).",
                "line2": "ACTION: Rock lands softly in savanna grass; caveman's weathered hand reaches in and closes around it.",
            },
            {
                "file": "S15_title_evolution.png",
                "title": "TITLE & LOOP | 00:58.7–01:00.0 (f1409–f1440, 1.33s) | 50mm Hard Cut to Black",
                "line1": "AUDIO: Single drum & breath -> full orchestra + electronics -> silence on alien world -> soft grass thud.",
                "line2": "LOOP: Hard cut to black on grip lock -> minimalist EVOLUTION title -> loops seamlessly into Frame 0001.",
            },
        ],
    ),
]


def load_font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def build_sheets():
    font_header = load_font(19, bold=True)
    font_title = load_font(15, bold=True)
    font_body = load_font(13, bold=False)

    pad = 24
    header_h = 56
    card_text_h = 74
    pw, ph = 768, 322

    sheet_w = pad * 3 + pw * 2
    sheet_h = header_h + pad * 3 + (ph + card_text_h) * 2

    for out_name, header_text, items in SHEETS:
        canvas = Image.new("RGB", (sheet_w, sheet_h), (14, 15, 18))
        draw = ImageDraw.Draw(canvas)

        # Top header bar
        draw.rectangle([0, 0, sheet_w, header_h], fill=(22, 24, 30))
        draw.line([0, header_h, sheet_w, header_h], fill=(64, 68, 80), width=2)
        draw.text((pad, 16), header_text, fill=(238, 236, 228), font=font_header)
        draw.text((sheet_w - 310, 20), "1920x804 (2.39:1) | 24 fps | Cycles AgX", fill=(155, 160, 175), font=font_body)

        for idx, item in enumerate(items):
            col = idx % 2
            row = idx // 2
            x = pad + col * (pw + pad)
            y = header_h + pad + row * (ph + card_text_h + pad)

            # Panel border + image
            panel_path = os.path.join(PANELS_DIR, item["file"])
            img = Image.open(panel_path).convert("RGB").resize((pw, ph), Image.LANCZOS)
            draw.rectangle([x - 2, y - 2, x + pw + 2, y + ph + card_text_h + 2], fill=(26, 28, 34), outline=(58, 62, 74), width=1)
            canvas.paste(img, (x, y))

            # Slate metadata below image
            ty = y + ph + 8
            draw.text((x + 10, ty), item["title"], fill=(245, 208, 128), font=font_title)
            draw.text((x + 10, ty + 23), item["line1"], fill=(215, 220, 228), font=font_body)
            draw.text((x + 10, ty + 43), item["line2"], fill=(175, 182, 195), font=font_body)

        out_path = os.path.join(OUT_DIR, out_name)
        canvas.save(out_path, optimize=True)
        # Copy to artifact directory for clean embedding
        art_path = os.path.join(ARTIFACT_DIR, out_name)
        canvas.save(art_path, optimize=True)
        print(f"Assembled storyboard sheet: {out_path} ({sheet_w}x{sheet_h})")


if __name__ == "__main__":
    build_sheets()
