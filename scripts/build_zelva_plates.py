#!/usr/bin/env python3
"""
Generates high-DPI (1080x1920) Zelva Studio hand-drawn graphic novel scene plates
using Playwright + Chrome (HTML5 Canvas / SVG ink-wobble filters + extracted Zelva
character cutouts & environment crops).
"""

import base64
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO_DIR = Path("/home/antigravity/successempair-lang/Floor-minus-2")
ILL_DIR = REPO_DIR / "assets" / "illustrations"
CUT_DIR = REPO_DIR / "assets" / "cutouts"
PLATES_DIR = REPO_DIR / "assets" / "plates"
PLATES_DIR.mkdir(parents=True, exist_ok=True)


def b64_uri(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


def load_assets() -> dict[str, str]:
    assets = {}
    for folder in (ILL_DIR, CUT_DIR):
        for p in folder.iterdir():
            if p.is_file():
                assets[p.stem] = b64_uri(p)
    return assets


SHARED_CSS_SVG = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1080px; height: 1920px; overflow: hidden;
  background: #0d111a;
  font-family: 'Liberation Serif', 'DejaVu Serif', Georgia, serif;
}
.scene {
  position: relative; width: 1080px; height: 1920px; overflow: hidden;
  background: #161B28;
}
.bg-cover {
  position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;
}
.ink-filter { filter: url(#inkWobble); }
.paper-overlay {
  position: absolute; inset: 0; pointer-events: none; opacity: 0.16; mix-blend-mode: overlay;
  background-image: radial-gradient(rgba(242,229,201,0.18) 1px, transparent 0),
                    radial-gradient(rgba(20,17,15,0.28) 1px, transparent 0);
  background-size: 6px 6px, 9px 9px;
  background-position: 0 0, 3px 4px;
}
.vignette {
  position: absolute; inset: 0; pointer-events: none;
  background: radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 42%, rgba(8,10,16,0.88) 100%);
}
"""

SHARED_SVG_DEFS = """
<svg width="0" height="0" style="position:absolute">
  <defs>
    <filter id="inkWobble" x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence type="fractalNoise" baseFrequency="0.025" numOctaves="3" result="noise" seed="7"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="3.2" xChannelSelector="R" yChannelSelector="G"/>
    </filter>
    <filter id="heavyInk" x="-5%" y="-5%" width="110%" height="110%">
      <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="2" result="noise" seed="13"/>
      <feDisplacementMap in="SourceGraphic" in2="noise" scale="4.5" xChannelSelector="R" yChannelSelector="G"/>
    </filter>
    <pattern id="crosshatch" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
      <line x1="0" y1="0" x2="0" y2="12" stroke="#14110F" stroke-width="1.6" opacity="0.28"/>
      <line x1="6" y1="0" x2="6" y2="12" stroke="#14110F" stroke-width="1.0" opacity="0.18"/>
    </pattern>
    <pattern id="crosshatchDense" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(-30)">
      <line x1="0" y1="0" x2="0" y2="8" stroke="#14110F" stroke-width="1.8" opacity="0.38"/>
      <line x1="0" y1="4" x2="8" y2="4" stroke="#14110F" stroke-width="1.1" opacity="0.22"/>
    </pattern>
    <linearGradient id="ochreGlow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#E6A94A" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#161B28" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="coldTeal" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#2D5A52" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#161B28" stop-opacity="0.96"/>
    </linearGradient>
  </defs>
</svg>
"""


def wrap_html(body: str) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><style>{SHARED_CSS_SVG}</style></head>
<body>{SHARED_SVG_DEFS}{body}</body>
</html>"""


def build_plates_spec(A: dict[str, str]) -> dict[str, tuple[str, bool]]:
    """Returns dict of filename -> (html_string, transparent_bg_bool)."""
    plates = {}

    # 1. PART 1 SCENE 10: Phone 01:18 AM in dark lift
    plates["p1_s10_phone_118.png"] = (wrap_html(f"""
    <div class="scene">
      <img class="bg-cover" src="{A['p1_s03_lift_drop']}" style="filter: brightness(0.32) saturate(0.55) hue-rotate(175deg) blur(2px);">
      <img src="{A['vikram_shock']}" style="position:absolute; left:130px; top:190px; width:820px; filter: brightness(0.52) contrast(1.2) drop-shadow(0 0 30px #090d14);">
      <div style="position:absolute; inset:0; background: radial-gradient(circle at 52% 62%, rgba(158,224,255,0.34) 0%, rgba(22,27,40,0.82) 60%);"></div>
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <defs>
          <linearGradient id="skinShade" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#9A7052"/><stop offset="50%" stop-color="#C99974"/><stop offset="100%" stop-color="#7D563B"/>
          </linearGradient>
        </defs>
        <g filter="url(#inkWobble)">
          <path d="M 320 1940 L 385 1520 L 580 1540 L 590 1940 Z" fill="#28303B" stroke="#14110F" stroke-width="8"/>
          <path d="M 320 1940 L 385 1520 L 580 1540 L 590 1940 Z" fill="url(#crosshatch)"/>
          <path d="M 350 1550 C 310 1440, 305 1290, 350 1210 L 388 1230 L 385 1555 Z" fill="url(#skinShade)" stroke="#14110F" stroke-width="7"/>
          <rect x="360" y="960" width="380" height="680" rx="34" fill="#181C24" stroke="#14110F" stroke-width="10"/>
          <rect x="380" y="990" width="340" height="610" rx="18" fill="#D8ECED" stroke="#14110F" stroke-width="6"/>
          <rect x="380" y="990" width="340" height="610" rx="18" fill="url(#coldTeal)" opacity="0.22"/>
          <path d="M 732 1140 C 780 1140, 795 1210, 732 1225 Z" fill="url(#skinShade)" stroke="#14110F" stroke-width="7"/>
          <path d="M 732 1240 C 788 1245, 795 1315, 732 1325 Z" fill="url(#skinShade)" stroke="#14110F" stroke-width="7"/>
          <path d="M 732 1340 C 784 1345, 790 1410, 732 1420 Z" fill="url(#skinShade)" stroke="#14110F" stroke-width="7"/>
          <path d="M 350 1355 C 405 1330, 445 1390, 388 1455 C 350 1485, 330 1420, 350 1355 Z" fill="url(#skinShade)" stroke="#14110F" stroke-width="7"/>
          <path d="M 690 1020 L 620 1110 L 650 1165 M 620 1110 L 560 1135" fill="none" stroke="#2B3942" stroke-width="2.5" opacity="0.55"/>
        </g>
        <text x="550" y="1060" text-anchor="middle" font-family="Liberation Sans, sans-serif" font-size="22" font-weight="bold" fill="#23323B" letter-spacing="3">TUESDAY NIGHT</text>
        <text x="550" y="1195" text-anchor="middle" font-family="Liberation Mono, monospace" font-size="112" font-weight="bold" fill="#141B24">01:18</text>
        <text x="550" y="1245" text-anchor="middle" font-family="Liberation Sans, sans-serif" font-size="30" font-weight="bold" fill="#B84A39" letter-spacing="4">AM</text>
        <rect x="425" y="1310" width="250" height="84" rx="12" fill="#161B28" opacity="0.12" stroke="#161B28" stroke-width="3"/>
        <text x="550" y="1348" text-anchor="middle" font-family="Liberation Sans, sans-serif" font-size="20" font-weight="bold" fill="#161B28">NO SIGNAL</text>
        <text x="550" y="1378" text-anchor="middle" font-family="Liberation Mono, monospace" font-size="18" fill="#8C2D22">FLOOR -2</text>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 2. PART 2 SCENE 1: Register flash + shocked Vikram
    plates["p2_s01_register_flash.png"] = (wrap_html(f"""
    <div class="scene">
      <img class="bg-cover" src="{A['p1_s09_register_entry']}" style="filter: brightness(0.65) sepia(0.35) contrast(1.15);">
      <div style="position:absolute; inset:0; background: linear-gradient(180deg, rgba(22,27,40,0.85) 0%, rgba(184,74,57,0.22) 52%, rgba(22,27,40,0.92) 100%);"></div>
      <!-- Stamp box on register -->
      <div style="position:absolute; left:180px; top:390px; width:720px; padding:26px 34px; background:rgba(242,229,201,0.92); border:6px solid #14110F; transform:rotate(-3deg); box-shadow:0 20px 50px rgba(0,0,0,0.75);">
        <div style="font-family:'Liberation Mono', monospace; font-size:28px; font-weight:bold; color:#14110F; letter-spacing:2px;">FLOOR -2 ENTRY LOG</div>
        <div style="height:3px; background:#14110F; margin:12px 0;"></div>
        <div style="font-family:'Liberation Mono', monospace; font-size:34px; font-weight:bold; color:#161B28;">NAME: VIKRAM (402)</div>
        <div style="font-family:'Liberation Mono', monospace; font-size:44px; font-weight:bold; color:#B84A39; margin-top:8px;">TIME: 01:22 AM</div>
      </div>
      <img src="{A['vikram_shock']}" style="position:absolute; left:150px; top:760px; width:780px; filter: drop-shadow(0 0 40px #000) contrast(1.08);">
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 3. PART 2 SCENE 2: Elevator close button + separate closing doors
    plates["p2_s02_close_button_bg.png"] = (wrap_html(f"""
    <div class="scene">
      <img class="bg-cover" src="{A['p1_s02_lift_enter']}" style="filter: brightness(0.42) saturate(0.6) hue-rotate(15deg);">
      <img src="{A['vikram_shock']}" style="position:absolute; left:-40px; top:390px; width:790px; filter: brightness(0.92) contrast(1.1);">
      <!-- Hand-inked Elevator Button Panel on Right -->
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect x="690" y="540" width="300" height="720" rx="16" fill="#3A444D" stroke="#14110F" stroke-width="9"/>
          <rect x="690" y="540" width="300" height="720" rx="16" fill="url(#crosshatch)"/>
          <rect x="730" y="590" width="220" height="90" rx="8" fill="#14181F" stroke="#14110F" stroke-width="6"/>
          <text x="840" y="655" text-anchor="middle" font-family="Liberation Mono, monospace" font-size="56" font-weight="bold" fill="#E64B3C">-2</text>
          <!-- Floor buttons -->
          <circle cx="790" cy="760" r="34" fill="#2A3138" stroke="#14110F" stroke-width="5"/>
          <circle cx="890" cy="760" r="34" fill="#2A3138" stroke="#14110F" stroke-width="5"/>
          <circle cx="790" cy="860" r="34" fill="#2A3138" stroke="#14110F" stroke-width="5"/>
          <circle cx="890" cy="860" r="34" fill="#2A3138" stroke="#14110F" stroke-width="5"/>
          <!-- Glowing CLOSE button -->
          <circle cx="840" cy="1020" r="64" fill="#B84A39" stroke="#14110F" stroke-width="8"/>
          <circle cx="840" cy="1020" r="52" fill="#E6A94A" opacity="0.65"/>
          <text x="840" y="1029" text-anchor="middle" font-family="Liberation Sans, sans-serif" font-size="24" font-weight="bold" fill="#14110F">CLOSE</text>
          <!-- Panic motion arcs + hand smashing button -->
          <path d="M 520 1120 L 795 1020 L 820 1065 L 545 1210 Z" fill="#C99974" stroke="#14110F" stroke-width="7"/>
          <path d="M 740 945 L 710 915 M 840 930 L 840 895 M 935 955 L 965 925" stroke="#F2E5C9" stroke-width="6" stroke-linecap="round"/>
        </g>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # Sliding lift door leaves (transparent PNGs so we can animate sliding in Python!)
    plates["door_left.png"] = (wrap_html("""
    <div style="width:1080px;height:1920px;background:transparent;">
      <svg viewBox="0 0 1080 1920" width="1080" height="1920">
        <g filter="url(#inkWobble)">
          <rect x="0" y="0" width="542" height="1920" fill="#2A353D" stroke="#14110F" stroke-width="10"/>
          <rect x="0" y="0" width="542" height="1920" fill="url(#crosshatch)" opacity="0.65"/>
          <rect x="36" y="80" width="460" height="1760" fill="none" stroke="#1B2228" stroke-width="6"/>
          <rect x="514" y="0" width="28" height="1920" fill="#1A2026" stroke="#14110F" stroke-width="5"/>
        </g>
      </svg>
    </div>"""), True)

    plates["door_right.png"] = (wrap_html("""
    <div style="width:1080px;height:1920px;background:transparent;">
      <svg viewBox="0 0 1080 1920" width="1080" height="1920">
        <g filter="url(#inkWobble)">
          <rect x="538" y="0" width="542" height="1920" fill="#2A353D" stroke="#14110F" stroke-width="10"/>
          <rect x="538" y="0" width="542" height="1920" fill="url(#crosshatch)" opacity="0.65"/>
          <rect x="584" y="80" width="460" height="1760" fill="none" stroke="#1B2228" stroke-width="6"/>
          <rect x="538" y="0" width="28" height="1920" fill="#1A2026" stroke="#14110F" stroke-width="5"/>
        </g>
      </svg>
    </div>"""), True)

    # 4. PART 2 SCENE 3: Watchman warning in corridor
    plates["p2_s03_watchman_warn.png"] = (wrap_html(f"""
    <div class="scene">
      <img class="bg-cover" src="{A['p1_s06_watchman_desk']}" style="filter: brightness(0.42) saturate(0.75) blur(3px);">
      <div style="position:absolute; inset:0; background: radial-gradient(circle at 50% 35%, rgba(45,90,82,0.45) 0%, rgba(16,20,30,0.92) 78%);"></div>
      <img src="{A['watchman_white_eyes']}" style="position:absolute; left:110px; top:380px; width:870px; filter: contrast(1.1) drop-shadow(0 0 36px rgba(0,0,0,0.9));">
      <div style="position:absolute; left:80px; top:1400px; width:460px; height:460px; background:radial-gradient(circle, rgba(230,169,74,0.45) 0%, rgba(230,169,74,0) 70%); pointer-events:none;"></div>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 5. PART 2 SCENE 4: Empty corridor background + running shadowed neighbors
    plates["p2_s04_corridor_chase.png"] = (wrap_html(f"""
    <div class="scene">
      <!-- Zoom into the deep corridor center from p1_s05 so Vikram shoulder is cropped out -->
      <img src="{A['p1_s05_corridor']}" style="position:absolute; left:-460px; top:-160px; width:1780px; height:2420px; object-fit:cover; filter: brightness(0.75) contrast(1.15);">
      <div style="position:absolute; inset:0; background: radial-gradient(circle at 50% 50%, rgba(45,90,82,0.15) 15%, rgba(12,15,24,0.82) 100%);"></div>
      <!-- 5 hand-inked sprinting figures in perspective down the corridor -->
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <!-- Center lead runner (Sharma ji) -->
          <g transform="translate(540, 1080) scale(1.15)">
            <ellipse cx="0" cy="-165" rx="34" ry="42" fill="#181E28" stroke="#14110F" stroke-width="6"/>
            <path d="M -55 -115 C -30 -130, 30 -130, 55 -115 L 72 60 L 22 65 L 48 220 L 12 225 L -6 85 L -32 215 L -66 205 L -35 55 L -75 25 Z" fill="#1A222D" stroke="#14110F" stroke-width="6"/>
            <ellipse cx="-12" cy="-168" rx="9" ry="5" fill="#F2E5C9"/>
            <ellipse cx="14" cy="-168" rx="9" ry="5" fill="#F2E5C9"/>
            <path d="M -16 -144 Q 2 -132 20 -144" fill="none" stroke="#F2E5C9" stroke-width="3.5"/>
          </g>
          <!-- Left runner (Aunty in shawl) -->
          <g transform="translate(320, 1040) scale(0.92)">
            <ellipse cx="0" cy="-165" rx="32" ry="40" fill="#211A22" stroke="#14110F" stroke-width="6"/>
            <path d="M -58 -120 Q 0 -135 58 -120 L 68 110 L 35 215 L 2 215 L -10 110 L -45 215 L -75 205 Z" fill="#2A2029" stroke="#14110F" stroke-width="6"/>
            <ellipse cx="-11" cy="-168" rx="8" ry="4.5" fill="#F2E5C9"/>
            <ellipse cx="13" cy="-168" rx="8" ry="4.5" fill="#F2E5C9"/>
          </g>
          <!-- Right runner -->
          <g transform="translate(755, 1030) scale(0.90)">
            <ellipse cx="0" cy="-165" rx="32" ry="40" fill="#182026" stroke="#14110F" stroke-width="6"/>
            <path d="M -52 -118 Q 0 -130 52 -118 L 62 70 L 32 210 L -2 210 L -15 80 L -48 205 L -72 195 Z" fill="#1B262D" stroke="#14110F" stroke-width="6"/>
            <ellipse cx="-11" cy="-168" rx="8" ry="4.5" fill="#F2E5C9"/>
            <ellipse cx="13" cy="-168" rx="8" ry="4.5" fill="#F2E5C9"/>
          </g>
          <!-- 2 far background runners -->
          <g transform="translate(445, 955) scale(0.55)" opacity="0.85">
            <circle cx="0" cy="-160" r="32" fill="#121720"/><path d="M-45,-120 L45,-120 L55,90 L-55,90 Z" fill="#121720"/>
            <circle cx="-10" cy="-162" r="6" fill="#F2E5C9"/><circle cx="10" cy="-162" r="6" fill="#F2E5C9"/>
          </g>
          <g transform="translate(645, 950) scale(0.52)" opacity="0.85">
            <circle cx="0" cy="-160" r="32" fill="#121720"/><path d="M-45,-120 L45,-120 L55,90 L-55,90 Z" fill="#121720"/>
            <circle cx="-10" cy="-162" r="6" fill="#F2E5C9"/><circle cx="10" cy="-162" r="6" fill="#F2E5C9"/>
          </g>
        </g>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 6. PART 2 SCENE 5: Creepy smiling white-eyed neighbors emerging from fog (Chiaroscuro graphic novel style)
    plates["p2_s05_neighbors_closeup.png"] = (wrap_html(f"""
    <div class="scene">
      <img src="{A['p1_s05_corridor']}" style="position:absolute; left:-420px; top:-120px; width:1750px; height:2350px; object-fit:cover; filter: brightness(0.42) contrast(1.25) blur(3px);">
      <div style="position:absolute; inset:0; background: radial-gradient(circle at 50% 35%, rgba(164,218,214,0.22) 0%, rgba(12,16,24,0.92) 76%);"></div>
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <defs>
          <radialGradient id="eyeGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="#FFFFFF" stop-opacity="1"/>
            <stop offset="55%" stop-color="#DDEEEE" stop-opacity="0.7"/>
            <stop offset="100%" stop-color="#DDEEEE" stop-opacity="0"/>
          </radialGradient>
          <linearGradient id="rimTeal" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#2D5A52" stop-opacity="0.85"/>
            <stop offset="100%" stop-color="#0D111A" stop-opacity="0.98"/>
          </linearGradient>
        </defs>
        <g filter="url(#inkWobble)">
          <!-- Center shadowy neighbor looming behind -->
          <path d="M 355 540 C 375 300, 705 300, 725 540 L 820 1200 L 260 1200 Z" fill="#0E131D" stroke="#2D5A52" stroke-width="5"/>
          <ellipse cx="485" cy="465" rx="34" ry="18" fill="url(#eyeGlow)"/>
          <ellipse cx="595" cy="465" rx="34" ry="18" fill="url(#eyeGlow)"/>
          <ellipse cx="485" cy="465" rx="19" ry="9" fill="#F4F8FA"/>
          <ellipse cx="595" cy="465" rx="19" ry="9" fill="#F4F8FA"/>
          <path d="M 480 540 Q 540 582 600 540" fill="none" stroke="#8FA8A8" stroke-width="5" stroke-linecap="round" opacity="0.65"/>

          <!-- Left: 3rd Floor Aunty emerging from mist in dark shawl silhouette -->
          <g transform="translate(265, 980)">
            <path d="M -250 940 L -210 110 C -150 -10, 150 -10, 210 110 L 245 940 Z" fill="#181217" stroke="#5A3735" stroke-width="5"/>
            <path d="M -250 940 L -210 110 C -150 -10, 150 -10, 210 110 L 245 940 Z" fill="url(#crosshatchDense)"/>
            <!-- Head + saree/shawl hood contour -->
            <path d="M -155 -195 C -175 -390, 175 -390, 155 -195 C 160 -55, 110 35, 0 42 C -110 35, -160 -55, -155 -195 Z" fill="#151923" stroke="#6E8B8A" stroke-width="5"/>
            <path d="M -115 -225 C -120 -330, 120 -330, 115 -225 C 110 -80, 65 5, 0 12 C -65 5, -110 -80, -115 -225 Z" fill="#2A2220" stroke="#14110F" stroke-width="6"/>
            <!-- Eerie glowing white eyes & subtle pale grin in deep shadow -->
            <ellipse cx="-48" cy="-190" rx="40" ry="22" fill="url(#eyeGlow)"/>
            <ellipse cx="48" cy="-190" rx="40" ry="22" fill="url(#eyeGlow)"/>
            <ellipse cx="-48" cy="-190" rx="23" ry="11" fill="#F4F8FA"/>
            <ellipse cx="48" cy="-190" rx="23" ry="11" fill="#F4F8FA"/>
            <path d="M -56 -88 Q 0 -32 56 -88 Q 0 -64 -56 -88 Z" fill="#CFC8B8" stroke="#14110F" stroke-width="4" opacity="0.82"/>
          </g>

          <!-- Right: Sharma Ji emerging from mist (rim-lit spectacles + mustache) -->
          <g transform="translate(765, 910)">
            <path d="M -255 1010 L -215 95 C -150 -10, 150 -10, 215 95 L 265 1010 Z" fill="#131922" stroke="#4D6E73" stroke-width="5"/>
            <path d="M -255 1010 L -215 95 C -150 -10, 150 -10, 215 95 L 265 1010 Z" fill="url(#crosshatchDense)"/>
            <path d="M -140 -230 C -150 -365, 150 -365, 140 -230 C 132 -65, 78 22, 0 28 C -78 22, -132 -65, -140 -230 Z" fill="#231E1D" stroke="#6E8B8A" stroke-width="5"/>
            <!-- Rim-lit spectacles -->
            <rect x="-108" y="-228" width="96" height="68" rx="12" fill="none" stroke="#9BB5B8" stroke-width="6"/>
            <rect x="12" y="-228" width="96" height="68" rx="12" fill="none" stroke="#9BB5B8" stroke-width="6"/>
            <line x1="-12" y1="-194" x2="12" y2="-194" stroke="#9BB5B8" stroke-width="6"/>
            <!-- Glowing white eyes behind glasses -->
            <ellipse cx="-60" cy="-194" rx="42" ry="22" fill="url(#eyeGlow)"/>
            <ellipse cx="60" cy="-194" rx="42" ry="22" fill="url(#eyeGlow)"/>
            <ellipse cx="-60" cy="-194" rx="25" ry="12" fill="#F4F8FA"/>
            <ellipse cx="60" cy="-194" rx="25" ry="12" fill="#F4F8FA"/>
            <!-- Mustache shadow + pale wide creepy grin -->
            <path d="M -62 -104 Q 0 -132 62 -104 Z" fill="#10131A"/>
            <path d="M -68 -72 Q 0 -2 68 -72 Q 0 -44 -68 -72 Z" fill="#D8D0C0" stroke="#14110F" stroke-width="4" opacity="0.86"/>
          </g>
        </g>
      </svg>
      <!-- Cold fog bottom sweep -->
      <div style="position:absolute; left:0; right:0; bottom:0; height:640px; background:linear-gradient(180deg, rgba(16,22,30,0) 0%, rgba(22,38,44,0.85) 65%, rgba(12,16,24,0.98) 100%);"></div>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 7. PART 2 SCENE 6: Silent running feet on cold corridor floor
    plates["p2_s06_silent_feet.png"] = (wrap_html(f"""
    <div class="scene">
      <div style="position:absolute; inset:0; background: linear-gradient(180deg, #121722 0%, #1F3238 45%, #0F141C 100%);"></div>
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <polygon points="0,850 1080,850 1080,1920 0,1920" fill="#233438" stroke="#14110F" stroke-width="6"/>
          <polygon points="0,850 1080,850 1080,1920 0,1920" fill="url(#crosshatch)" opacity="0.5"/>
          <line x1="540" y1="850" x2="540" y2="1920" stroke="#14110F" stroke-width="4" opacity="0.45"/>
          <line x1="360" y1="850" x2="80" y2="1920" stroke="#14110F" stroke-width="4" opacity="0.45"/>
          <line x1="720" y1="850" x2="1000" y2="1920" stroke="#14110F" stroke-width="4" opacity="0.45"/>
          <line x1="0" y1="1080" x2="1080" y2="1080" stroke="#14110F" stroke-width="4" opacity="0.35"/>
          <line x1="0" y1="1380" x2="1080" y2="1380" stroke="#14110F" stroke-width="4" opacity="0.35"/>
          <!-- Left pair of running trousers & shoes hovering silently -->
          <path d="M 110 220 L 290 220 L 340 940 L 185 955 Z" fill="#181D26" stroke="#14110F" stroke-width="8"/>
          <path d="M 110 220 L 290 220 L 340 940 L 185 955 Z" fill="url(#crosshatchDense)"/>
          <path d="M 185 955 L 345 940 L 385 1030 L 175 1045 Z" fill="#111318" stroke="#14110F" stroke-width="8"/>
          <path d="M 330 220 L 500 220 L 595 790 L 445 820 Z" fill="#131820" stroke="#14110F" stroke-width="8"/>
          <path d="M 445 820 L 595 790 L 650 875 L 440 905 Z" fill="#101217" stroke="#14110F" stroke-width="8"/>
          <!-- Foreground close-up sprinting foot -->
          <path d="M 590 180 L 890 180 L 940 1180 L 640 1190 Z" fill="#462523" stroke="#14110F" stroke-width="9"/>
          <path d="M 590 180 L 890 180 L 940 1180 L 640 1190 Z" fill="url(#crosshatchDense)"/>
          <path d="M 690 1190 L 870 1185 L 910 1320 L 620 1345 Z" fill="#9A7860" stroke="#14110F" stroke-width="8"/>
          <path d="M 615 1315 L 920 1295 L 940 1355 L 605 1380 Z" fill="#1B1513" stroke="#14110F" stroke-width="7"/>
          <ellipse cx="760" cy="1420" rx="220" ry="24" fill="#9FD0CC" opacity="0.16"/>
          <ellipse cx="275" cy="1095" rx="170" ry="18" fill="#9FD0CC" opacity="0.15"/>
        </g>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 8. PART 2 SCENE 7: Pale hand wedged in elevator door + Vikram smashing bag
    plates["p2_s07_hand_smash.png"] = (wrap_html(f"""
    <div class="scene">
      <img class="bg-cover" src="{A['p1_s04_cold_mist']}" style="filter: brightness(0.65) contrast(1.15);">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <defs>
          <linearGradient id="bagGrad" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#7B6950"/><stop offset="100%" stop-color="#453A2B"/>
          </linearGradient>
          <linearGradient id="paleHand" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#DCE6E6"/><stop offset="100%" stop-color="#92A4A6"/>
          </linearGradient>
        </defs>
        <g filter="url(#inkWobble)">
          <!-- Closing right door edge jamming against hand -->
          <rect x="650" y="0" width="430" height="1920" fill="#232D36" stroke="#14110F" stroke-width="11"/>
          <rect x="650" y="0" width="430" height="1920" fill="url(#crosshatchDense)"/>
          <rect x="0" y="0" width="250" height="1920" fill="#1E2730" stroke="#14110F" stroke-width="11"/>
          <rect x="0" y="0" width="250" height="1920" fill="url(#crosshatchDense)"/>
          <!-- Detailed crosshatched pale hand wedged tightly in gap -->
          <path d="M 730 855 L 555 820 L 425 848 L 545 876 L 405 910 L 540 936 L 425 978 L 560 990 L 730 968 Z" fill="url(#paleHand)" stroke="#14110F" stroke-width="8"/>
          <path d="M 555 820 L 545 985 M 480 850 L 520 860 M 465 908 L 515 915" stroke="#14110F" stroke-width="4" opacity="0.65"/>
          <!-- Detailed dark canvas backpack smashing downward -->
          <g transform="translate(460, 625) rotate(26)">
            <path d="M -165 -140 C -165 -195, 165 -195, 165 -140 L 175 180 C 175 220, -175 220, -175 180 Z" fill="url(#bagGrad)" stroke="#14110F" stroke-width="10"/>
            <path d="M -165 -140 C -165 -195, 165 -195, 165 -140 L 175 180 C 175 220, -175 220, -175 180 Z" fill="url(#crosshatch)"/>
            <rect x="-125" y="15" width="250" height="155" rx="18" fill="#524432" stroke="#14110F" stroke-width="7"/>
            <path d="M -165 -30 Q 0 10 165 -30" fill="none" stroke="#14110F" stroke-width="8"/>
            <rect x="-85" y="-50" width="28" height="70" rx="5" fill="#2A241C" stroke="#14110F" stroke-width="5"/>
            <rect x="57" y="-50" width="28" height="70" rx="5" fill="#2A241C" stroke="#14110F" stroke-width="5"/>
          </g>
          <!-- Comic impact burst & speed arcs -->
          <path d="M 240 420 Q 400 470 460 610 M 295 370 Q 465 420 515 580" fill="none" stroke="#F2E5C9" stroke-width="7" stroke-linecap="round"/>
          <polygon points="505,835 552,790 562,838 615,810 578,862 630,900 565,902 540,952 518,898 462,888" fill="#E6A94A" stroke="#14110F" stroke-width="6"/>
        </g>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 9. PART 2 SCENE 8: Vikram slumped in sealed lift
    plates["p2_s08_lift_escaped.png"] = (wrap_html(f"""
    <div class="scene">
      <img class="bg-cover" src="{A['p1_s02_lift_enter']}" style="filter: brightness(0.32) saturate(0.55);">
      <img src="{A['vikram_nervous']}" style="position:absolute; left:155px; top:680px; width:770px; filter: brightness(0.85) contrast(1.12) drop-shadow(0 25px 40px #000);">
      <div style="position:absolute; top:120px; left:360px; width:360px; height:110px; background:#14181F; border:6px solid #14110F; border-radius:10px; display:flex; align-items:center; justify-content:center;">
        <span style="font-family:'Liberation Mono', monospace; font-size:62px; font-weight:bold; color:#E6A94A; letter-spacing:6px;">▲ -1</span>
      </div>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 10. PART 2 SCENE 9: Antique brass key glinting in lift corner
    plates["p2_s09_key_glint.png"] = (wrap_html(f"""
    <div class="scene">
      <div style="position:absolute; inset:0; background: linear-gradient(155deg, #161B28 0%, #232B35 65%, #11151E 100%);"></div>
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <polygon points="0,0 1080,0 1080,980 0,1180" fill="#232D36" stroke="#14110F" stroke-width="8"/>
          <line x1="360" y1="0" x2="360" y2="1115" stroke="#14110F" stroke-width="9"/>
          <polygon points="0,1180 360,1115 1080,980 1080,1920 0,1920" fill="#1C222B" stroke="#14110F" stroke-width="8"/>
          <polygon points="0,1180 360,1115 1080,980 1080,1920 0,1920" fill="url(#crosshatch)"/>
          <polygon points="180,0 560,0 920,1620 260,1620" fill="#E6A94A" opacity="0.14"/>
          <g transform="translate(520, 1280) rotate(-18)">
            <circle cx="-110" cy="0" r="56" fill="none" stroke="#C89E4C" stroke-width="18"/>
            <circle cx="-110" cy="0" r="56" fill="none" stroke="#14110F" stroke-width="6"/>
            <rect x="-54" y="-14" width="210" height="28" fill="#C89E4C" stroke="#14110F" stroke-width="6"/>
            <path d="M 100 14 L 100 62 L 128 62 L 128 14 M 142 14 L 142 52 L 160 52 L 160 14" fill="#C89E4C" stroke="#14110F" stroke-width="5"/>
            <circle cx="-165" cy="18" r="24" fill="none" stroke="#9AA3A8" stroke-width="8"/>
            <rect x="-320" y="-36" width="160" height="96" rx="8" fill="#E8D8B4" stroke="#14110F" stroke-width="6" transform="rotate(-14 -240 12)"/>
          </g>
        </g>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 11. PART 2 SCENE 10 & PART 3 SCENE 3: Key tag reveal (FLAT 402 — ASLI VIKRAM)
    plates["p2_s10_key_tag.png"] = (wrap_html(f"""
    <div class="scene">
      <img class="bg-cover" src="{A['p1_s02_lift_enter']}" style="filter: brightness(0.28) blur(5px);">
      <img src="{A['vikram_shock']}" style="position:absolute; left:170px; top:140px; width:740px; opacity:0.55; filter: blur(2px) brightness(0.65);">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <defs>
          <linearGradient id="handPalm" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#C89974"/><stop offset="100%" stop-color="#7A563C"/>
          </linearGradient>
        </defs>
        <g filter="url(#inkWobble)">
          <!-- Detailed crosshatched wrist & fingers holding brass key -->
          <path d="M 300 1920 L 345 1480 L 420 1320 L 475 1335 L 470 1440 L 560 1390 L 615 1425 L 555 1545 L 575 1920 Z" fill="url(#handPalm)" stroke="#14110F" stroke-width="9"/>
          <path d="M 300 1920 L 345 1480 L 555 1545 L 575 1920 Z" fill="url(#crosshatch)"/>
          <path d="M 380 1480 Q 430 1460 475 1495 M 415 1545 Q 470 1530 515 1565" fill="none" stroke="#14110F" stroke-width="5"/>
          <!-- Tarnished brass key with inner shading -->
          <g transform="translate(520, 1265) rotate(-32)">
            <circle cx="0" cy="0" r="68" fill="#C99944" stroke="#14110F" stroke-width="8"/>
            <circle cx="0" cy="0" r="28" fill="#161B28" stroke="#14110F" stroke-width="6"/>
            <rect x="65" y="-18" width="240" height="36" fill="#C99944" stroke="#14110F" stroke-width="8"/>
            <rect x="65" y="-18" width="240" height="36" fill="url(#crosshatch)"/>
            <rect x="235" y="18" width="26" height="58" fill="#C99944" stroke="#14110F" stroke-width="6"/>
            <rect x="275" y="18" width="26" height="44" fill="#C99944" stroke="#14110F" stroke-width="6"/>
          </g>
          <!-- Hanging Aged Cream Key Tag -->
          <g transform="translate(540, 860) rotate(4)">
            <circle cx="0" cy="-140" r="24" fill="none" stroke="#B6C0C7" stroke-width="10"/>
            <path d="M -210 -120 L 210 -120 L 245 -50 L 245 140 L -245 140 L -245 -50 Z" fill="#EADBB9" stroke="#14110F" stroke-width="9"/>
            <path d="M -210 -120 L 210 -120 L 245 -50 L 245 140 L -245 140 L -245 -50 Z" fill="url(#crosshatch)" opacity="0.35"/>
            <circle cx="0" cy="-82" r="14" fill="#161B28" stroke="#14110F" stroke-width="5"/>
            <line x1="-195" y1="-20" x2="195" y2="-20" stroke="#14110F" stroke-width="3" opacity="0.35"/>
          </g>
        </g>
        <g transform="translate(540, 860) rotate(4)">
          <text x="0" y="34" text-anchor="middle" font-family="Liberation Mono, monospace" font-size="56" font-weight="bold" fill="#14110F">FLAT 402</text>
          <text x="0" y="102" text-anchor="middle" font-family="Liberation Mono, monospace" font-size="44" font-weight="bold" fill="#B84A39">ASLI VIKRAM</text>
        </g>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 12. PART 3 SCENE 1: Running out into dark ground floor lobby
    plates["p3_s01_lobby_run.png"] = (wrap_html(f"""
    <div class="scene">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect width="1080" height="1920" fill="#161B28"/>
          <!-- Lobby walls & elevator open behind -->
          <polygon points="0,0 320,280 320,1360 0,1920" fill="#212936" stroke="#14110F" stroke-width="8"/>
          <polygon points="1080,0 760,280 760,1360 1080,1920" fill="#212936" stroke="#14110F" stroke-width="8"/>
          <rect x="320" y="280" width="440" height="1080" fill="#111620" stroke="#14110F" stroke-width="8"/>
          <!-- Open lift glowing cold cyan behind -->
          <rect x="420" y="470" width="240" height="580" fill="#2D5A52" stroke="#14110F" stroke-width="8"/>
          <rect x="455" y="510" width="170" height="540" fill="#0B1118"/>
          <!-- Floor perspective -->
          <polygon points="320,1360 760,1360 1080,1920 0,1920" fill="#1C232E" stroke="#14110F" stroke-width="7"/>
          <!-- Speed lines -->
          <path d="M 100 500 L 240 600 M 980 480 L 820 590 M 70 1100 L 210 1040 M 1010 1080 L 860 1030" stroke="#F2E5C9" stroke-width="5" opacity="0.45"/>
        </g>
      </svg>
      <img src="{A['vikram_shock']}" style="position:absolute; left:155px; top:560px; width:770px; transform:rotate(-4deg); filter: brightness(0.88) drop-shadow(0 25px 40px #000);">
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 13. PART 3 SCENE 2: Running up concrete stairs to Flat 402
    plates["p3_s02_stairs_402.png"] = (wrap_html(f"""
    <div class="scene">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect width="1080" height="1920" fill="#161B28"/>
          <!-- Warm stairwell overhead bulb -->
          <circle cx="540" cy="220" r="320" fill="url(#ochreGlow)"/>
          <circle cx="540" cy="180" r="24" fill="#F2E5C9" stroke="#14110F" stroke-width="5"/>
          <!-- Flat 402 wooden door at top landing -->
          <rect x="330" y="340" width="420" height="720" fill="#4E3524" stroke="#14110F" stroke-width="9"/>
          <rect x="330" y="340" width="420" height="720" fill="url(#crosshatch)"/>
          <rect x="370" y="390" width="340" height="630" fill="none" stroke="#14110F" stroke-width="5"/>
          <!-- Concrete staircase steps ascending from bottom -->
          <polygon points="0,1920 1080,1920 1080,1740 0,1740" fill="#2A323D" stroke="#14110F" stroke-width="7"/>
          <polygon points="40,1740 1040,1740 1040,1580 40,1580" fill="#242C36" stroke="#14110F" stroke-width="7"/>
          <polygon points="90,1580 990,1580 990,1430 90,1430" fill="#1F2630" stroke="#14110F" stroke-width="7"/>
          <polygon points="150,1430 930,1430 930,1290 150,1290" fill="#1B212B" stroke="#14110F" stroke-width="7"/>
          <polygon points="210,1290 870,1290 870,1060 210,1060" fill="#212833" stroke="#14110F" stroke-width="7"/>
          <!-- Iron railing -->
          <line x1="120" y1="1850" x2="270" y2="1050" stroke="#14110F" stroke-width="14"/>
          <line x1="960" y1="1850" x2="810" y2="1050" stroke="#14110F" stroke-width="14"/>
        </g>
        <text x="540" y="495" text-anchor="middle" font-family="Liberation Serif, serif" font-size="78" font-weight="bold" fill="#E6A94A" stroke="#14110F" stroke-width="3">402</text>
      </svg>
      <img src="{A['vikram_nervous']}" style="position:absolute; left:240px; top:690px; width:600px; filter: brightness(0.86) drop-shadow(0 20px 30px #000);">
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 14. PART 3 SCENE 4: Locked door 402 with eerie amber light under door & window
    plates["p3_s04_door_light.png"] = (wrap_html(f"""
    <div class="scene">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect width="1080" height="1920" fill="#161B28"/>
          <!-- Hallway concrete wall -->
          <rect x="0" y="0" width="1080" height="1520" fill="#232B34"/>
          <rect x="0" y="1520" width="1080" height="400" fill="#1A2028" stroke="#14110F" stroke-width="7"/>
          <!-- Left: Heavy Wooden Door 402 with exterior padlock -->
          <rect x="90" y="290" width="470" height="1230" fill="#463022" stroke="#14110F" stroke-width="10"/>
          <rect x="90" y="290" width="470" height="1230" fill="url(#crosshatch)"/>
          <!-- Bright eerie warm amber glow spilling under the door! -->
          <polygon points="90,1520 560,1520 710,1780 10,1780" fill="#E6A94A" opacity="0.58"/>
          <rect x="95" y="1508" width="460" height="16" fill="#F2E5C9"/>
          <!-- Padlock outside -->
          <path d="M 480 885 C 480 845, 535 845, 535 885 L 535 920 L 480 920 Z" fill="none" stroke="#C89E4C" stroke-width="12"/>
          <rect x="468" y="915" width="78" height="86" rx="8" fill="#B58939" stroke="#14110F" stroke-width="7"/>
          <!-- Right: Curtained Window glowing warm ochre inside -->
          <rect x="640" y="420" width="350" height="580" fill="#E6A94A" stroke="#14110F" stroke-width="10"/>
          <!-- Semi-drawn dark curtain over window -->
          <path d="M 640 420 L 960 420 L 950 1000 L 640 1000 Z" fill="#2A3A40" opacity="0.86" stroke="#14110F" stroke-width="6"/>
          <rect x="955" y="425" width="30" height="570" fill="#F2E5C9" opacity="0.9"/>
          <line x1="640" y1="710" x2="990" y2="710" stroke="#14110F" stroke-width="10"/>
        </g>
        <text x="325" y="510" text-anchor="middle" font-family="Liberation Serif, serif" font-size="94" font-weight="bold" fill="#E6A94A">402</text>
      </svg>
      <img src="{A['vikram_nervous']}" style="position:absolute; left:490px; top:820px; width:560px; filter: brightness(0.75) drop-shadow(-10px 0 25px rgba(230,169,74,0.35));">
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 15. PART 3 SCENE 5: Hand pulling back curtain, terrified eye peeking
    plates["p3_s05_curtain_peek.png"] = (wrap_html(f"""
    <div class="scene">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect width="1080" height="1920" fill="#161B28"/>
          <!-- Warm lit interior glow through narrow window gap -->
          <rect x="440" y="180" width="560" height="1560" fill="#E6A94A" opacity="0.28"/>
          <!-- Curtain fabric pulled left by trembling hand -->
          <path d="M 0 0 L 530 0 C 500 540, 440 860, 560 1240 L 620 1920 L 0 1920 Z" fill="#233038" stroke="#14110F" stroke-width="10"/>
          <path d="M 0 0 L 530 0 C 500 540, 440 860, 560 1240 L 620 1920 L 0 1920 Z" fill="url(#crosshatchDense)"/>
          <!-- Hand gripping curtain edge -->
          <path d="M 430 820 C 495 795, 575 820, 585 885 C 580 945, 515 965, 445 940 Z" fill="#C4936E" stroke="#14110F" stroke-width="8"/>
          <line x1="510" y1="840" x2="575" y2="855" stroke="#14110F" stroke-width="5"/>
          <line x1="505" y1="885" x2="575" y2="895" stroke="#14110F" stroke-width="5"/>
        </g>
      </svg>
      <!-- Close-up Vikram terrified face peering around edge -->
      <img src="{A['vikram_shock']}" style="position:absolute; left:360px; top:320px; width:1080px; filter: contrast(1.18) drop-shadow(-20px 0 40px #000);">
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 16. PART 3 SCENE 6: Doppelganger Vikram calmly drinking chai inside Flat 402
    plates["p3_s06_doppelganger_chai.png"] = (wrap_html(f"""
    <div class="scene">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <!-- Warm amber apartment dining room -->
          <rect width="1080" height="1920" fill="#4E3422"/>
          <circle cx="540" cy="420" r="680" fill="#E6A94A" opacity="0.45"/>
          <rect x="0" y="0" width="1080" height="1920" fill="url(#crosshatch)" opacity="0.35"/>
          <!-- Hanging ceiling lamp -->
          <line x1="540" y1="0" x2="540" y2="290" stroke="#14110F" stroke-width="8"/>
          <polygon points="440,290 640,290 695,380 385,380" fill="#B84A39" stroke="#14110F" stroke-width="8"/>
          <ellipse cx="540" cy="380" rx="85" ry="22" fill="#F2E5C9"/>
        </g>
      </svg>
      <!-- Doppelganger Vikram sitting calmly -->
      <img src="{A['vikram_tired']}" style="position:absolute; left:210px; top:480px; width:660px; filter: sepia(0.18) saturate(1.1) contrast(1.08);">
      <!-- Foreground Wooden Dining Table + Steaming Chai Cup + Window Mullions -->
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <!-- Dining table -->
          <polygon points="70,1210 1010,1210 1080,1520 0,1520" fill="#633D26" stroke="#14110F" stroke-width="9"/>
          <rect x="0" y="1520" width="1080" height="400" fill="#3B2316" stroke="#14110F" stroke-width="9"/>
          <!-- Ceramic Chai Cup + Saucer -->
          <ellipse cx="555" cy="1335" rx="74" ry="20" fill="#D9CEB8" stroke="#14110F" stroke-width="6"/>
          <path d="M 505 1245 L 605 1245 L 592 1328 C 580 1340, 530 1340, 518 1328 Z" fill="#F2E5C9" stroke="#14110F" stroke-width="6"/>
          <path d="M 602 1265 C 635 1265, 635 1310, 598 1310" fill="none" stroke="#14110F" stroke-width="7"/>
          <!-- Rising steam curls -->
          <path d="M 540 1225 Q 520 1170 555 1115 Q 575 1075 545 1030" fill="none" stroke="#F2E5C9" stroke-width="5" opacity="0.72" stroke-linecap="round"/>
          <path d="M 575 1230 Q 595 1175 565 1120" fill="none" stroke="#F2E5C9" stroke-width="4" opacity="0.6" stroke-linecap="round"/>
          <!-- Outer dark window frame border -->
          <rect x="0" y="0" width="1080" height="1920" fill="none" stroke="#14110F" stroke-width="110"/>
          <line x1="0" y1="960" x2="1080" y2="960" stroke="#14110F" stroke-width="26"/>
          <line x1="540" y1="0" x2="540" y2="1920" stroke="#14110F" stroke-width="22"/>
        </g>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 17. PART 3 SCENE 7: Doppelganger tight face through misted glass smiling!
    plates["p3_s07_doppel_smile.png"] = (wrap_html(f"""
    <div class="scene">
      <div style="position:absolute; inset:0; background: radial-gradient(circle at 50% 45%, #5C3D28 0%, #161B28 92%);"></div>
      <img src="{A['vikram_doppel_smile']}" style="position:absolute; left:-90px; top:220px; width:1260px; filter: contrast(1.18) sepia(0.18);">
      <!-- Soft radial condensation breath fog on window glass -->
      <div style="position:absolute; left:140px; top:720px; width:800px; height:620px; background:radial-gradient(circle, rgba(221,234,232,0.34) 0%, rgba(221,234,232,0.12) 45%, rgba(221,234,232,0) 75%); pointer-events:none;"></div>
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect x="0" y="0" width="1080" height="1920" fill="none" stroke="#14110F" stroke-width="90"/>
          <line x1="0" y1="980" x2="1080" y2="980" stroke="#14110F" stroke-width="24"/>
        </g>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 18. PART 3 SCENE 8: Phone buzzing - Caller "MAIN KHUD"
    plates["p3_s08_phone_main_khud.png"] = (wrap_html(f"""
    <div class="scene">
      <div style="position:absolute; inset:0; background: #121722;"></div>
      <img src="{A['vikram_shock']}" style="position:absolute; left:150px; top:140px; width:780px; filter: brightness(0.62) contrast(1.2);">
      <div style="position:absolute; inset:0; background: radial-gradient(circle at 50% 66%, rgba(230,169,74,0.28) 0%, rgba(16,20,30,0.86) 62%);"></div>
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <path d="M 320 1940 L 385 1520 L 580 1540 L 590 1940 Z" fill="#28303B" stroke="#14110F" stroke-width="8"/>
          <rect x="350" y="920" width="400" height="710" rx="34" fill="#181C24" stroke="#14110F" stroke-width="10"/>
          <rect x="372" y="955" width="356" height="635" rx="18" fill="#1C2430" stroke="#14110F" stroke-width="6"/>
          <!-- Vibrate wave lines -->
          <path d="M 320 1080 Q 290 1160 320 1240 M 285 1040 Q 245 1160 285 1280" fill="none" stroke="#E6A94A" stroke-width="6" stroke-linecap="round"/>
          <path d="M 780 1080 Q 810 1160 780 1240 M 815 1040 Q 855 1160 815 1280" fill="none" stroke="#E6A94A" stroke-width="6" stroke-linecap="round"/>
          <!-- Answer / Decline buttons -->
          <circle cx="465" cy="1470" r="46" fill="#2D5A52" stroke="#14110F" stroke-width="6"/>
          <circle cx="635" cy="1470" r="46" fill="#B84A39" stroke="#14110F" stroke-width="6"/>
        </g>
        <text x="550" y="1045" text-anchor="middle" font-family="Liberation Sans, sans-serif" font-size="24" font-weight="bold" fill="#E6A94A" letter-spacing="4">INCOMING CALL</text>
        <circle cx="550" cy="1155" r="58" fill="#2A3442" stroke="#E6A94A" stroke-width="4"/>
        <text x="550" y="1175" text-anchor="middle" font-family="Liberation Serif, serif" font-size="52" font-weight="bold" fill="#F2E5C9">V</text>
        <text x="550" y="1285" text-anchor="middle" font-family="Liberation Sans, sans-serif" font-size="48" font-weight="bold" fill="#F2E5C9">MAIN KHUD</text>
        <text x="550" y="1335" text-anchor="middle" font-family="Liberation Mono, monospace" font-size="22" fill="#B84A39">CALLING FROM: FLAT 402</text>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 19. PART 3 SCENE 9: Call cuts off, empty chair inside window
    plates["p3_s09_call_cut.png"] = (wrap_html(f"""
    <div class="scene">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect width="1080" height="1920" fill="#161B28"/>
          <!-- Window on right showing EMPTY chair + teacup -->
          <rect x="460" y="260" width="540" height="840" fill="#463020" stroke="#14110F" stroke-width="12"/>
          <!-- Empty wooden chair back -->
          <rect x="640" y="540" width="180" height="240" fill="#2D1D14" stroke="#14110F" stroke-width="8"/>
          <!-- Dining table + cup -->
          <rect x="470" y="760" width="520" height="330" fill="#5A3722" stroke="#14110F" stroke-width="8"/>
          <path d="M 695 705 L 765 705 L 755 760 L 705 760 Z" fill="#F2E5C9" stroke="#14110F" stroke-width="5"/>
          <line x1="460" y1="680" x2="1000" y2="680" stroke="#14110F" stroke-width="16"/>
          <line x1="730" y1="260" x2="730" y2="1100" stroke="#14110F" stroke-width="16"/>
        </g>
      </svg>
      <img src="{A['vikram_shock']}" style="position:absolute; left:-40px; top:540px; width:740px; filter: contrast(1.15) drop-shadow(0 25px 40px #000);">
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 20. PART 3 SCENE 10 & PART 4 SCENE 1: Door of Flat 402 slowly opening / wide open empty flat
    plates["p3_s10_door_opening.png"] = (wrap_html(f"""
    <div class="scene">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect width="1080" height="1920" fill="#161B28"/>
          <!-- Wall -->
          <rect x="0" y="0" width="1080" height="1560" fill="#212933"/>
          <rect x="0" y="1560" width="1080" height="360" fill="#192028" stroke="#14110F" stroke-width="8"/>
          <!-- Pitch black doorway opening -->
          <rect x="200" y="210" width="680" height="1350" fill="#07090F" stroke="#14110F" stroke-width="12"/>
          <!-- Door swinging inward in perspective -->
          <polygon points="200,210 560,295 560,1475 200,1560" fill="#463022" stroke="#14110F" stroke-width="10"/>
          <polygon points="200,210 560,295 560,1475 200,1560" fill="url(#crosshatch)"/>
          <!-- Cold teal mist creeping out from black gap -->
          <ellipse cx="690" cy="1480" rx="260" ry="120" fill="#2D5A52" opacity="0.45"/>
          <ellipse cx="620" cy="1540" rx="320" ry="85" fill="#CFE6E4" opacity="0.18"/>
        </g>
        <text x="380" y="470" text-anchor="middle" font-family="Liberation Serif, serif" font-size="78" font-weight="bold" fill="#E6A94A" transform="skewY(12)">402</text>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 21. PART 4 SCENE 1 & 2: Empty freezing flat interior
    plates["p4_s01_empty_flat.png"] = (wrap_html(f"""
    <div class="scene">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect width="1080" height="1920" fill="#161B28"/>
          <!-- Cold indigo/teal walls -->
          <polygon points="0,0 220,240 220,1280 0,1920" fill="#1C2833" stroke="#14110F" stroke-width="8"/>
          <polygon points="1080,0 860,240 860,1280 1080,1920" fill="#1C2833" stroke="#14110F" stroke-width="8"/>
          <rect x="220" y="240" width="640" height="1040" fill="#17222B" stroke="#14110F" stroke-width="8"/>
          <polygon points="220,1280 860,1280 1080,1920 0,1920" fill="#1E2B36" stroke="#14110F" stroke-width="8"/>
          <!-- Frosted window on back wall -->
          <rect x="350" y="380" width="380" height="440" fill="#2D5A52" opacity="0.45" stroke="#14110F" stroke-width="9"/>
          <line x1="540" y1="380" x2="540" y2="820" stroke="#14110F" stroke-width="8"/>
          <line x1="350" y1="600" x2="730" y2="600" stroke="#14110F" stroke-width="8"/>
          <!-- Empty dining table + 2 chairs -->
          <rect x="320" y="1090" width="440" height="52" fill="#3B2B22" stroke="#14110F" stroke-width="8"/>
          <rect x="360" y="1142" width="34" height="220" fill="#2B1E17" stroke="#14110F" stroke-width="6"/>
          <rect x="686" y="1142" width="34" height="220" fill="#2B1E17" stroke="#14110F" stroke-width="6"/>
          <!-- Open register & teacup sitting silently on table -->
          <rect x="430" y="1062" width="140" height="28" fill="#E8D8B4" stroke="#14110F" stroke-width="5"/>
          <rect x="615" y="1044" width="46" height="46" fill="#F2E5C9" stroke="#14110F" stroke-width="5"/>
          <!-- Frost swirls & floor mist -->
          <ellipse cx="540" cy="1480" rx="460" ry="130" fill="#9FD0CC" opacity="0.16"/>
          <ellipse cx="480" cy="1640" rx="420" ry="110" fill="#9FD0CC" opacity="0.14"/>
        </g>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 22. PART 4 SCENE 3: Register on dining table + Vikram holding head in panic
    plates["p4_s03_table_register.png"] = (wrap_html(f"""
    <div class="scene">
      <img class="bg-cover" src="{A['p1_s09_register_entry']}" style="filter: brightness(0.62) saturate(0.7) hue-rotate(155deg);">
      <img src="{A['vikram_shock']}" style="position:absolute; left:150px; top:200px; width:780px; filter: contrast(1.12) drop-shadow(0 25px 40px #000);">
      <div style="position:absolute; left:110px; top:1120px; width:860px; height:620px; border:8px solid #14110F; overflow:hidden; box-shadow:0 30px 60px #000; transform:rotate(-2deg);">
        <img src="{A['p1_s09_register_entry']}" style="width:100%; height:100%; object-fit:cover;">
      </div>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 23. PART 4 SCENE 4: Bathroom sink water splash
    plates["p4_s04_washroom_splash.png"] = (wrap_html(f"""
    <div class="scene">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect width="1080" height="1920" fill="#18262E"/>
          <!-- Bathroom tiles -->
          <rect x="0" y="0" width="1080" height="1450" fill="#233740"/>
          <path d="M0 300 H1080 M0 600 H1080 M0 900 H1080 M0 1200 H1080 M270 0 V1450 M540 0 V1450 M810 0 V1450" stroke="#14110F" stroke-width="4" opacity="0.45"/>
          <!-- Fogged Mirror frame above sink -->
          <rect x="140" y="180" width="800" height="860" rx="16" fill="#2D4650" stroke="#14110F" stroke-width="12"/>
          <rect x="165" y="205" width="750" height="810" fill="#3B5B66" opacity="0.65"/>
          <!-- Porcelain sink -->
          <path d="M 180 1320 L 900 1320 L 820 1540 C 700 1620, 380 1620, 260 1540 Z" fill="#D5DFE0" stroke="#14110F" stroke-width="10"/>
          <!-- Chrome faucet & water stream -->
          <path d="M 520 1320 L 520 1220 Q 540 1185 570 1225" fill="none" stroke="#9AA8AE" stroke-width="18" stroke-linecap="round"/>
          <path d="M 570 1235 L 570 1380" stroke="#A6DCE8" stroke-width="12" opacity="0.8"/>
        </g>
      </svg>
      <img src="{A['vikram_nervous']}" style="position:absolute; left:180px; top:480px; width:720px; filter: brightness(0.84) contrast(1.1);">
      <!-- Water splash droplets -->
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g fill="#CFEFF7" stroke="#14110F" stroke-width="3">
          <ellipse cx="470" cy="1120" rx="12" ry="20" transform="rotate(-25 470 1120)"/>
          <ellipse cx="620" cy="1150" rx="10" ry="18" transform="rotate(20 620 1150)"/>
          <circle cx="515" cy="1210" r="9"/><circle cx="595" cy="1250" r="11"/>
        </g>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 24. PART 4 SCENE 5: MIRROR REVEAL — Left eye solid glowing white!
    plates["p4_s05_mirror_white_eye.png"] = (wrap_html(f"""
    <div class="scene">
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <g filter="url(#inkWobble)">
          <rect width="1080" height="1920" fill="#131E24"/>
          <rect x="65" y="120" width="950" height="1480" rx="14" fill="#233742" stroke="#14110F" stroke-width="14"/>
        </g>
      </svg>
      <!-- Mirrored zoomed Vikram Shock with pixel-accurate solid-white LEFT eye -->
      <div style="position:absolute; left:79px; top:134px; width:922px; height:1452px; overflow:hidden;">
        <img src="{A['vikram_shock_mirror_left_white']}" style="position:absolute; left:-70px; top:140px; width:1120px; filter: contrast(1.18) brightness(0.95);">
        <svg viewBox="0 0 922 1452" style="position:absolute; inset:0; width:922px; height:1452px;">
          <path d="M 80 180 L 210 340 L 175 430 M 210 340 L 310 375" fill="none" stroke="#DCE8EC" stroke-width="3" opacity="0.45"/>
        </svg>
      </div>
      <!-- Over-the-shoulder dark silhouette watching the mirror -->
      <svg viewBox="0 0 1080 1920" style="position:absolute; inset:0; width:1080px; height:1920px;">
        <path d="M 520 1920 C 600 1540, 820 1440, 1080 1410 L 1080 1920 Z" fill="#0C1018" stroke="#14110F" stroke-width="10"/>
      </svg>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 25. PART 4 SCENE 7: Register Rules 1 & 2
    plates["p4_s07_two_rules.png"] = (wrap_html(f"""
    <div class="scene">
      <img class="bg-cover" src="{A['p1_s09_register_entry']}" style="filter: brightness(0.42) contrast(1.1);">
      <div style="position:absolute; left:72px; top:260px; width:936px; padding:44px 48px; background:#EDE0C2; border:8px solid #14110F; box-shadow:0 30px 70px #000; transform:rotate(-1deg);">
        <div style="font-family:'Liberation Serif', serif; font-size:36px; font-weight:bold; color:#14110F; letter-spacing:3px; text-align:center;">FLOOR -2 : PROTOCOL</div>
        <div style="height:4px; background:#14110F; margin:18px 0 28px 0;"></div>
        <div style="font-family:'Liberation Sans', sans-serif; font-size:34px; font-weight:bold; color:#161B28; line-height:1.4;">
          <span style="color:#B84A39;">RULE 1:</span> Agar lift Floor -2 par ruke, toh kabhi kisi ki aankhon mein mat dekhna.
        </div>
        <div style="height:2px; background:rgba(20,17,15,0.25); margin:28px 0;"></div>
        <div style="font-family:'Liberation Sans', sans-serif; font-size:34px; font-weight:bold; color:#161B28; line-height:1.4;">
          <span style="color:#B84A39;">RULE 2:</span> Agar dekh liya, toh 24 ghante mein tumhari jagah koi aur le lega.
        </div>
      </div>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    # 26. PART 4 SCENE 8: Countdown 23:58:00 — NEXT STOP: FLOOR -3
    plates["p4_s08_countdown.png"] = (wrap_html(f"""
    <div class="scene">
      <img class="bg-cover" src="{A['p1_s09_register_entry']}" style="filter: brightness(0.32) sepia(0.4) hue-rotate(-15deg);">
      <img src="{A['vikram_shock_left_white']}" style="position:absolute; left:180px; top:200px; width:720px; opacity:0.52; filter: contrast(1.25) brightness(0.75);">
      <div style="position:absolute; left:72px; top:760px; width:936px; padding:48px; background:#EDE0C2; border:8px solid #14110F; box-shadow:0 30px 80px #000; text-align:center;">
        <div style="font-family:'Liberation Mono', monospace; font-size:28px; font-weight:bold; color:#14110F; letter-spacing:4px;">REPLACEMENT COUNTDOWN</div>
        <div style="font-family:'Liberation Mono', monospace; font-size:84px; font-weight:bold; color:#A81E1E; margin:20px 0; letter-spacing:4px;">23:58:00</div>
        <div style="height:4px; background:#A81E1E; margin:16px 60px;"></div>
        <div style="font-family:'Liberation Serif', serif; font-size:48px; font-weight:bold; color:#14110F; margin-top:24px; letter-spacing:3px;">NEXT STOP: FLOOR -3</div>
      </div>
      <div class="paper-overlay"></div>
      <div class="vignette"></div>
    </div>"""), False)

    return plates


def main():
    assets = load_assets()
    plates = build_plates_spec(assets)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        for name, (html, transparent) in plates.items():
            out_path = PLATES_DIR / name
            page.set_content(html, wait_until="load")
            page.screenshot(path=str(out_path), omit_background=transparent)
            print(f"Rendered {name} ({'RGBA' if transparent else 'RGB'})")
        browser.close()


if __name__ == "__main__":
    main()
