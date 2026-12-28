#!/usr/bin/env python3
"""
Zelva Studio 2D Animated Horror Shorts Renderer (1080x1920 @ 30fps)
Reads exact SRT subtitles + bespoke Zelva graphic novel scene illustrations/plates,
applies Ken Burns motion, micro-shake, flickering lights, animated overlays,
film grain, vignette, safe 2-4 word subtitles, and layered horror SFX muxing.
"""

import math
import os
import re
import subprocess
import sys
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

W, H, FPS = 1080, 1920, 30
REPO_DIR = Path("/home/antigravity/successempair-lang/Floor-minus-2")
ILL_DIR = REPO_DIR / "assets" / "illustrations"
PLATES_DIR = REPO_DIR / "assets" / "plates"

FONT_SERIF_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
FONT_SANS_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_MONO_BOLD = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 <= e0:
        return 1.0 if x >= e1 else 0.0
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# =============================================================================
# 1. SRT PARSER & 2-4 WORD SUBTITLE CHUNKER
# =============================================================================
@dataclass
class SubCue:
    t0: float
    t1: float
    text: str


def parse_srt_time(ts: str) -> float:
    h, m, s_ms = ts.strip().split(":")
    s, ms = s_ms.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0


def load_srt_chunks(srt_path: Path) -> list[SubCue]:
    raw = srt_path.read_text(encoding="utf-8").strip()
    blocks = re.split(r"\n\s*\n", raw)
    chunks: list[SubCue] = []
    for blk in blocks:
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        m = re.match(r"(.+?)\s*-->\s*(.+)", lines[1])
        if not m:
            continue
        t0, t1 = parse_srt_time(m.group(1)), parse_srt_time(m.group(2))
        text = " ".join(lines[2:])
        words = text.split()
        # Keep 2-4 word punchy chunks for 1-second mobile readability
        if len(words) <= 4:
            chunks.append(SubCue(t0, t1, text))
        else:
            # Split evenly into 3-4 word chunks proportional to character length
            groups = []
            i = 0
            while i < len(words):
                rem = len(words) - i
                take = 3 if rem in (5, 6) else min(4, rem)
                groups.append(" ".join(words[i : i + take]))
                i += take
            total_chars = sum(len(g) for g in groups) or 1
            cur = t0
            dur = max(0.2, t1 - t0)
            for idx, g in enumerate(groups):
                frac = len(g) / total_chars
                nxt = t1 if idx == len(groups) - 1 else cur + dur * frac
                chunks.append(SubCue(cur, nxt, g))
                cur = nxt
    return chunks


# =============================================================================
# 2. AUDIO DURATION & PROCEDURAL LAYERED HORROR SFX
# =============================================================================
def get_wav_duration(wav_path: Path) -> float:
    with wave.open(str(wav_path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def generate_horror_sfx(out_wav: Path, part: int, dur_sec: float):
    sr = 48000
    total = int(dur_sec * sr)
    rng = np.random.default_rng(1337 + part * 7919)

    # Low-pass filtered brown wind/freezer corridor drone + 50Hz tube hum
    noise = rng.uniform(-1.0, 1.0, total).astype(np.float32)
    brown = np.zeros(total, dtype=np.float32)
    acc = 0.0
    for i in range(total):
        acc = 0.992 * acc + 0.008 * float(noise[i])
        brown[i] = acc
    t = np.arange(total, dtype=np.float32) / sr
    wind = 0.24 * (0.65 + 0.35 * np.sin(2 * np.pi * 0.13 * t))
    hum = 0.024 * np.sin(2 * np.pi * 50.0 * t) + 0.012 * np.sin(2 * np.pi * 100.0 * t)
    L = brown * wind + hum
    R = np.roll(brown, 180) * wind + hum

    def add_bell(t0: float, amp: float):
        s0 = int(t0 * sr)
        s1 = min(total, s0 + int(2.6 * sr))
        if s0 >= total or s1 <= s0:
            return
        dt = np.arange(s1 - s0, dtype=np.float32) / sr
        v = np.zeros_like(dt)
        for f, a, d in [(1046.5, 1.0, 1.5), (2093.0, 0.55, 2.3), (2810.0, 0.35, 3.6), (3951.0, 0.18, 5.0)]:
            v += a * np.exp(-d * dt) * np.sin(2 * np.pi * f * dt)
        env = 1.0 - np.exp(-400.0 * dt)
        sig = amp * env * v * 0.26
        L[s0:s1] += sig
        R[s0:s1] += sig

    def add_impact(t0: float, amp: float, dur: float = 0.9):
        s0 = int(t0 * sr)
        s1 = min(total, s0 + int(dur * sr))
        if s0 >= total or s1 <= s0:
            return
        dt = np.arange(s1 - s0, dtype=np.float32) / sr
        sub = np.sin(2 * np.pi * (64.0 * np.exp(-4.8 * dt) + 24.0) * dt)
        env = np.exp(-4.2 * dt)
        lp = rng.uniform(-1.0, 1.0, len(dt)).astype(np.float32) * 0.25
        sig = amp * env * (0.72 * sub + lp)
        L[s0:s1] += sig
        R[s0:s1] += sig

    def add_heartbeat(t0: float, amp: float):
        for offset, scale in [(0.0, 1.0), (0.24, 0.65)]:
            s0 = int((t0 + offset) * sr)
            s1 = min(total, s0 + int(0.45 * sr))
            if s0 >= total or s1 <= s0:
                continue
            dt = np.arange(s1 - s0, dtype=np.float32) / sr
            f = 58.0 * np.exp(-3.2 * dt) + 28.0
            sig = amp * scale * np.sin(2 * np.pi * f * dt) * np.exp(-7.5 * dt)
            L[s0:s1] += sig
            R[s0:s1] += sig

    def add_static(t0: float, dur: float, amp: float):
        s0 = int(t0 * sr)
        s1 = min(total, s0 + int(dur * sr))
        if s0 >= total or s1 <= s0:
            return
        sig = rng.uniform(-1.0, 1.0, s1 - s0).astype(np.float32) * amp
        L[s0:s1] += sig
        R[s0:s1] += sig * 0.85

    # Exact timestamp-synced cues matched to voiceover SRT moments
    if part == 1:
        add_impact(14.7, 0.40, 0.8)   # lift drops past Ground
        add_bell(23.9, 0.72)          # elevator opens at -2
        add_impact(24.0, 0.48, 0.9)
        for tb in np.arange(55.8, 79.0, 0.90):
            add_heartbeat(float(tb), 0.36)
        add_impact(61.1, 0.78, 1.2)   # Watchman white eyes reveal
        add_impact(81.5, 0.68, 1.5)   # Phone 01:18 AM reveal
    elif part == 2:
        for tb in np.arange(7.0, 47.0, 0.82):
            add_heartbeat(float(tb), 0.32)
        add_impact(23.3, 0.55, 0.9)   # 5 neighbors sprint
        add_impact(50.5, 0.82, 1.1)   # Bag smashed onto pale hand
        add_bell(55.2, 0.52)          # Lift moves up
        add_impact(65.4, 0.72, 1.3)   # Flat 402 Asli Vikram tag
    elif part == 3:
        add_bell(0.2, 0.45)           # Ground floor open
        for tb in np.arange(26.0, 64.0, 0.86):
            add_heartbeat(float(tb), 0.34)
        add_impact(35.8, 0.65, 1.0)   # Main khud drinking chai reveal
        add_impact(49.7, 0.55, 0.7)   # Phone buzz
        add_static(62.1, 0.45, 0.30)  # Call cuts off
        add_impact(66.8, 0.78, 1.4)   # Door opening from inside
    else:
        add_impact(0.2, 0.42, 0.9)    # Door wide open
        for tb in np.arange(31.0, 68.0, 0.86):
            add_heartbeat(float(tb), 0.38)
        add_impact(31.1, 0.80, 1.2)   # Mirror left eye gone
        add_bell(38.8, 0.68)          # Hallway lift ding
        add_static(68.2, 0.30, 0.25)
        add_impact(68.5, 0.85, 1.6)   # Next stop: Floor -3

    L = np.clip(L, -0.98, 0.98)
    R = np.clip(R, -0.98, 0.98)
    pcm = np.column_stack([(L * 32767).astype(np.int16), (R * 32767).astype(np.int16)])
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


# =============================================================================
# 3. SCENE TIMELINE DEFINITIONS (100% MATCHED TO SRT TIMESTAMPS)
# =============================================================================
@dataclass
class SceneBeat:
    t0: float
    t1: float
    img_path: Path
    zoom_from: float = 1.00
    zoom_to: float = 1.10
    pan_x: float = 0.0   # pixels across scene duration
    pan_y: float = 0.0
    shake_t0: float = -1.0
    shake_t1: float = -1.0
    shake_amp: float = 0.0
    flicker: bool = False
    mist: bool = False
    fx: str = ""  # custom animated overlay identifier


def get_part_config(part: int, dur: float):
    if part == 1:
        title = "FLOOR -2"
        scenes = [
            SceneBeat(0.00, 7.90, ILL_DIR / "p1_s01_building.jpg", 1.00, 1.11, pan_y=35),
            SceneBeat(7.90, 14.70, ILL_DIR / "p1_s02_lift_enter.jpg", 1.00, 1.09, flicker=True),
            SceneBeat(14.70, 24.00, ILL_DIR / "p1_s03_lift_drop.jpg", 1.02, 1.13, fx="p1_led_drop"),
            SceneBeat(24.00, 32.25, ILL_DIR / "p1_s04_cold_mist.jpg", 1.00, 1.09, shake_t0=24.0, shake_t1=26.2, shake_amp=5.0, mist=True),
            SceneBeat(32.25, 38.60, ILL_DIR / "p1_s05_corridor.jpg", 1.00, 1.12, flicker=True, mist=True),
            SceneBeat(38.60, 45.30, ILL_DIR / "p1_s06_watchman_desk.jpg", 1.02, 1.10, flicker=True),
            SceneBeat(45.30, 55.75, ILL_DIR / "p1_s07_sorry_uncle.jpg", 1.00, 1.09, pan_x=-18),
            SceneBeat(55.75, 67.20, ILL_DIR / "p1_s08_white_eyes.jpg", 1.02, 1.15, shake_t0=61.1, shake_t1=64.0, shake_amp=9.0, fx="white_eye_pulse"),
            SceneBeat(67.20, 79.50, ILL_DIR / "p1_s09_register_entry.jpg", 1.00, 1.10, fx="p1_reg_callout"),
            SceneBeat(79.50, dur + 0.1, PLATES_DIR / "p1_s10_phone_118.png", 1.00, 1.12, shake_t0=81.5, shake_t1=84.2, shake_amp=6.0),
        ]
    elif part == 2:
        title = "01:22 AM"
        scenes = [
            SceneBeat(0.00, 6.80, PLATES_DIR / "p2_s01_register_flash.png", 1.00, 1.10, shake_t0=0.0, shake_t1=1.2, shake_amp=5.0),
            SceneBeat(6.80, 15.00, PLATES_DIR / "p2_s02_close_button_bg.png", 1.00, 1.08, shake_t0=7.2, shake_t1=10.2, shake_amp=7.0, fx="p2_slow_doors"),
            SceneBeat(15.00, 23.22, PLATES_DIR / "p2_s03_watchman_warn.png", 1.02, 1.12, flicker=True, mist=True),
            SceneBeat(23.22, 32.10, PLATES_DIR / "p2_s04_corridor_chase.png", 1.00, 1.16, flicker=True, shake_t0=23.3, shake_t1=32.1, shake_amp=5.0),
            SceneBeat(32.10, 39.80, PLATES_DIR / "p2_s05_neighbors_closeup.png", 1.02, 1.13, flicker=True, shake_t0=36.5, shake_t1=39.6, shake_amp=7.0),
            SceneBeat(39.80, 47.18, PLATES_DIR / "p2_s06_silent_feet.png", 1.00, 1.11, pan_y=-25, mist=True),
            SceneBeat(47.18, 53.06, PLATES_DIR / "p2_s07_hand_smash.png", 1.02, 1.13, shake_t0=50.5, shake_t1=52.8, shake_amp=14.0, fx="p2_impact_flash"),
            SceneBeat(53.06, 59.26, PLATES_DIR / "p2_s08_lift_escaped.png", 1.04, 1.00, shake_t0=53.06, shake_t1=54.0, shake_amp=8.0),
            SceneBeat(59.26, 64.20, PLATES_DIR / "p2_s09_key_glint.png", 1.00, 1.14, fx="key_glint"),
            SceneBeat(64.20, dur + 0.1, PLATES_DIR / "p2_s10_key_tag.png", 1.00, 1.12, shake_t0=65.4, shake_t1=68.5, shake_amp=6.0),
        ]
    elif part == 3:
        title = "FLAT 402"
        scenes = [
            SceneBeat(0.00, 6.30, PLATES_DIR / "p3_s01_lobby_run.png", 1.00, 1.12, shake_t0=0.2, shake_t1=6.0, shake_amp=6.0),
            SceneBeat(6.30, 12.20, PLATES_DIR / "p3_s02_stairs_402.png", 1.00, 1.12, pan_y=-35, shake_t0=6.4, shake_t1=10.5, shake_amp=5.0),
            SceneBeat(12.20, 20.30, PLATES_DIR / "p2_s10_key_tag.png", 1.02, 1.12),
            SceneBeat(20.30, 25.80, PLATES_DIR / "p3_s04_door_light.png", 1.00, 1.10, flicker=True),
            SceneBeat(25.80, 32.50, PLATES_DIR / "p3_s05_curtain_peek.png", 1.00, 1.13, pan_x=-25),
            SceneBeat(32.50, 40.00, PLATES_DIR / "p3_s06_doppelganger_chai.png", 1.00, 1.11, shake_t0=35.8, shake_t1=38.5, shake_amp=5.0),
            SceneBeat(40.00, 49.50, PLATES_DIR / "p3_s07_doppel_smile.png", 1.00, 1.14, mist=True, shake_t0=46.2, shake_t1=49.3, shake_amp=6.0),
            SceneBeat(49.50, 57.90, PLATES_DIR / "p3_s08_phone_main_khud.png", 1.00, 1.11, shake_t0=49.7, shake_t1=52.0, shake_amp=8.0),
            SceneBeat(57.90, 64.78, PLATES_DIR / "p3_s09_call_cut.png", 1.02, 1.12, shake_t0=62.1, shake_t1=63.2, shake_amp=10.0, fx="static_flash"),
            SceneBeat(64.78, dur + 0.1, PLATES_DIR / "p3_s10_door_opening.png", 1.00, 1.14, mist=True, shake_t0=66.8, shake_t1=69.3, shake_amp=7.0),
        ]
    else:
        title = "FLOOR -3"
        scenes = [
            SceneBeat(0.00, 7.40, PLATES_DIR / "p4_s01_empty_flat.png", 1.00, 1.09, mist=True),
            SceneBeat(7.40, 15.50, PLATES_DIR / "p4_s01_empty_flat.png", 1.09, 1.18, pan_x=24, mist=True, fx="cold_tint"),
            SceneBeat(15.50, 25.00, PLATES_DIR / "p4_s03_table_register.png", 1.00, 1.10, shake_t0=15.6, shake_t1=17.5, shake_amp=5.0),
            SceneBeat(25.00, 31.10, PLATES_DIR / "p4_s04_washroom_splash.png", 1.00, 1.11, mist=True),
            SceneBeat(31.10, 38.00, PLATES_DIR / "p4_s05_mirror_white_eye.png", 1.02, 1.15, shake_t0=31.1, shake_t1=37.4, shake_amp=9.0, fx="white_eye_pulse"),
            SceneBeat(38.00, 48.30, ILL_DIR / "p1_s09_register_entry.jpg", 1.00, 1.10, flicker=True, shake_t0=38.8, shake_t1=40.2, shake_amp=6.0),
            SceneBeat(48.30, 61.20, PLATES_DIR / "p4_s07_two_rules.png", 1.00, 1.09),
            SceneBeat(61.20, dur + 0.1, PLATES_DIR / "p4_s08_countdown.png", 1.00, 1.13, shake_t0=68.5, shake_t1=71.5, shake_amp=8.0, fx="crimson_pulse"),
        ]
    return title, scenes


# =============================================================================
# 4. PRE-BAKED STATIC ASSETS + COMPOSITOR
# =============================================================================
def build_vignette_mask() -> np.ndarray:
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.58)
    ny = (yy - H * 0.48) / (H * 0.58)
    r = np.sqrt(nx * nx + ny * ny)
    vig = np.clip(1.0 - 0.58 * np.power(np.clip(r - 0.38, 0.0, 2.0), 1.6), 0.18, 1.0)
    return vig[:, :, None]


def load_plate_scaled(path: Path) -> Image.Image:
    # Pre-scale slightly oversized (1260x2240) so Ken Burns zoom/pan never blurs or clips
    im = Image.open(path).convert("RGB")
    return im.resize((1260, 2240), Image.Resampling.LANCZOS)


def draw_text_with_stroke(draw: ImageDraw.ImageDraw, pos, text, font, fill, stroke_fill, stroke_w, anchor="mm"):
    draw.text(pos, text, font=font, fill=fill, stroke_width=stroke_w, stroke_fill=stroke_fill, anchor=anchor)


def render_part(part: int):
    vo_path = REPO_DIR / "audio" / f"floor_minus2_part{part}_vo.wav"
    srt_path = REPO_DIR / "srt" / f"floor_minus2_part{part}_vo.srt"
    out_dir = REPO_DIR / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / f"floor_minus2_part{part}_zelva_1080p.mp4"

    dur = get_wav_duration(vo_path)
    total_frames = int(math.ceil(dur * FPS))
    cues = load_srt_chunks(srt_path)
    title_text, scenes = get_part_config(part, dur)

    print(f"[Part {part}] Duration={dur:.2f}s | Frames={total_frames} | SubChunks={len(cues)} | Scenes={len(scenes)}")

    sfx_path = REPO_DIR / "output" / f"_tmp_sfx_p{part}.wav"
    raw_vid = REPO_DIR / "output" / f"_tmp_raw_p{part}.mp4"
    generate_horror_sfx(sfx_path, part, dur)

    # Pre-load all unique scene images
    cache: dict[str, Image.Image] = {}
    for sc in scenes:
        key = str(sc.img_path)
        if key not in cache:
            cache[key] = load_plate_scaled(sc.img_path)

    door_l = Image.open(PLATES_DIR / "door_left.png").convert("RGBA") if part == 2 else None
    door_r = Image.open(PLATES_DIR / "door_right.png").convert("RGBA") if part == 2 else None

    vig_mask = build_vignette_mask()
    font_title = ImageFont.truetype(FONT_SERIF_BOLD, 118)
    font_sub = ImageFont.truetype(FONT_SANS_BOLD, 56)
    font_ui = ImageFont.truetype(FONT_MONO_BOLD, 42)
    font_ui_sm = ImageFont.truetype(FONT_MONO_BOLD, 28)

    rng = np.random.default_rng(42 + part)
    # Subtle 35mm film grain (4x4 blocks, gentle amplitude keeps x264 bitrate clean ~25MB)
    grain_tiles = [rng.integers(-4, 5, (H // 4, W // 4, 1), dtype=np.int16).repeat(4, axis=0).repeat(4, axis=1) for _ in range(6)]

    ff_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23", "-maxrate", "4500k", "-bufsize", "9000k", "-pix_fmt", "yuv420p",
        str(raw_vid),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)

    for fi in range(total_frames):
        t = fi / float(FPS)
        # Find active scene
        sc = scenes[-1]
        for s in scenes:
            if s.t0 <= t < s.t1:
                sc = s
                break

        sc_dur = max(0.2, sc.t1 - sc.t0)
        p = clamp((t - sc.t0) / sc_dur, 0.0, 1.0)
        sp = p * p * (3.0 - 2.0 * p)

        # Ken Burns crop from 1260x2240 base plate
        base = cache[str(sc.img_path)]
        zoom = sc.zoom_from + (sc.zoom_to - sc.zoom_from) * sp
        crop_w = int(1260 / zoom)
        crop_h = int(2240 / zoom)

        shake_x, shake_y = 0.0, 0.0
        if sc.shake_t0 <= t <= sc.shake_t1:
            shake_x = math.sin(t * 47.0) * sc.shake_amp
            shake_y = math.cos(t * 39.0) * sc.shake_amp

        cx = 1260 * 0.5 + sc.pan_x * sp + shake_x
        cy = 2240 * 0.5 + sc.pan_y * sp + shake_y
        x0 = int(clamp(cx - crop_w * 0.5, 0, 1260 - crop_w))
        y0 = int(clamp(cy - crop_h * 0.5, 0, 2240 - crop_h))

        frame = base.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((W, H), Image.Resampling.BILINEAR)

        # Flicker modulation
        if sc.flicker:
            fl = math.sin(t * 37.0) * math.sin(t * 17.3)
            if fl > 0.68:
                frame = ImageEnhance.Brightness(frame).enhance(0.58)

        # Part-specific animated overlays
        if sc.fx == "p2_slow_doors" and door_l and door_r:
            close_p = smoothstep(7.2, 14.8, t) * 0.68
            shift = int((1.0 - close_p) * 510)
            frame_rgba = frame.convert("RGBA")
            frame_rgba.alpha_composite(door_l, (-shift, 0))
            frame_rgba.alpha_composite(door_r, (shift, 0))
            frame = frame_rgba.convert("RGB")
        elif sc.fx == "p2_impact_flash" and 50.5 <= t <= 51.0:
            bright = 1.0 + 0.55 * (1.0 - (t - 50.5) / 0.5)
            frame = ImageEnhance.Brightness(frame).enhance(bright)
        elif sc.fx == "static_flash" and 62.1 <= t <= 62.55:
            frame = ImageEnhance.Brightness(frame).enhance(0.45)

        draw = ImageDraw.Draw(frame, "RGBA")

        # Custom crisp vector/text overlays on top of illustrated frames
        if sc.fx == "p1_led_drop":
            floor_txt = "G" if t < 16.5 else ("-1" if t < 19.2 else "-2")
            draw.rectangle([420, 92, 660, 178], fill=(15, 18, 24, 235), outline=(45, 52, 62, 255), width=4)
            draw.text((540, 135), floor_txt, font=font_ui, fill=(230, 75, 60, 255), anchor="mm")
        elif sc.fx == "p1_reg_callout" and t >= 70.6:
            a = int(235 * smoothstep(70.6, 71.4, t))
            draw.rectangle([165, 290, 915, 485], fill=(242, 229, 201, a), outline=(20, 17, 15, a), width=6)
            draw.text((540, 345), "NAME: VIKRAM (FLAT 402)", font=font_ui_sm, fill=(22, 27, 40, a), anchor="mm")
            draw.text((540, 420), "ENTRY TIME: 01:22 AM", font=font_ui, fill=(184, 74, 57, a), anchor="mm")
        elif sc.fx == "key_glint":
            pulse = max(0.0, math.sin((t - sc.t0) * 5.0))
            if pulse > 0.2:
                gx, gy = 530, 1280
                r = int(22 * pulse)
                draw.line([(gx - r * 2, gy), (gx + r * 2, gy)], fill=(242, 229, 201, 210), width=4)
                draw.line([(gx, gy - r * 2), (gx, gy + r * 2)], fill=(242, 229, 201, 210), width=4)
        elif sc.fx == "cold_tint":
            draw.rectangle([0, 0, W, H], fill=(45, 90, 82, 48))
        elif sc.fx == "crimson_pulse":
            pulse = int(42 * (0.5 + 0.5 * math.sin(t * 7.0)))
            draw.rectangle([0, 0, W, H], fill=(168, 30, 30, pulse))

        # Subtle animated mist / dust motes
        if sc.mist:
            for m_i in range(14):
                mx = (m_i * 173 + t * (45 + m_i * 7)) % (W + 160) - 80
                my = 260 + ((m_i * 137) % 1200) + math.sin(t * 1.4 + m_i) * 24
                mr = 6 + (m_i % 4) * 4
                draw.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(210, 232, 234, 34))

        # Apply vignette + film grain via fast numpy math
        arr = np.asarray(frame, dtype=np.float32)
        arr = arr * vig_mask + grain_tiles[fi % len(grain_tiles)]
        frame = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        draw = ImageDraw.Draw(frame, "RGBA")

        # Signature Zelva Opening Title (0.0s -> 2.5s)
        if t < 2.55:
            alpha = int(255 * smoothstep(0.0, 0.35, t) * (1.0 - smoothstep(2.05, 2.55, t)))
            if alpha > 5:
                draw_text_with_stroke(
                    draw, (540, 175), title_text, font_title,
                    fill=(242, 229, 201, alpha),
                    stroke_fill=(20, 17, 15, alpha),
                    stroke_w=10,
                )

        # Safe Shorts Subtitles at ~74% height (y=1415), keeping bottom 18% & right 12% clear!
        active_sub = None
        for c in cues:
            if c.t0 <= t <= c.t1:
                active_sub = c.text
                break
        if active_sub:
            # Wrap cleanly within x <= 930 (leaving right 12% safe for Shorts buttons)
            words = active_sub.split()
            if len(active_sub) > 19 and len(words) >= 2:
                mid = len(words) // 2
                lines_txt = [" ".join(words[:mid]), " ".join(words[mid:])]
            else:
                lines_txt = [active_sub]

            base_y = 1405 if len(lines_txt) == 1 else 1375
            for li, ltxt in enumerate(lines_txt):
                # Warm yellow on dramatic words/numbers, crisp cream-white otherwise
                is_emph = any(k in ltxt.upper() for k in ("-2", "-3", "01:22", "1:22", "1:18", "01:18", "402", "MAIN KHUD", "ASLI VIKRAM", "EK BHI", "LEFT", "RULE"))
                col = (242, 200, 92, 255) if is_emph else (246, 240, 224, 255)
                draw_text_with_stroke(
                    draw, (490, base_y + li * 68), ltxt, font_sub,
                    fill=col, stroke_fill=(14, 12, 11, 255), stroke_w=9
                )

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg video encode failed with rc={rc}")

    # Final Audio Mix: Original VO + Layered Horror SFX normalized to -16 LUFS
    mux_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-i", str(raw_vid), "-i", str(vo_path), "-i", str(sfx_path),
        "-filter_complex",
        "[1:a]aresample=48000,volume=1.18[vo];[2:a]volume=0.52[sfx];[vo][sfx]amix=inputs=2:duration=first:dropout_transition=2,loudnorm=I=-16:TP=-1.5:LRA=11[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(out_mp4),
    ]
    subprocess.run(mux_cmd, check=True)
    sfx_path.unlink(missing_ok=True)
    raw_vid.unlink(missing_ok=True)
    print(f"[Part {part}] Finished -> {out_mp4}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            render_part(int(arg))
    else:
        for p in (1, 2, 3, 4):
            render_part(p)
