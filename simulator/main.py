"""Entry point UI Pygame: Shrimp Huzz — Simulator Perbandingan Metode FIS.

Tema: "Nuansa Pantai" (pasir, laut, langit). Layout 2 kolom:
    KIRI  : Tablet (panel input) + 4 slider + preset demo + tombol "CEK KUALITAS AIR!"
    KANAN : Aquarium (banyak udang beranimasi, air beranimasi) + panel hasil 5 metode

Menjalankan:
    python -m simulator.main          # dari root repo
    python simulator/main.py          # juga bisa

FITUR VISUAL
------------
- Kawanan udang mungil berenang DI DALAM ZONA AIR (tidak terbang ke langit): posisi Y
  dikurung antara permukaan air dan dasar pasir, dengan bob kecil + ekor bergoyang.
- AIR BERANIMASI: gelombang permukaan bergerak, shimmer/caustics bergerak, gelembung naik.
- Warna air akuarium berubah sesuai kualitas (Mamdani): jernih-biru saat Good,
  keruh-kuning saat Medium, keruh-coklat saat Bad/Very Bad.
- SELEBRASI saat kualitas Good: pinata kecil bergoyang + confetti jatuh + teks "Yay!".
- Preset demo: tombol "Baik / Medium / Buruk" mengisi slider dengan contoh parameter
  yang DIJAMIN menghasilkan kelas Mamdani sesuai labelnya (lihat PRESETS).

SISTEM ASET (Asset Loader + Fallback Prototipe)
-----------------------------------------------
Aset gambar dimuat lewat load_asset(name, size):
  - Cari file di simulator/assets/{name}.png
  - Jika ada  -> pygame.image.load() + pygame.transform.scale() ke size
  - Jika tidak -> gambar PROTOTIPE programatik (bentuk nyata, bukan kotak polos)
Aset yang dimuat lewat loader: bg_aquarium, tablet_panel, button_normal, button_hover,
shrimp_happy, shrimp_sad, pinata.
Knob slider TIDAK memakai aset — digambar langsung secara programatik.

Semua logika fuzzy diambil dari simulator.adapter (membungkus src/fis_fixed.py & src/fis_paper.py).
UI ini TIDAK menulis ulang logika fuzzy apa pun.

Catatan headless: modul ini aman di-import tanpa display. `build_app()` memakai driver
video 'dummy' bila tidak ada display, sehingga smoke-test (run_sim) tidak crash walau
aset .png belum ada (prototipe programatik yang dipakai).
"""
from __future__ import annotations

import math
import os
import random
import sys
from pathlib import Path

# Pastikan root repo ada di sys.path agar `import simulator.adapter` / `import src...` berhasil.
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import pygame  # noqa: E402

from simulator.adapter import METHODS, evaluate  # noqa: E402
from simulator.effects import Celebration, draw_water_animation, water_zone  # noqa: E402,F401

# ----------------------------------------------------------------------------- konfigurasi UI
APP_TITLE = "Shrimp Huzz — Simulator Perbandingan Metode FIS"
WIDTH, HEIGHT = 1180, 760
FPS = 60

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

# ----------------------------------------------------------------------------- palet NUANSA PANTAI
SAND = (250, 232, 196)
SAND_DARK = (232, 205, 158)
SKY = (176, 224, 245)
SKY_LIGHT = (214, 240, 250)
SEA = (86, 190, 200)
SEA_DEEP = (54, 150, 170)
SEA_LIGHT = (150, 224, 226)
CORAL = (255, 138, 92)
CORAL_DARK = (226, 108, 66)
SUN = (255, 214, 120)
PANEL = (255, 252, 244)
TEXT = (58, 74, 82)
TEXT_DIM = (128, 146, 152)
SLIDER_TRACK = (222, 214, 196)
SLIDER_FILL = (86, 190, 200)
GOOD = (110, 190, 130)
WARN = (240, 190, 90)
BAD = (232, 110, 100)
BANNER_RED = (226, 92, 96)
OVERLAY = (255, 252, 244, 215)

# Warna air akuarium per kualitas (Mamdani)
WATER_COLORS = {
    'Good': (120, 210, 220),
    'Medium': (200, 205, 150),
    'Bad': (170, 150, 110),
    'Very Bad': (140, 120, 95),
    'NoOutput': (150, 150, 150),
}

# Definisi slider: (key, label, min, max, default, step, satuan)
SLIDERS = [
    ('do',   'DO (mg/L)',        0.0, 14.0, 6.0,  0.1, ''),
    ('ph',   'pH',               6.0, 10.0, 7.5,  0.05, ''),
    ('temp', 'Suhu (°C)',       18.0, 40.0, 28.0, 0.5, ''),
    ('sal',  'Salinitas (ppt)',  0.0, 40.0, 20.0, 0.5, ''),
]

# Preset demo: (label, do, ph, temp, sal, keterangan)
# Nilai dipilih agar kelas Mamdani-nya PERSIS sesuai label (rule base worst-case = min,
# jadi semua parameter harus berada di zona kelas yang sama). Diuji di
# tests/test_simulator_adapter.py::test_presets_cover_three_quality_levels.
PRESETS = [
    ('Baik',   6.0, 7.6, 29.0, 17.0, 'Air ideal untuk udang'),
    ('Medium', 5.0, 7.4, 27.0, 11.0, 'Mulai kurang optimal'),
    ('Buruk',  3.0, 7.2, 25.0,  7.0, 'Kondisi berbahaya'),
]

METHOD_LABELS = {
    'mamdani': 'Mamdani',
    'sugeno': 'Sugeno',
    'tsukamoto': 'Tsukamoto',
    'paper': 'Paper (Santi 2026)',
    'crisp': 'Crisp',
}

CLASS_COLORS = {
    'Very Bad': BAD,
    'Bad': (232, 150, 100),
    'Medium': WARN,
    'Good': GOOD,
    'NoOutput': BANNER_RED,
}

# Fraksi tinggi akuarium: permukaan air & dasar pasir (relatif terhadap tinggi akuarium).
WATER_SURFACE_FRAC = 0.30   # air mulai di 30% dari atas (di bawah langit)
SAND_TOP_FRAC = 0.84        # pasir mulai di 84% dari atas


# ----------------------------------------------------------------------------- font helper
def _font(size, bold=False):
    """Font default sistem (comicsansms -> arial -> default pygame)."""
    for name in ("comicsansms", "arial", "dejavusans"):
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            if f is not None:
                return f
        except Exception:
            continue
    return pygame.font.Font(None, size)


# ============================================================================= PROTOTIPE PROGRAMATIK
# Semua fungsi di bawah menggambar bentuk nyata (bukan kotak polos) sebagai fallback
# ketika file .png belum tersedia. Desainer bisa menimpa dengan .png asli kapan saja.

def _proto_bg_aquarium(w, h):
    """Akuarium: langit, laut bergradasi, pasir, rumput laut, gelembung."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(surf, SKY_LIGHT, (0, 0, w, int(h * WATER_SURFACE_FRAC)))
    sea_top = int(h * WATER_SURFACE_FRAC)
    bands = 24
    for i in range(bands):
        t = i / (bands - 1)
        col = (int(SEA_LIGHT[0] + (SEA_DEEP[0] - SEA_LIGHT[0]) * t),
               int(SEA_LIGHT[1] + (SEA_DEEP[1] - SEA_LIGHT[1]) * t),
               int(SEA_LIGHT[2] + (SEA_DEEP[2] - SEA_LIGHT[2]) * t))
        y = sea_top + int((h - sea_top) * i / bands)
        pygame.draw.rect(surf, col, (0, y, w, int((h - sea_top) / bands) + 1))
    sand_h = int(h * (1.0 - SAND_TOP_FRAC))
    pygame.draw.rect(surf, SAND, (0, h - sand_h, w, sand_h))
    pygame.draw.ellipse(surf, SAND_DARK, (-40, h - sand_h - 10, w * 0.6, 40))
    pygame.draw.ellipse(surf, SAND_DARK, (w * 0.5, h - sand_h - 6, w * 0.6, 34))
    for gx, gh, col in ((w * 0.12, h * 0.30, (70, 160, 110)),
                        (w * 0.20, h * 0.22, (90, 180, 120)),
                        (w * 0.85, h * 0.26, (70, 160, 110))):
        base_y = h - sand_h + 6
        pts = []
        for k in range(9):
            yy = base_y - gh * k / 8
            xx = gx + math.sin(k * 0.9) * 10
            pts.append((xx, yy))
        pygame.draw.lines(surf, col, False, pts, 6)
    for bx, by, br in ((w * 0.35, h * 0.55, 7), (w * 0.42, h * 0.42, 5),
                       (w * 0.62, h * 0.60, 6), (w * 0.70, h * 0.48, 4)):
        pygame.draw.circle(surf, (255, 255, 255), (int(bx), int(by)), br, 2)
    pygame.draw.rect(surf, (120, 150, 160), surf.get_rect(), width=6, border_radius=16)
    return surf


def _proto_tablet_panel(w, h):
    """Tablet: bodi membulat + layar + tombol home."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    body = pygame.Rect(0, 0, w, h)
    pygame.draw.rect(surf, (90, 110, 120), body, border_radius=26)
    inner = body.inflate(-14, -14)
    pygame.draw.rect(surf, (60, 78, 88), inner, border_radius=20)
    screen = inner.inflate(-18, -30)
    pygame.draw.rect(surf, PANEL, screen, border_radius=14)
    pygame.draw.rect(surf, (200, 214, 220), screen, width=2, border_radius=14)
    pygame.draw.circle(surf, (200, 214, 220), (w // 2, h - 16), 7)
    return surf


def _proto_button(w, h, hover=False):
    """Tombol membulat dengan gradien + bayangan + highlight."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    base = CORAL if not hover else (255, 158, 112)
    dark = CORAL_DARK if not hover else CORAL
    pygame.draw.rect(surf, (0, 0, 0, 40), (4, 6, w - 8, h - 8), border_radius=h // 2)
    for i in range(h):
        t = i / max(1, h - 1)
        col = (int(base[0] + (dark[0] - base[0]) * t),
               int(base[1] + (dark[1] - base[1]) * t),
               int(base[2] + (dark[2] - base[2]) * t))
        pygame.draw.line(surf, col, (6, i), (w - 6, i))
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (6, 0, w - 12, h), border_radius=h // 2)
    surf.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    pygame.draw.ellipse(surf, (255, 255, 255, 70), (14, 6, w - 28, h // 2))
    return surf


def _proto_shrimp(w, h, happy=True):
    """Udang kartun mungil & imut: tubuh gemuk melengkung, mata besar berkilau,
    pipi merona, antena lentik, ekor kipas kecil. Digambar di kanvas persegi
    dengan margin agar tidak terpotong saat di-scale."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    # Kanvas kerja persegi agar proporsi tetap walau w != h.
    s = min(w, h)
    ox = (w - s) / 2
    oy = (h - s) / 2

    def P(fx, fy):
        return (ox + fx * s, oy + fy * s)

    body_col = (255, 158, 128) if happy else (176, 186, 214)
    body_dark = (232, 118, 84) if happy else (132, 142, 178)
    belly = (255, 214, 190) if happy else (206, 214, 236)
    cheek = (255, 150, 160) if happy else (150, 160, 200)

    # --- antena lentik (dua helai tipis) ---
    pygame.draw.lines(surf, body_dark, False,
                      [P(0.62, 0.30), P(0.74, 0.14), P(0.86, 0.10)], 2)
    pygame.draw.lines(surf, body_dark, False,
                      [P(0.60, 0.34), P(0.70, 0.20), P(0.80, 0.22)], 2)

    # --- ekor kipas kecil di kiri ---
    tail = [P(0.30, 0.52), P(0.10, 0.40), P(0.14, 0.54),
            P(0.08, 0.66), P(0.30, 0.62)]
    pygame.draw.polygon(surf, body_col, tail)
    pygame.draw.polygon(surf, body_dark, tail, 2)

    # --- tubuh gemuk: 3 ruas membulat (kiri->kanan makin besar) ---
    segs = [(0.34, 0.56, 0.15), (0.48, 0.52, 0.18), (0.62, 0.46, 0.17)]
    for fx, fy, fr in segs:
        pygame.draw.circle(surf, body_col, P(fx, fy), int(fr * s))
        pygame.draw.circle(surf, body_dark, P(fx, fy), int(fr * s), 2)
    # perut lebih terang
    for fx, fy, fr in segs:
        pygame.draw.circle(surf, belly, P(fx, fy + fr * 0.35), int(fr * s * 0.55))

    # --- kepala bulat besar (imut) di kanan ---
    hx, hy, hr = 0.74, 0.40, 0.20
    pygame.draw.circle(surf, body_col, P(hx, hy), int(hr * s))
    pygame.draw.circle(surf, body_dark, P(hx, hy), int(hr * s), 2)

    # --- mata besar berkilau ---
    ex, ey, er = 0.80, 0.36, 0.075
    pygame.draw.circle(surf, (255, 255, 255), P(ex, ey), int(er * s))
    pygame.draw.circle(surf, (45, 45, 60), P(ex, ey), int(er * s * 0.62))
    pygame.draw.circle(surf, (255, 255, 255), P(ex - 0.02, ey - 0.02), max(1, int(er * s * 0.28)))

    # --- pipi merona ---
    pygame.draw.circle(surf, cheek, P(0.70, 0.50), max(2, int(0.045 * s)))

    # --- mulut: senyum kecil / cemberut + keringat ---
    if happy:
        pygame.draw.arc(surf, (150, 70, 60),
                        pygame.Rect(int(P(0.76, 0.46)[0]), int(P(0.76, 0.46)[1]),
                                    int(0.10 * s), int(0.08 * s)),
                        math.pi, 2 * math.pi, 2)
    else:
        pygame.draw.arc(surf, (90, 90, 110),
                        pygame.Rect(int(P(0.76, 0.50)[0]), int(P(0.76, 0.50)[1]),
                                    int(0.10 * s), int(0.08 * s)),
                        0, math.pi, 2)
        pygame.draw.circle(surf, (120, 180, 230), P(0.90, 0.44), max(2, int(0.03 * s)))

    # --- kaki kecil ---
    for fx in (0.42, 0.54, 0.66):
        pygame.draw.line(surf, body_dark, P(fx, 0.66), P(fx - 0.02, 0.76), 2)
    return surf


def _proto_pinata(w, h):
    """Pinata kecil bergaya kartun: badan bergaris warna-warni, kepala keledai
    sederhana, rumbai di bawah. Digambar programatik (fallback)."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    s = min(w, h)
    ox = (w - s) / 2
    oy = (h - s) / 2

    def P(fx, fy):
        return (ox + fx * s, oy + fy * s)

    # tali gantung
    pygame.draw.line(surf, (120, 90, 60), P(0.5, 0.0), P(0.5, 0.18), 2)

    # badan (oval) dengan garis-garis warna
    body_rect = pygame.Rect(int(P(0.18, 0.30)[0]), int(P(0.18, 0.30)[1]),
                            int(0.64 * s), int(0.42 * s))
    pygame.draw.ellipse(surf, (255, 210, 90), body_rect)
    stripe_cols = [(255, 120, 120), (120, 200, 255), (150, 220, 140), (255, 160, 220)]
    clip = surf.get_clip()
    surf.set_clip(body_rect)
    for i in range(6):
        x = body_rect.left + i * body_rect.width / 6
        pygame.draw.rect(surf, stripe_cols[i % len(stripe_cols)],
                         (x, body_rect.top, body_rect.width / 12, body_rect.height))
    surf.set_clip(clip)
    pygame.draw.ellipse(surf, (200, 150, 60), body_rect, 2)

    # kepala (lingkaran) di kanan
    pygame.draw.circle(surf, (255, 210, 90), P(0.80, 0.34), int(0.14 * s))
    pygame.draw.circle(surf, (200, 150, 60), P(0.80, 0.34), int(0.14 * s), 2)
    # telinga
    pygame.draw.polygon(surf, (255, 210, 90),
                        [P(0.74, 0.22), P(0.78, 0.10), P(0.82, 0.22)])
    # mata
    pygame.draw.circle(surf, (60, 50, 40), P(0.84, 0.32), max(1, int(0.02 * s)))
    # moncong
    pygame.draw.circle(surf, (255, 180, 120), P(0.92, 0.38), max(1, int(0.03 * s)))

    # rumbai bawah
    for i in range(5):
        fx = 0.26 + i * 0.12
        col = stripe_cols[i % len(stripe_cols)]
        pygame.draw.line(surf, col, P(fx, 0.70), P(fx, 0.86), 3)
        pygame.draw.circle(surf, col, P(fx, 0.88), max(1, int(0.02 * s)))
    return surf


def _proto_knob(size):
    """Knob slider: lingkaran dengan gradien + highlight (digambar langsung, bukan aset)."""
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    r = size // 2
    pygame.draw.circle(surf, (0, 0, 0, 50), (r, r + 2), r)
    pygame.draw.circle(surf, CORAL, (r, r), r)
    pygame.draw.circle(surf, CORAL_DARK, (r, r), r, 2)
    pygame.draw.circle(surf, (255, 255, 255), (r - r // 3, r - r // 3), r // 3)
    return surf


# ----------------------------------------------------------------------------- ASSET LOADER
_PROTO_BUILDERS = {
    'bg_aquarium': lambda w, h: _proto_bg_aquarium(w, h),
    'tablet_panel': lambda w, h: _proto_tablet_panel(w, h),
    'button_normal': lambda w, h: _proto_button(w, h, hover=False),
    'button_hover': lambda w, h: _proto_button(w, h, hover=True),
    'shrimp_happy': lambda w, h: _proto_shrimp(w, h, happy=True),
    'shrimp_sad': lambda w, h: _proto_shrimp(w, h, happy=False),
    'pinata': lambda w, h: _proto_pinata(w, h),
}


def load_asset(name, size):
    """Muat aset gambar dengan fallback prototipe programatik.

    Cari simulator/assets/{name}.png:
      - Ada  -> pygame.image.load() lalu pygame.transform.scale() ke `size`.
      - Tidak -> gambar prototipe programatik (bentuk nyata, bukan kotak polos).

    Parameter
    ---------
    name : str  nama aset tanpa ekstensi (mis. 'shrimp_happy')
    size : (int, int) ukuran target (w, h)

    Return
    ------
    pygame.Surface
    """
    w, h = max(1, int(size[0])), max(1, int(size[1]))
    path = ASSETS_DIR / f"{name}.png"

    if path.is_file():
        try:
            img = pygame.image.load(str(path)).convert_alpha()
            return pygame.transform.smoothscale(img, (w, h))
        except Exception:
            pass  # file rusak -> prototipe

    builder = _PROTO_BUILDERS.get(name)
    if builder is not None:
        return builder(w, h)
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((200, 210, 220))
    pygame.draw.rect(surf, (120, 130, 140), surf.get_rect(), width=2, border_radius=8)
    font = _font(max(12, min(24, h // 4)))
    txt = font.render(f"{name}.png", True, (80, 90, 100))
    surf.blit(txt, (w // 2 - txt.get_width() // 2, h // 2 - txt.get_height() // 2))
    return surf


# ----------------------------------------------------------------------------- widget slider
class Slider:
    """Slider horizontal dengan knob yang digambar langsung (tanpa aset)."""

    def __init__(self, key, label, lo, hi, value, step, unit, rect, knob_size=30):
        self.key = key
        self.label = label
        self.lo = lo
        self.hi = hi
        self.value = value
        self.step = step
        self.unit = unit
        self.rect = pygame.Rect(rect)
        self.knob_img = _proto_knob(knob_size)
        self.dragging = False

    def _quantize(self, v):
        v = max(self.lo, min(self.hi, v))
        steps = round((v - self.lo) / self.step)
        v = self.lo + steps * self.step
        return max(self.lo, min(self.hi, v))

    def _knob_x(self):
        frac = (self.value - self.lo) / (self.hi - self.lo) if self.hi > self.lo else 0.0
        return int(self.rect.left + frac * self.rect.width)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.inflate(24, 30).collidepoint(event.pos):
                self.dragging = True
                self._set_from_mouse(event.pos[0])
                return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging:
                self.dragging = False
                return True
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._set_from_mouse(event.pos[0])
            return True
        return False

    def _set_from_mouse(self, mx):
        frac = (mx - self.rect.left) / self.rect.width if self.rect.width else 0.0
        frac = max(0.0, min(1.0, frac))
        self.value = self._quantize(self.lo + frac * (self.hi - self.lo))

    def draw(self, surf, font_label, font_value):
        lab = font_label.render(self.label, True, TEXT)
        val_txt = f"{self.value:.2f}".rstrip('0').rstrip('.') + (f" {self.unit}" if self.unit else '')
        val = font_value.render(val_txt, True, CORAL_DARK)
        surf.blit(lab, (self.rect.left, self.rect.top - 30))
        surf.blit(val, (self.rect.right - val.get_width(), self.rect.top - 30))

        track = pygame.Rect(self.rect.left, self.rect.centery - 5, self.rect.width, 10)
        pygame.draw.rect(surf, SLIDER_TRACK, track, border_radius=6)
        kx = self._knob_x()
        fill = pygame.Rect(track.left, track.top, kx - track.left, track.height)
        pygame.draw.rect(surf, SLIDER_FILL, fill, border_radius=6)

        kw, kh = self.knob_img.get_size()
        surf.blit(self.knob_img, (kx - kw // 2, self.rect.centery - kh // 2))


# ----------------------------------------------------------------------------- udang beranimasi
class Shrimp:
    """Satu udang mungil yang berenang DI DALAM ZONA AIR akuarium.

    Posisi Y dikurung antara permukaan air dan dasar pasir (tidak terbang ke langit).
    Animasi: mengapung naik-turun kecil, bergoyang horizontal, ekor bergoyang, arah hadap.
    """

    def __init__(self, bounds, rng, size=44):
        self.bounds = pygame.Rect(bounds)
        self.rng = rng
        self.size = size
        self.water_top, self.water_bottom = water_zone(self.bounds)
        margin = size * 0.6
        self.min_y = self.water_top + margin
        self.max_y = self.water_bottom - margin
        if self.max_y < self.min_y:
            self.max_y = self.min_y

        self.x = rng.uniform(self.bounds.left + 50, self.bounds.right - 50)
        self.y = rng.uniform(self.min_y, self.max_y)
        self.phase = rng.uniform(0, math.tau)
        self.speed = rng.uniform(0.6, 1.4)
        self.dir = rng.choice((-1, 1))
        self.bob_amp = rng.uniform(4, 9)      # kecil: tetap di dalam zona air
        self.sway_amp = rng.uniform(4, 10)
        self.tail_phase = rng.uniform(0, math.tau)
        self.bubble_timer = rng.uniform(0, 2.0)

    def update(self, dt):
        self.x += self.dir * self.speed * 18 * dt
        if self.x < self.bounds.left + 40:
            self.x = self.bounds.left + 40
            self.dir = 1
        elif self.x > self.bounds.right - 40:
            self.x = self.bounds.right - 40
            self.dir = -1
        self.bubble_timer -= dt

    def pos(self, t):
        bob = math.sin(t * 1.6 * self.speed + self.phase) * self.bob_amp
        sway = math.sin(t * 0.9 * self.speed + self.phase) * self.sway_amp
        y = self.y + bob
        # Kunci keras: jangan pernah keluar dari zona air.
        y = max(self.min_y, min(self.max_y, y))
        return self.x + sway, y

    def tail_wag(self, t):
        return math.sin(t * 8.0 + self.tail_phase) * 0.18

    def draw(self, surf, sprite, t):
        px, py = self.pos(t)
        wag = 1.0 + self.tail_wag(t)
        sw, sh = sprite.get_size()
        scaled = pygame.transform.smoothscale(sprite, (max(1, int(sw * wag)), sh))
        if self.dir < 0:
            scaled = pygame.transform.flip(scaled, True, False)
        surf.blit(scaled, (px - scaled.get_width() // 2, py - scaled.get_height() // 2))


# ----------------------------------------------------------------------------- entry point
# Class App + build_app/main ada di simulator/app.py (dipisah agar file ini tidak terlalu
# panjang). Import dilakukan lazy di dalam fungsi untuk menghindari circular import,
# karena app.py meng-import konstanta & kelas dari modul ini.
def build_app(headless=None):
    from simulator.app import build_app as _build_app
    return _build_app(headless=headless)


def main():
    app = build_app()
    app.run()


if __name__ == '__main__':
    main()
