"""Efek visual untuk Shrimp Huzz: zona air, animasi air, dan selebrasi (Good).

Dipisah dari main.py agar file utama tidak terlalu panjang. main.py meng-import
`water_zone`, `draw_water_animation`, dan `Celebration` dari sini.

Semua fungsi di sini murni visual (tidak menyentuh logika fuzzy).
"""
from __future__ import annotations

import math
import random

import pygame

# Fraksi tinggi akuarium: permukaan air & dasar pasir (relatif terhadap tinggi akuarium).
# Harus SAMA dengan konstanta di main.py (main.py meng-import dari sini juga).
WATER_SURFACE_FRAC = 0.30   # air mulai di 30% dari atas (di bawah langit)
SAND_TOP_FRAC = 0.84        # pasir mulai di 84% dari atas


# ----------------------------------------------------------------------------- zona air
def water_zone(bounds):
    """Kembalikan (water_top, water_bottom) dalam koordinat layar untuk akuarium `bounds`.

    Udang HANYA boleh berada di antara water_top (permukaan air) dan water_bottom
    (dasar pasir), supaya tidak "terbang" ke langit.
    """
    b = pygame.Rect(bounds)
    water_top = b.top + int(b.height * WATER_SURFACE_FRAC)
    water_bottom = b.top + int(b.height * SAND_TOP_FRAC)
    return water_top, water_bottom


# ----------------------------------------------------------------------------- animasi air
def draw_water_animation(surf, bounds, water_color, t, tint=None):
    """Gambar animasi air: gelombang permukaan + shimmer/caustics bergerak.

    - Gelombang permukaan: garis sinus bergerak di water_top (2 lapis, lebih tegas).
    - Shimmer: beberapa garis terang tipis bergerak diagonal (efek cahaya di air).
    - Tint: overlay warna air (RGBA) untuk mempertegas kontras antar kualitas.

    Parameter
    ---------
    surf        : Surface tujuan (layar)
    bounds      : Rect akuarium (koordinat layar)
    water_color : warna air saat ini (dipakai untuk tint bila `tint` None)
    t           : waktu (detik)
    tint        : tuple RGBA overlay (opsional). Bila None, diturunkan dari water_color.
    """
    b = pygame.Rect(bounds)
    water_top, water_bottom = water_zone(b)
    left, right = b.left + 6, b.right - 6
    width = max(1, right - left)

    # --- tint warna air (mempertegas kontras kualitas) ---
    if tint is None:
        tint = (*water_color, 80)
    tint_surf = pygame.Surface((b.width, b.height), pygame.SRCALPHA)
    tint_surf.fill((0, 0, 0, 0))
    pygame.draw.rect(tint_surf, tint,
                     (6, water_top - b.top, b.width - 12, water_bottom - water_top))
    surf.blit(tint_surf, b.topleft)

    # --- gelombang permukaan (2 lapis sinus, lebih tegas) ---
    for layer, (amp, freq, speed, alpha, thick) in enumerate((
            (6, 0.045, 2.0, 200, 3),
            (3, 0.075, 3.0, 140, 2))):
        pts = []
        for x in range(left, right + 1, 6):
            y = water_top + math.sin((x - left) * freq + t * speed + layer) * amp
            pts.append((x, y))
        if len(pts) >= 2:
            wave = pygame.Surface((b.width, b.height), pygame.SRCALPHA)
            pygame.draw.lines(wave, (255, 255, 255, alpha), False,
                              [(px - b.left, py - b.top) for px, py in pts], thick)
            surf.blit(wave, b.topleft)

    # --- shimmer / caustics bergerak ---
    shimmer = pygame.Surface((b.width, b.height), pygame.SRCALPHA)
    n = 5
    for i in range(n):
        phase = t * 0.6 + i * 1.3
        x0 = left + ((phase * 40) % (width + 120)) - 60
        y0 = water_top + 20 + i * (water_bottom - water_top) / (n + 1)
        length = 60 + 20 * math.sin(phase)
        pygame.draw.line(shimmer, (255, 255, 255, 45),
                         (x0 - b.left, y0 - b.top),
                         (x0 - b.left + length, y0 - b.top - 14), 3)
    surf.blit(shimmer, b.topleft)


# ----------------------------------------------------------------------------- selebrasi (Good)
class Celebration:
    """Efek selebrasi saat kualitas air Good: pinata bergoyang + confetti + teks 'Yay!'.

    Aktif selama `duration` detik setelah dipicu. Confetti adalah partikel kecil yang
    jatuh dengan rotasi; pinata bergoyang di atas akuarium.
    """

    CONFETTI_COLORS = [
        (255, 120, 120), (120, 200, 255), (150, 220, 140),
        (255, 210, 90), (255, 160, 220), (180, 150, 255),
    ]

    def __init__(self, bounds, rng=None, duration=3.0):
        self.bounds = pygame.Rect(bounds)
        self.rng = rng or random.Random()
        self.duration = duration
        self.active = False
        self.elapsed = 0.0
        self.confetti = []
        self.pinata_img = None  # diisi App lewat set_pinata()

    def set_pinata(self, img):
        self.pinata_img = img

    def trigger(self):
        """Mulai selebrasi: reset timer + spawn confetti."""
        self.active = True
        self.elapsed = 0.0
        self.confetti = []
        b = self.bounds
        for _ in range(70):
            self.confetti.append({
                'x': self.rng.uniform(b.left + 10, b.right - 10),
                'y': self.rng.uniform(b.top - 40, b.top + 40),
                'vx': self.rng.uniform(-30, 30),
                'vy': self.rng.uniform(60, 160),
                'size': self.rng.uniform(4, 9),
                'rot': self.rng.uniform(0, math.tau),
                'vrot': self.rng.uniform(-6, 6),
                'color': self.rng.choice(self.CONFETTI_COLORS),
            })

    def stop(self):
        self.active = False
        self.confetti = []

    def update(self, dt):
        if not self.active:
            return
        self.elapsed += dt
        if self.elapsed >= self.duration:
            self.stop()
            return
        b = self.bounds
        for c in self.confetti:
            c['x'] += c['vx'] * dt
            c['y'] += c['vy'] * dt
            c['rot'] += c['vrot'] * dt
            # daur ulang confetti yang jatuh keluar bawah
            if c['y'] > b.bottom + 20:
                c['y'] = b.top - 10
                c['x'] = self.rng.uniform(b.left + 10, b.right - 10)

    def draw(self, surf, font_big):
        if not self.active:
            return
        b = self.bounds
        t = self.elapsed

        # --- confetti ---
        for c in self.confetti:
            w = c['size']
            h = c['size'] * 0.6
            piece = pygame.Surface((int(w) + 2, int(h) + 2), pygame.SRCALPHA)
            pygame.draw.rect(piece, c['color'], (1, 1, int(w), int(h)), border_radius=1)
            piece = pygame.transform.rotate(piece, math.degrees(c['rot']))
            surf.blit(piece, (c['x'] - piece.get_width() / 2, c['y'] - piece.get_height() / 2))

        # --- pinata bergoyang di atas akuarium ---
        if self.pinata_img is not None:
            swing = math.sin(t * 6.0) * 0.25
            img = pygame.transform.rotozoom(self.pinata_img, math.degrees(swing), 1.0)
            px = b.centerx - img.get_width() // 2
            py = b.top + 6 + math.sin(t * 3.0) * 4
            surf.blit(img, (px, py))

        # --- teks "Yay!" melompat ---
        bounce = abs(math.sin(t * 5.0)) * 10
        yay = font_big.render("Yay!", True, (255, 120, 60))
        shadow = font_big.render("Yay!", True, (255, 255, 255))
        tx = b.centerx - yay.get_width() // 2
        ty = b.top + 70 - bounce
        surf.blit(shadow, (tx + 2, ty + 2))
        surf.blit(yay, (tx, ty))
