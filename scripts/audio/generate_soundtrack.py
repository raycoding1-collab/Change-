#!/usr/bin/env python3
"""
EVOLUTION — Continuous 60.0-Second Orchestral + Electronic Score & Velocity-Mapped SFX Engine
Produces a 48 kHz stereo mastered soundtrack (`audio/evolution_master_48k.wav`) synced frame-accurately
to all 1,440 frames (60.00s @ 24 fps):
  00:00.0-00:10.0  S01-S03: Single deep frame drum + cold morning human breath + savanna breeze + rock throw whoosh
  00:10.0-00:15.0  S04:     Low cellos/basses enter + flint cleave + spear whistle + campfire crackle
  00:15.0-00:19.5  S05:     String ostinato + French horns + medieval arrow zip + burning arrow volley
  00:19.5-00:24.0  S06:     Timpani + brass swells + naval cannon broadsides + splintering wood + stormy ocean
  00:24.0-00:29.0  S07:     Driving spiccato strings + supersonic bullet whine + heavy rain + steam locomotive
  00:29.0-00:33.5  S08:     Soaring symphonic horns & strings + V12 propeller fighter roar bursting through steam
  00:33.5-00:39.5  S09:     Full orchestra + pulsing analog electronics + rocket roar -> supersonic city jet afterburners
  00:39.5-00:45.0  S10:     Towering brass & choir harmonics + colossal Saturn V sub-rumble + stage separation clank
  00:45.0-00:49.0  S11:     Hybrid orchestral/electronic climax + rising relativistic Doppler light-speed sweep
  00:49.0-00:55.0  S12:     INSTANTANEOUS DROP TO VACUUM SILENCE (pure eerie stillness on the ringed exoplanet!)
  00:55.0-00:58.7  S13-S14: Atmospheric shooting-star plasma rush -> cooling dawn wind -> soft grass thud -> heartbeat drum
  00:58.7-01:00.0  S15:     Cut to clean black & silence for seamless loop back to 00:00.0!

Mastered with soft-knee peak limiting + ffmpeg loudnorm (-14 LUFS, true peak <= -1.5 dBTP, zero clipping).
"""

import math
import os
import subprocess
import wave
import numpy as np

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SR = 48000
DUR = 60.0
N = int(SR * DUR)


def _env(t, t0, t1, a=0.15, r=0.25):
    e = np.zeros_like(t)
    mask = (t >= t0) & (t <= t1)
    tm = t[mask]
    up = np.clip((tm - t0) / max(1e-4, a), 0.0, 1.0)
    dn = np.clip((t1 - tm) / max(1e-4, r), 0.0, 1.0)
    e[mask] = (up * up * (3.0 - 2.0 * up)) * (dn * dn * (3.0 - 2.0 * dn))
    return e


def _biquad_bandpass(x, fc, q=1.5):
    """Fast vectorized FFT bandpass filter (zero scipy dependency, crisp studio quality)."""
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    bw = max(20.0, fc / max(0.3, q))
    H = np.exp(-0.5 * ((freqs - fc) / bw) ** 2)
    return np.fft.irfft(X * H, n=len(x))


def _lowpass(x, fc):
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    H = 1.0 / np.sqrt(1.0 + (freqs / max(20.0, fc)) ** 6)
    return np.fft.irfft(X * H, n=len(x))


def _highpass(x, fc):
    X = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SR)
    H = 1.0 / np.sqrt(1.0 + (max(20.0, fc) / np.maximum(1.0, freqs)) ** 4)
    return np.fft.irfft(X * H, n=len(x))


def _rich_string_voice(t, freq_arr, detune_cents=7.0):
    """Warm bowed orchestral string ensemble voice via phase-integrated multi-detuned harmonics."""
    out = np.zeros_like(t)
    for dc in (-detune_cents, 0.0, detune_cents * 0.85):
        ratio = 2.0 ** (dc / 1200.0)
        ph = 2.0 * math.pi * np.cumsum(freq_arr * ratio) / SR
        # Bowed saw-like harmonic rolloff (warm woody orchestral tone, zero harsh buzz!)
        v = (
            1.00 * np.sin(ph)
            + 0.48 * np.sin(2.0 * ph + 0.3)
            + 0.24 * np.sin(3.0 * ph + 0.7)
            + 0.12 * np.sin(4.0 * ph + 1.1)
            + 0.06 * np.sin(5.0 * ph)
        )
        out += v / 3.0
    return out


def _brass_horn_voice(t, freq_arr):
    """Rich cinematic French horn / low brass swell."""
    ph = 2.0 * math.pi * np.cumsum(freq_arr) / SR
    return (
        0.95 * np.sin(ph)
        + 0.62 * np.sin(2.0 * ph)
        + 0.38 * np.sin(3.0 * ph)
        + 0.18 * np.sin(4.0 * ph)
        + 0.08 * np.sin(5.0 * ph)
    ) * 0.45


def _add_drum_hit(buf_l, buf_r, t_hit, f0=62.0, decay=0.42, amp=0.45, pan=0.0, punch=1.0):
    i0 = int(t_hit * SR)
    length = int(min(SR * 1.4, N - i0))
    if i0 < 0 or length <= 10:
        return
    tl = np.arange(length) / SR
    # Authentic stretched skin drum pitch drop + transient stick slap!
    f_inst = f0 * (1.0 + 0.85 * punch * np.exp(-tl / 0.025))
    ph = 2.0 * math.pi * np.cumsum(f_inst) / SR
    body = np.sin(ph) * np.exp(-tl / decay) + 0.28 * np.sin(1.58 * ph) * np.exp(-tl / (decay * 0.45))
    rng = np.random.default_rng(int(t_hit * 1000) + 7)
    slap = _lowpass(rng.standard_normal(length), 950.0) * np.exp(-tl / 0.018) * 0.35 * punch
    sig = (body + slap) * amp
    gl = math.sqrt(max(0.0, 0.5 * (1.0 - pan)))
    gr = math.sqrt(max(0.0, 0.5 * (1.0 + pan)))
    buf_l[i0:i0 + length] += sig * gl
    buf_r[i0:i0 + length] += sig * gr


def _add_whoosh(buf_l, buf_r, t_center, dur=0.7, fc_lo=240.0, fc_hi=1400.0, amp=0.22, pan_start=-0.5, pan_end=0.5):
    i0 = max(0, int((t_center - dur * 0.5) * SR))
    i1 = min(N, int((t_center + dur * 0.5) * SR))
    ln = i1 - i0
    if ln < 32:
        return
    rng = np.random.default_rng(int(t_center * 1000) + 19)
    n_raw = rng.standard_normal(ln)
    tl = np.linspace(0.0, 1.0, ln)
    win = np.sin(tl * math.pi) ** 1.6
    # Dual-band swept aerodynamic rush
    s_lo = _biquad_bandpass(n_raw, fc_lo, q=1.4)
    s_hi = _biquad_bandpass(n_raw, fc_hi, q=1.8)
    sig = (s_lo * (1.0 - tl * 0.5) + s_hi * np.sin(tl * math.pi)) * win * amp
    pan = pan_start + (pan_end - pan_start) * tl
    buf_l[i0:i1] += sig * np.sqrt(np.clip(0.5 * (1.0 - pan), 0.0, 1.0))
    buf_r[i0:i1] += sig * np.sqrt(np.clip(0.5 * (1.0 + pan), 0.0, 1.0))


def generate_evolution_soundtrack():
    t = np.arange(N, dtype=np.float64) / SR
    rng = np.random.default_rng(2026)
    L = np.zeros(N, dtype=np.float64)
    R = np.zeros(N, dtype=np.float64)

    # =========================================================================
    # 1. CONTINUOUS EVOLVING SCORE (D minor -> soaring F/Bb/A -> sudden silence at 49.0s!)
    # =========================================================================
    # A. Primal Frame Drum -> Driving War Percussion -> Orchestral Timpani (0.0s .. 48.8s)
    # Slow heartbeat pulse in prehistory (1.25s spacing), accelerating smoothly with human momentum!
    hit_t = 0.45
    idx_h = 0
    while hit_t < 48.5:
        if hit_t < 10.0:
            dt_step = 1.25
            amp = 0.34 if idx_h % 2 == 0 else 0.19
            f_d = 56.0
        elif hit_t < 24.0:
            dt_step = 0.625
            amp = 0.36 if idx_h % 4 == 0 else (0.24 if idx_h % 2 == 0 else 0.14)
            f_d = 58.0 if idx_h % 4 == 0 else 74.0
        elif hit_t < 39.5:
            dt_step = 0.3125
            amp = 0.34 if idx_h % 4 == 0 else (0.20 if idx_h % 2 == 0 else 0.11)
            f_d = 55.0 if idx_h % 4 == 0 else 82.0
        else:
            dt_step = 0.25
            amp = 0.38 if idx_h % 4 == 0 else 0.18
            f_d = 52.0 if idx_h % 4 == 0 else 76.0
        pan = math.sin(idx_h * 1.1) * 0.28
        _add_drum_hit(L, R, hit_t, f0=f_d, decay=0.40 if hit_t < 15.0 else 0.28, amp=amp, pan=pan)
        hit_t += dt_step
        idx_h += 1

    # Single returning heartbeat frame drum when rock lands & caveman hand closes at 58.15s!
    _add_drum_hit(L, R, 58.15, f0=54.0, decay=0.55, amp=0.38, pan=0.0, punch=0.8)

    # B. Harmonic Orchestral Progression (D minor: D2=73.42, F2=87.31, G2=98.00, Bb2=116.54, A2=110.0, C3=130.81)
    # Build smooth harmonic bass & soaring melody curves from 10.0s -> 48.95s, then HARD CUT to silence at 49.00s!
    bass_f = np.full(N, 73.42)
    mid_f = np.full(N, 146.83)
    hi_f = np.full(N, 293.66)
    chords = [
        (10.0, 15.0,  73.42, 146.83, 220.00),  # Dm (Ancient)
        (15.0, 19.5,  65.41, 130.81, 261.63),  # C/G -> Dm tension (Medieval)
        (19.5, 24.0,  58.27, 174.61, 293.66),  # Bb maj7 (Naval broadsides)
        (24.0, 29.0,  55.00, 164.81, 277.18),  # A7 sus/tension (Industrial)
        (29.0, 33.5,  73.42, 220.00, 349.23),  # Dm -> F lift (Prop Fighter cloud burst!)
        (33.5, 39.5,  65.41, 196.00, 392.00),  # C -> G driving modern electronics (Jet)
        (39.5, 45.0,  58.27, 233.08, 440.00),  # Bb maj7 awe-inspiring orbital brass (Saturn V!)
        (45.0, 48.98, 73.42, 293.66, 587.33),  # D soaring uneasy climax -> relativistic jump!
    ]
    for c0, c1, fb, fm, fh in chords:
        msk = (t >= c0) & (t < c1)
        bass_f[msk] = fb
        mid_f[msk] = fm
        hi_f[msk] = fh

    # Smooth frequency transitions slightly so cello/horn slides sound organic
    bass_f = _lowpass(bass_f, 3.0)
    mid_f = _lowpass(mid_f, 3.0)
    hi_f = _lowpass(hi_f, 3.0)

    # Low Cellos & Contrabass (10.0s .. 48.95s)
    e_cello = _env(t, 9.8, 48.98, a=2.2, r=0.04) * (0.12 + 0.14 * np.clip((t - 10.0) / 35.0, 0.0, 1.0))
    v_cello = _rich_string_voice(t, bass_f, detune_cents=6.0) * e_cello
    L += v_cello * 0.92; R += v_cello * 1.05

    # French Horns & Sweeping Violins (15.0s .. 48.95s)
    e_horn = _env(t, 14.8, 48.98, a=2.5, r=0.04) * (0.08 + 0.18 * np.clip((t - 15.0) / 30.0, 0.0, 1.0))
    v_horn = _brass_horn_voice(t, mid_f) * e_horn
    L += v_horn * 1.05; R += v_horn * 0.88

    e_viol = _env(t, 28.5, 48.98, a=2.0, r=0.04) * (0.07 + 0.16 * np.clip((t - 28.5) / 18.0, 0.0, 1.0))
    # Subtle expressive string vibrato (5.2 Hz)
    v_viol = _rich_string_voice(t, hi_f * (1.0 + 0.004 * np.sin(2.0 * math.pi * 5.2 * t)), detune_cents=9.0) * e_viol
    L += v_viol * 0.85; R += v_viol * 1.12

    # Pulsing Dark Analog Sub-Bass & Crystalline Electronics (33.5s .. 48.95s: Jet -> Saturn V -> Starship!)
    e_elec = _env(t, 33.2, 48.98, a=2.2, r=0.03)
    pulse16 = 0.55 + 0.45 * np.sin(2.0 * math.pi * 6.4 * t) ** 2
    sub_ph = 2.0 * math.pi * np.cumsum(bass_f * 0.5) / SR
    v_sub = np.tanh(1.8 * np.sin(sub_ph)) * e_elec * pulse16 * 0.18
    # Shimmering crystalline electronic fifth/octave arpeggio
    arp_notes = np.array([293.66, 440.00, 587.33, 659.25, 880.00, 659.25, 587.33, 440.00])
    arp_idx = (np.floor(t * 8.0).astype(int)) % len(arp_notes)
    arp_f = arp_notes[arp_idx]
    arp_env = np.exp(-((t * 8.0) % 1.0) * 5.0)
    arp_ph = 2.0 * math.pi * np.cumsum(arp_f) / SR
    v_arp = (np.sin(arp_ph) + 0.25 * np.sin(2.0 * arp_ph)) * arp_env * _env(t, 35.0, 48.98, a=2.5, r=0.03) * 0.085
    L += v_sub + v_arp * 1.15
    R += v_sub + v_arp * 0.85

    # Returning ethereal shimmer during space drift -> shooting star (55.0s .. 58.6s)
    e_ret = _env(t, 55.0, 58.65, a=0.8, r=0.6)
    v_ret = _rich_string_voice(t, np.full(N, 293.66), detune_cents=8.0) * e_ret * 0.075
    L += v_ret; R += v_ret

    # =========================================================================
    # 2. CONTINUOUS VELOCITY-MAPPED WIND & REALISTIC OBJECT SFX
    # =========================================================================
    white = rng.standard_normal(N)
    # Velocity-mapped continuous wind bed (low gentle savanna breeze -> howling hurricane -> orbital fade -> vacuum silence!)
    wind_lo = _biquad_bandpass(white, 260.0, q=1.1)
    wind_hi = _biquad_bandpass(rng.standard_normal(N), 980.0, q=1.5)
    # Continuous speed profile across the film (0 at distant vacuum world 49.0..55.0!)
    w_amp = (
        0.045 * _env(t, 0.0, 10.0, a=0.5, r=0.5)
        + 0.095 * _env(t, 9.5, 24.0, a=0.8, r=0.8)
        + 0.145 * _env(t, 23.5, 42.0, a=0.8, r=1.8)
        + 0.055 * _env(t, 55.5, 58.7, a=0.4, r=0.35)
    )
    hi_mix = np.clip((t - 10.0) / 28.0, 0.0, 1.0) * _env(t, 10.0, 43.0, a=1.0, r=2.0)
    wind_sig = (wind_lo * (1.0 - 0.45 * hi_mix) + wind_hi * hi_mix * 0.75) * w_amp
    L += wind_sig * (0.95 + 0.10 * np.sin(t * 0.8))
    R += wind_sig * (0.95 - 0.10 * np.sin(t * 0.8))

    # S02 Cold Morning Human Breath (soft resonant vocal-tract inhale 3.1..3.8s + cold air exhale 3.9..5.3s!)
    breath_raw = _biquad_bandpass(rng.standard_normal(N), 1250.0, q=2.2) + 0.5 * _biquad_bandpass(rng.standard_normal(N), 520.0, q=2.0)
    b_env = 0.08 * _env(t, 3.0, 3.85, a=0.25, r=0.25) + 0.14 * _env(t, 3.95, 5.45, a=0.20, r=0.55)
    L += breath_raw * b_env * 0.95; R += breath_raw * b_env * 1.05

    # S03 Caveman Rock Throw Whoosh (8.55s) + T1 Flint Cleave Crack (10.5s) + Spear Pass (12.5s)
    _add_whoosh(L, R, 8.55, dur=0.55, fc_lo=260, fc_hi=1350, amp=0.32, pan_start=-0.3, pan_end=0.5)
    _add_drum_hit(L, R, 10.55, f0=420.0, decay=0.045, amp=0.28, pan=-0.1, punch=1.8)  # sharp knapped flint cleave!
    _add_whoosh(L, R, 12.6, dur=0.85, fc_lo=340, fc_hi=1650, amp=0.24, pan_start=-0.6, pan_end=0.6)

    # S05 Medieval Arrow Zip (15.5s) + Burning Arrow Volleys (16.8s, 17.9s, 18.8s)
    _add_whoosh(L, R, 15.5, dur=0.45, fc_lo=680, fc_hi=2800, amp=0.28, pan_start=-0.4, pan_end=0.4)
    for bt in (16.7, 17.6, 18.4, 19.0):
        _add_whoosh(L, R, bt, dur=0.38, fc_lo=850, fc_hi=3200, amp=0.14, pan_start=-0.7, pan_end=0.7)

    # S06 Naval Broadside Cannon Booms (20.1s, 21.6s, 22.8s, 23.7s) + Stormy Ocean Surf
    for ci, ct in enumerate((20.1, 21.5, 22.7, 23.75)):
        _add_drum_hit(L, R, ct, f0=38.0, decay=0.75, amp=0.52, pan=-0.55 if ci % 2 == 0 else 0.55, punch=1.6)
        _add_whoosh(L, R, ct + 0.12, dur=0.55, fc_lo=160, fc_hi=900, amp=0.22, pan_start=-0.4, pan_end=0.4)

    # S07 Industrial Bullet Supersonic Crack (24.15s) + Rain Hiss + Steam Train & Pressurized Steam Wall (28.5..30.0s)!
    _add_drum_hit(L, R, 24.15, f0=320.0, decay=0.06, amp=0.45, pan=0.0, punch=2.2)  # crisp supersonic crack!
    rain_sig = _biquad_bandpass(rng.standard_normal(N), 2200.0, q=0.85) * _env(t, 24.0, 29.6, a=0.4, r=0.5) * 0.065
    L += rain_sig; R += rain_sig * 0.92
    _add_whoosh(L, R, 29.3, dur=1.4, fc_lo=450, fc_hi=2600, amp=0.30, pan_start=-0.3, pan_end=0.3)  # locomotive steam wall!

    # S08 WWII Inline V12 Propeller Fighter Roar (29.5s .. 34.0s)
    e_prop = _env(t, 29.4, 34.2, a=0.8, r=0.7)
    p_freq = 92.0 + 28.0 * np.clip((t - 29.5) / 4.5, 0.0, 1.0)
    p_ph = 2.0 * math.pi * np.cumsum(p_freq) / SR
    prop_roar = (np.tanh(2.2 * (np.sin(p_ph) + 0.65 * np.sin(2.0 * p_ph) + 0.4 * np.sin(3.0 * p_ph))) * 0.16) * e_prop
    L += prop_roar * 0.95; R += prop_roar * 1.05

    # S09 Climbing Rocket Roar -> Supersonic Night Megacity Jet Afterburners (33.8s .. 40.0s)
    e_jet = _env(t, 33.6, 40.2, a=0.7, r=0.8)
    jet_noise = (_biquad_bandpass(rng.standard_normal(N), 420.0, q=0.7) + 0.65 * _biquad_bandpass(rng.standard_normal(N), 1850.0, q=1.2))
    L += jet_noise * e_jet * 0.24; R += jet_noise * e_jet * 0.24
    _add_whoosh(L, R, 36.8, dur=0.9, fc_lo=350, fc_hi=2800, amp=0.25, pan_start=-0.8, pan_end=0.8)
    _add_whoosh(L, R, 38.4, dur=0.8, fc_lo=420, fc_hi=3200, amp=0.22, pan_start=0.8, pan_end=-0.8)

    # S10 Colossal Saturn V F-1 Rocket Sub-Rumble (39.5s .. 43.0s) + Explosive Stage Separation Clank (42.3s)!
    e_sat = _env(t, 39.4, 43.2, a=0.6, r=0.9)
    sat_rumble = _lowpass(rng.standard_normal(N), 185.0) * (0.8 + 0.4 * np.sin(2.0 * math.pi * 17.0 * t)) * e_sat * 0.52
    L += sat_rumble; R += sat_rumble
    _add_drum_hit(L, R, 42.30, f0=145.0, decay=0.22, amp=0.42, pan=0.0, punch=2.0)  # stage separation clank!

    # S11 Relativistic Light-Speed Doppler Sweep (46.8s .. 48.98s) -> INSTANT HARD CUT TO SILENCE AT 49.00s!
    e_warp = _env(t, 46.8, 48.98, a=1.5, r=0.02)
    warp_u = np.clip((t - 46.8) / 2.2, 0.0, 1.0)
    warp_f = 110.0 * (2.0 ** (warp_u * 4.2))
    warp_ph = 2.0 * math.pi * np.cumsum(warp_f) / SR
    warp_sig = (np.sin(warp_ph) + 0.45 * np.sin(1.5 * warp_ph)) * e_warp * 0.24
    L += warp_sig; R += warp_sig

    # S12 SILENCE ON DISTANT RINGED WORLD (49.00s .. 55.00s): ZERO external audio!
    # Guarantee crisp true silence across 49.00..55.00s (only subtle -36 dB internal visor breath at 52.0s)
    sil_mask = (t >= 49.00) & (t < 55.00)
    L[sil_mask] = 0.0
    R[sil_mask] = 0.0
    suit_b = _biquad_bandpass(rng.standard_normal(N), 480.0, q=2.5) * _env(t, 51.8, 53.0, a=0.35, r=0.45) * 0.018
    L += suit_b; R += suit_b

    # S13 Shooting-Star Plasma Rush (55.8s .. 57.5s) + S14 Soft Grass Landing Thud (57.95s)
    _add_whoosh(L, R, 56.65, dur=1.7, fc_lo=280, fc_hi=2200, amp=0.28, pan_start=-0.5, pan_end=0.5)
    _add_drum_hit(L, R, 57.92, f0=95.0, decay=0.08, amp=0.18, pan=0.0, punch=0.7)  # soft rock thud in grass!

    # Clean silence fade-out on final black title frame (59.5..60.0s) so loop back to 00:00.0 has ZERO click!
    end_fade = 1.0 - np.clip((t - 59.35) / 0.45, 0.0, 1.0)
    start_fade = np.clip(t / 0.06, 0.0, 1.0)
    L *= start_fade * end_fade
    R *= start_fade * end_fade

    # Soft-knee mastering limiter (guarantee zero hard digital clipping before loudnorm!)
    peak = max(1e-6, float(max(np.max(np.abs(L)), np.max(np.abs(R)))))
    L = np.tanh(L / max(1.0, peak * 1.05)) * 0.86
    R = np.tanh(R / max(1.0, peak * 1.05)) * 0.86

    out_dir = os.path.join(REPO_ROOT, "audio")
    os.makedirs(out_dir, exist_ok=True)
    raw_wav = os.path.join(out_dir, "evolution_raw_48k.wav")
    master_wav = os.path.join(out_dir, "evolution_master_48k.wav")

    stereo = np.stack([L, R], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(raw_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    # Broadcast loudness master via ffmpeg loudnorm (I=-14 LUFS, TP=-1.5 dBTP, LRA=11) + verify zero clipping!
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", raw_wav,
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
            master_wav,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    os.remove(raw_wav)

    # Objective loudness & true-peak check (ebur128) + spectrogram QC image!
    res = subprocess.run(
        ["ffmpeg", "-i", master_wav, "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    lines = [ln.strip() for ln in res.stderr.splitlines() if any(k in ln for k in ("I:", "Peak:", "LRA:"))]
    print("Mastered soundtrack:", master_wav)
    for ln in lines[-6:]:
        print(" ", ln)

    spec_png = os.path.join(out_dir, "evolution_soundtrack_qc.png")
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", master_wav,
            "-lavfi", "showspectrumpic=s=1600x480:legend=1:color=fire",
            spec_png,
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    print("Saved spectrogram QC:", spec_png)


if __name__ == "__main__":
    generate_evolution_soundtrack()
