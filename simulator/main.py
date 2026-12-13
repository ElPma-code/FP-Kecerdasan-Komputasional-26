"""Entry point UI Pygame: Shrimp Fuzz Fuzz Fuzz — Simulator Perbandingan Metode FIS.

Layout 2 kolom: KIRI tablet input + slider + preset + tombol; KANAN akuarium + hasil.
4 STATE UDANG: Good->happy, Medium->mid, Bad->mad, Very Bad->dead.
Semua logika fuzzy dari simulator.adapter (membungkus src/fis_fixed.py & src/fis_paper.py).

Prototipe programatik (fallback aset) ada di simulator/proto.py.

Cara menjalankan (dari root repo):
    python -m simulator.main          # UI Pygame (ada splash screen 3 detik)
    python -m simulator.adapter       # smoke test headless adapter
    pytest tests/test_simulator_adapter.py
"""
from __future__ import annotations

import math
import os
import random
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import pygame  # noqa: E402

from simulator.animation import FrameAnimator, load_animation  # noqa: E402
# Konstanta zona air bersumber tunggal dari effects.py (hindari duplikasi yang bisa drift).
from simulator.effects import SAND_TOP_FRAC, WATER_SURFACE_FRAC, water_zone  # noqa: E402,F401
from simulator.proto import PROTO_BUILDERS, _proto_knob  # noqa: E402

APP_TITLE = "Shrimp Fuzz Fuzz Fuzz — Simulator Perbandingan Metode FIS"
WIDTH, HEIGHT = 1180, 760
FPS = 60
ASSETS_DIR = Path(__file__).resolve().parent / "assets"

# palet NUANSA PANTAI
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

# Teks tombol: putih + stroke gelap agar kontras di atas oranye.
BUTTON_TEXT = (255, 255, 255)
BUTTON_TEXT_STROKE = (120, 52, 24)

# Layar sensor digital (kotak putih di belakang angka slider).
SENSOR_BG = (255, 255, 255)
SENSOR_BORDER = (200, 214, 220)
SENSOR_TEXT = (40, 60, 70)

# Warna air per kualitas — KONTRAS & tegas agar beda kelas jelas terlihat.
WATER_COLORS = {
    'Good': (90, 205, 225),
    'Medium': (205, 200, 110),
    'Bad': (175, 140, 85),
    'Very Bad': (120, 95, 70),
    'NoOutput': (150, 150, 150),
}

# Tint overlay air (RGBA) per kualitas — mempertegas kontras.
# Medium dibuat lebih ringan (alpha 55) agar tidak terlalu kuat/pekat.
WATER_TINTS = {
    'Good': (70, 200, 230, 70),
    'Medium': (220, 205, 90, 55),
    'Bad': (180, 130, 70, 120),
    'Very Bad': (110, 80, 55, 150),
    'NoOutput': (150, 150, 150, 100),
}

SLIDERS = [
    ('do',   'DO (mg/L)',        0.0, 14.0, 6.0,  0.1, ''),
    ('ph',   'pH',               6.0, 10.0, 7.5,  0.05, ''),
    ('temp', 'Suhu (°C)',       18.0, 40.0, 28.0, 0.5, ''),
    ('sal',  'Salinitas (ppt)',  0.0, 40.0, 20.0, 0.5, ''),
]

# Preset demo: (label, do, ph, temp, sal, keterangan)
PRESETS = [
    ('Baik',     6.0, 7.6, 29.0, 17.0, 'Air ideal untuk udang'),
    ('Medium',   5.0, 7.4, 27.0, 11.0, 'Mulai kurang optimal'),
    ('Buruk',    3.0, 7.2, 25.0,  7.0, 'Kondisi berbahaya'),
    ('Very Bad', 1.0, 6.2, 38.0,  2.0, 'Kondisi kritis — udang mati'),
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

SHRIMP_STATES = ('happy', 'mid', 'mad', 'dead')

CLASS_TO_SHRIMP_STATE = {
    'Good': 'happy',
    'Medium': 'mid',
    'Bad': 'mad',
    'Very Bad': 'dead',
    'NoOutput': 'dead',
}

SHRIMP_STATE_LABELS = {
    'happy': 'Udang: Senang',
    'mid': 'Udang: Biasa',
    'mad': 'Udang: Marah',
    'dead': 'Udang: Mati',
}

SHRIMP_STATE_COLORS = {
    'happy': GOOD,
    'mid': WARN,
    'mad': BAD,
    'dead': (120, 120, 130),
}

# Skala ukuran sprite per-state agar ukuran visual KONSISTEN walau file aset beda ukuran.
# (happy & dead dari file aset tampak lebih kecil -> diperbesar.)
SHRIMP_STATE_SCALE = {
    'happy': 1.35,
    'mid': 1.0,
    'mad': 1.0,
    'dead': 1.35,
}

# PARAMETER GERAK UDANG (turunkan bila terlalu cepat/kejang).
SHRIMP_TAIL_WAG_HZ = 0.5
SHRIMP_TAIL_WAG_AMP = 0.10
SHRIMP_BOB_HZ = 0.3
SHRIMP_SWAY_HZ = 0.2
SHRIMP_SWIM_SPEED = 4.0

# WATER_SURFACE_FRAC & SAND_TOP_FRAC di-import dari simulator.effects (sumber tunggal).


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


def render_text_with_stroke(font, text, color, stroke_color, stroke_width=2):
    """Render teks dengan stroke/outline gelap agar kontras di atas latar terang."""
    base = font.render(text, True, color)
    stroke = font.render(text, True, stroke_color)
    w, h = base.get_size()
    pad = stroke_width
    surf = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    for dx in (-stroke_width, 0, stroke_width):
        for dy in (-stroke_width, 0, stroke_width):
            if dx == 0 and dy == 0:
                continue
            surf.blit(stroke, (pad + dx, pad + dy))
    surf.blit(base, (pad, pad))
    return surf


# ----------------------------------------------------------------------------- ASSET LOADER
def load_asset(name, size):
    """Muat aset gambar dengan fallback prototipe programatik."""
    w, h = max(1, int(size[0])), max(1, int(size[1]))
    path = ASSETS_DIR / f"{name}.png"
    if path.is_file():
        try:
            img = pygame.image.load(str(path)).convert_alpha()
            return pygame.transform.smoothscale(img, (w, h))
        except Exception:
            pass
    builder = PROTO_BUILDERS.get(name)
    if builder is not None:
        return builder(w, h)
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((200, 210, 220))
    pygame.draw.rect(surf, (120, 130, 140), surf.get_rect(), width=2, border_radius=8)
    font = _font(max(12, min(24, h // 4)))
    txt = font.render(f"{name}.png", True, (80, 90, 100))
    surf.blit(txt, (w // 2 - txt.get_width() // 2, h // 2 - txt.get_height() // 2))
    return surf


def load_animation_asset(name, size, n_frames=None):
    """Muat aset ANIMASI (list frame) untuk `name`, atau None jika tidak ada."""
    return load_animation(ASSETS_DIR, name, size, n_frames=n_frames)


# ----------------------------------------------------------------------------- widget slider
class Slider:
    """Slider horizontal; angka nilai di dalam kotak putih rounded (layar sensor digital)."""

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
        surf.blit(lab, (self.rect.left, self.rect.top - 30))

        # kotak putih rounded di belakang angka (layar sensor digital)
        val_txt = f"{self.value:.2f}".rstrip('0').rstrip('.') + (f" {self.unit}" if self.unit else '')
        val = font_value.render(val_txt, True, SENSOR_TEXT)
        pad_x, pad_y = 10, 4
        box_w = val.get_width() + 2 * pad_x
        box_h = val.get_height() + 2 * pad_y
        box = pygame.Rect(self.rect.right - box_w, self.rect.top - 30 - pad_y, box_w, box_h)
        pygame.draw.rect(surf, SENSOR_BG, box, border_radius=8)
        pygame.draw.rect(surf, SENSOR_BORDER, box, width=2, border_radius=8)
        surf.blit(val, (box.left + pad_x, box.top + pad_y))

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

    Mendukung ANIMASI FRAME (FrameAnimator) bila `frames` diberikan.
    Kecepatan gerak diatur konstanta SHRIMP_* di atas.

    State 'dead' ditampilkan MENGAMBANG di permukaan air (terbalik), bukan di dasar.
    """

    def __init__(self, bounds, rng, size=44, frames=None, fps=8.0):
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
        self.bob_amp = rng.uniform(4, 9)
        self.sway_amp = rng.uniform(4, 10)
        self.tail_phase = rng.uniform(0, math.tau)
        self.bubble_timer = rng.uniform(0, 2.0)

        self.animator = FrameAnimator(frames, fps=fps) if frames else None
        if self.animator:
            self.animator._idx = rng.randrange(len(self.animator))

    def update(self, dt):
        self.x += self.dir * self.speed * SHRIMP_SWIM_SPEED * dt
        if self.x < self.bounds.left + 40:
            self.x = self.bounds.left + 40
            self.dir = 1
        elif self.x > self.bounds.right - 40:
            self.x = self.bounds.right - 40
            self.dir = -1
        self.bubble_timer -= dt
        if self.animator:
            self.animator.update(dt)

    def pos(self, t, state='happy'):
        """Posisi (x, y). Untuk state 'dead', udang mengambang di PERMUKAAN air."""
        sway = math.sin(t * SHRIMP_SWAY_HZ * math.tau * self.speed + self.phase) * self.sway_amp
        if state == 'dead':
            # Mengambang tepat di bawah permukaan air, goyangan kecil.
            surface_y = self.water_top + self.size * 0.35
            bob = math.sin(t * 0.6 + self.phase) * 3.0
            return self.x + sway, surface_y + bob
        bob = math.sin(t * SHRIMP_BOB_HZ * math.tau * self.speed + self.phase) * self.bob_amp
        y = self.y + bob
        y = max(self.min_y, min(self.max_y, y))
        return self.x + sway, y

    def tail_wag(self, t):
        return math.sin(t * SHRIMP_TAIL_WAG_HZ * math.tau + self.tail_phase) * SHRIMP_TAIL_WAG_AMP

    def draw(self, surf, sprite, t, spin=0.0, state='happy'):
        """Gambar udang. `spin` (derajat) memutar sprite (loading). `state` menentukan
        skala & orientasi (dead = terbalik, mengambang di permukaan)."""
        base = self.animator.current() if self.animator else sprite
        if base is None:
            base = sprite
        px, py = self.pos(t, state=state)
        scale = SHRIMP_STATE_SCALE.get(state, 1.0)
        wag = 1.0 + self.tail_wag(t)
        sw, sh = base.get_size()
        new_w = max(1, int(sw * wag * scale))
        new_h = max(1, int(sh * scale))
        scaled = pygame.transform.smoothscale(base, (new_w, new_h))
        if self.dir < 0:
            scaled = pygame.transform.flip(scaled, True, False)
        if state == 'dead':
            # Udang mati mengambang terbalik (perut ke atas).
            scaled = pygame.transform.flip(scaled, False, True)
        if spin:
            scaled = pygame.transform.rotozoom(scaled, spin, 1.0)
        surf.blit(scaled, (px - scaled.get_width() // 2, py - scaled.get_height() // 2))


# ----------------------------------------------------------------------------- entry point
def build_app(headless=None):
    from simulator.app import build_app as _build_app
    return _build_app(headless=headless)


def main():
    app = build_app()
    app.run()


if __name__ == "__main__":
    main()
