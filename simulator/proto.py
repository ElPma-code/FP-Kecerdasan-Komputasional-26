"""Prototipe programatik (fallback) untuk aset Shrimp Huzz.

Semua fungsi di sini menggambar bentuk nyata (bukan kotak polos) sebagai fallback
ketika file .png belum tersedia. Desainer bisa menimpa dengan .png asli kapan saja.

Dipisah dari main.py agar file utama tidak terlalu panjang.
"""
from __future__ import annotations

import math

import pygame

# Fraksi tinggi akuarium (harus sama dengan main.py / effects.py).
WATER_SURFACE_FRAC = 0.30
SAND_TOP_FRAC = 0.84

# Palet (duplikat minimal dari main.py agar modul ini mandiri).
SAND = (250, 232, 196)
SAND_DARK = (232, 205, 158)
SKY_LIGHT = (214, 240, 250)
SEA_DEEP = (54, 150, 170)
SEA_LIGHT = (150, 224, 226)
CORAL = (255, 138, 92)
CORAL_DARK = (226, 108, 66)
PANEL = (255, 252, 244)


def _proto_bg_aquarium(w, h):
    """Akuarium kaya: langit, laut bergradasi, sinar, pasir, batu, karang, rumput, gelembung."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    sea_top = int(h * WATER_SURFACE_FRAC)
    sand_h = int(h * (1.0 - SAND_TOP_FRAC))
    sand_y = h - sand_h

    # langit + matahari
    pygame.draw.rect(surf, SKY_LIGHT, (0, 0, w, sea_top))
    pygame.draw.circle(surf, (255, 240, 180), (int(w * 0.82), int(sea_top * 0.35)), 22)
    pygame.draw.circle(surf, (255, 250, 210), (int(w * 0.82), int(sea_top * 0.35)), 14)

    # laut bergradasi halus
    bands = 40
    for i in range(bands):
        t = i / (bands - 1)
        col = (int(SEA_LIGHT[0] + (SEA_DEEP[0] - SEA_LIGHT[0]) * t),
               int(SEA_LIGHT[1] + (SEA_DEEP[1] - SEA_LIGHT[1]) * t),
               int(SEA_LIGHT[2] + (SEA_DEEP[2] - SEA_LIGHT[2]) * t))
        y = sea_top + int((sand_y - sea_top) * i / bands)
        pygame.draw.rect(surf, col, (0, y, w, int((sand_y - sea_top) / bands) + 1))

    # sinar cahaya diagonal
    rays = pygame.Surface((w, h), pygame.SRCALPHA)
    for k in range(4):
        x0 = int(w * (0.15 + k * 0.22))
        pygame.draw.polygon(rays, (255, 255, 255, 22),
                            [(x0, sea_top), (x0 + 40, sea_top),
                             (x0 + 120, sand_y), (x0 + 40, sand_y)])
    surf.blit(rays, (0, 0))

    # pasir bergradasi + bukit
    for i in range(12):
        t = i / 11
        col = (int(SAND[0] - 20 * t), int(SAND[1] - 25 * t), int(SAND[2] - 30 * t))
        pygame.draw.rect(surf, col, (0, sand_y + int(sand_h * i / 12), w, sand_h // 12 + 1))
    pygame.draw.ellipse(surf, SAND_DARK, (-40, sand_y - 12, w * 0.6, 44))
    pygame.draw.ellipse(surf, SAND_DARK, (w * 0.5, sand_y - 8, w * 0.6, 38))

    # batu
    for rx, rw, rh, col in ((w * 0.30, 46, 26, (150, 150, 160)),
                            (w * 0.36, 30, 18, (170, 170, 180)),
                            (w * 0.72, 40, 22, (140, 140, 150))):
        pygame.draw.ellipse(surf, col, (int(rx), sand_y + 6, rw, rh))
        pygame.draw.ellipse(surf, (110, 110, 120), (int(rx), sand_y + 6, rw, rh), 2)

    # karang bercabang
    for cx, ch, col in ((w * 0.10, 60, (255, 130, 120)),
                        (w * 0.90, 70, (255, 160, 90))):
        base_y = sand_y + 10
        for dx, dh in ((-10, 0.7), (0, 1.0), (10, 0.8)):
            pygame.draw.line(surf, col, (cx, base_y), (cx + dx, base_y - ch * dh), 7)
            pygame.draw.circle(surf, col, (int(cx + dx), int(base_y - ch * dh)), 6)

    # rumput laut
    for gx, gh, col in ((w * 0.16, h * 0.34, (70, 160, 110)),
                        (w * 0.22, h * 0.26, (90, 180, 120)),
                        (w * 0.80, h * 0.30, (70, 160, 110)),
                        (w * 0.86, h * 0.22, (100, 190, 130))):
        base_y = sand_y + 8
        pts = []
        for k in range(11):
            yy = base_y - gh * k / 10
            xx = gx + math.sin(k * 0.8) * 12
            pts.append((xx, yy))
        pygame.draw.lines(surf, col, False, pts, 6)

    # gelembung dekoratif
    for bx, by, br in ((w * 0.35, h * 0.55, 7), (w * 0.42, h * 0.42, 5),
                       (w * 0.62, h * 0.60, 6), (w * 0.70, h * 0.48, 4),
                       (w * 0.55, h * 0.70, 5)):
        pygame.draw.circle(surf, (255, 255, 255), (int(bx), int(by)), br, 2)

    # bingkai kaca
    pygame.draw.rect(surf, (110, 140, 155), surf.get_rect(), width=8, border_radius=18)
    pygame.draw.rect(surf, (200, 225, 235), surf.get_rect().inflate(-6, -6),
                     width=2, border_radius=16)
    return surf


def _proto_tablet_panel(w, h):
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


_SHRIMP_PALETTE = {
    'happy': ((255, 158, 128), (232, 118, 84), (255, 214, 190), (255, 150, 160)),
    'mid':   ((255, 196, 120), (224, 160, 70), (255, 232, 190), (255, 190, 150)),
    'mad':   ((240, 120, 110), (200, 70, 70), (255, 190, 180), (255, 120, 120)),
    'dead':  ((176, 186, 214), (132, 142, 178), (206, 214, 236), (150, 160, 200)),
}


def _proto_shrimp(w, h, state='happy'):
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    s = min(w, h)
    ox = (w - s) / 2
    oy = (h - s) / 2

    def P(fx, fy):
        return (ox + fx * s, oy + fy * s)

    body_col, body_dark, belly, cheek = _SHRIMP_PALETTE.get(
        state, _SHRIMP_PALETTE['happy'])

    pygame.draw.lines(surf, body_dark, False,
                      [P(0.62, 0.30), P(0.74, 0.14), P(0.86, 0.10)], 2)
    pygame.draw.lines(surf, body_dark, False,
                      [P(0.60, 0.34), P(0.70, 0.20), P(0.80, 0.22)], 2)

    tail = [P(0.30, 0.52), P(0.10, 0.40), P(0.14, 0.54),
            P(0.08, 0.66), P(0.30, 0.62)]
    pygame.draw.polygon(surf, body_col, tail)
    pygame.draw.polygon(surf, body_dark, tail, 2)

    segs = [(0.34, 0.56, 0.15), (0.48, 0.52, 0.18), (0.62, 0.46, 0.17)]
    for fx, fy, fr in segs:
        pygame.draw.circle(surf, body_col, P(fx, fy), int(fr * s))
        pygame.draw.circle(surf, body_dark, P(fx, fy), int(fr * s), 2)
    for fx, fy, fr in segs:
        pygame.draw.circle(surf, belly, P(fx, fy + fr * 0.35), int(fr * s * 0.55))

    hx, hy, hr = 0.74, 0.40, 0.20
    pygame.draw.circle(surf, body_col, P(hx, hy), int(hr * s))
    pygame.draw.circle(surf, body_dark, P(hx, hy), int(hr * s), 2)

    ex, ey, er = 0.80, 0.36, 0.075
    pygame.draw.circle(surf, (255, 255, 255), P(ex, ey), int(er * s))
    pygame.draw.circle(surf, (45, 45, 60), P(ex, ey), int(er * s * 0.62))
    pygame.draw.circle(surf, (255, 255, 255), P(ex - 0.02, ey - 0.02), max(1, int(er * s * 0.28)))

    pygame.draw.circle(surf, cheek, P(0.70, 0.50), max(2, int(0.045 * s)))

    if state == 'happy':
        pygame.draw.arc(surf, (150, 70, 60),
                        pygame.Rect(int(P(0.76, 0.46)[0]), int(P(0.76, 0.46)[1]),
                                    int(0.10 * s), int(0.08 * s)),
                        math.pi, 2 * math.pi, 2)
    elif state == 'mid':
        pygame.draw.line(surf, (150, 110, 70), P(0.77, 0.52), P(0.87, 0.52), 2)
    elif state == 'mad':
        pygame.draw.line(surf, (120, 40, 40), P(0.74, 0.30), P(0.86, 0.34), 2)
        pygame.draw.arc(surf, (120, 40, 40),
                        pygame.Rect(int(P(0.76, 0.50)[0]), int(P(0.76, 0.50)[1]),
                                    int(0.10 * s), int(0.08 * s)),
                        0, math.pi, 2)
        pygame.draw.line(surf, (220, 60, 60), P(0.86, 0.16), P(0.92, 0.22), 2)
        pygame.draw.line(surf, (220, 60, 60), P(0.92, 0.16), P(0.86, 0.22), 2)
    else:  # dead
        pygame.draw.line(surf, (60, 60, 80), P(0.76, 0.32), P(0.84, 0.40), 2)
        pygame.draw.line(surf, (60, 60, 80), P(0.84, 0.32), P(0.76, 0.40), 2)
        pygame.draw.line(surf, (90, 90, 110), P(0.78, 0.52), P(0.86, 0.52), 2)

    for fx in (0.42, 0.54, 0.66):
        pygame.draw.line(surf, body_dark, P(fx, 0.66), P(fx - 0.02, 0.76), 2)
    return surf


def _proto_pinata(w, h):
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    s = min(w, h)
    ox = (w - s) / 2
    oy = (h - s) / 2

    def P(fx, fy):
        return (ox + fx * s, oy + fy * s)

    pygame.draw.line(surf, (120, 90, 60), P(0.5, 0.0), P(0.5, 0.18), 2)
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
    pygame.draw.circle(surf, (255, 210, 90), P(0.80, 0.34), int(0.14 * s))
    pygame.draw.circle(surf, (200, 150, 60), P(0.80, 0.34), int(0.14 * s), 2)
    pygame.draw.polygon(surf, (255, 210, 90),
                        [P(0.74, 0.22), P(0.78, 0.10), P(0.82, 0.22)])
    pygame.draw.circle(surf, (60, 50, 40), P(0.84, 0.32), max(1, int(0.02 * s)))
    pygame.draw.circle(surf, (255, 180, 120), P(0.92, 0.38), max(1, int(0.03 * s)))
    for i in range(5):
        fx = 0.26 + i * 0.12
        col = stripe_cols[i % len(stripe_cols)]
        pygame.draw.line(surf, col, P(fx, 0.70), P(fx, 0.86), 3)
        pygame.draw.circle(surf, col, P(fx, 0.88), max(1, int(0.02 * s)))
    return surf


def _proto_knob(size):
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    r = size // 2
    pygame.draw.circle(surf, (0, 0, 0, 50), (r, r + 2), r)
    pygame.draw.circle(surf, CORAL, (r, r), r)
    pygame.draw.circle(surf, CORAL_DARK, (r, r), r, 2)
    pygame.draw.circle(surf, (255, 255, 255), (r - r // 3, r - r // 3), r // 3)
    return surf


PROTO_BUILDERS = {
    'bg_aquarium': lambda w, h: _proto_bg_aquarium(w, h),
    'tablet_panel': lambda w, h: _proto_tablet_panel(w, h),
    'button_normal': lambda w, h: _proto_button(w, h, hover=False),
    'button_hover': lambda w, h: _proto_button(w, h, hover=True),
    'shrimp_happy': lambda w, h: _proto_shrimp(w, h, state='happy'),
    'shrimp_mid': lambda w, h: _proto_shrimp(w, h, state='mid'),
    'shrimp_mad': lambda w, h: _proto_shrimp(w, h, state='mad'),
    'shrimp_dead': lambda w, h: _proto_shrimp(w, h, state='dead'),
    'pinata': lambda w, h: _proto_pinata(w, h),
}
