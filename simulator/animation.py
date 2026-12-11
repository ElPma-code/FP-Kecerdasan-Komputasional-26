"""Dukungan animasi frame untuk aset Shrimp Huzz.

Pygame TIDAK bisa memutar GIF secara langsung (pygame.image.load hanya membaca frame
pertama). Modul ini menyediakan dua jalur agar udang bisa "bergerak" dari aset animasi
yang dibuat temanmu, TANPA mengubah logika fuzzy apa pun:

1. FRAME PNG BERURUTAN (disarankan)
   Pecah GIF jadi PNG sekali di luar game (mis. pakai Pillow / ezgif), simpan sebagai:
       simulator/assets/shrimp_happy_0.png
       simulator/assets/shrimp_happy_1.png
       simulator/assets/shrimp_happy_2.png
       ...
   Loader akan memuat semuanya sebagai list frame.

2. SPRITE SHEET (strip horizontal)
   Satu gambar berisi N frame berdampingan dengan lebar sama:
       simulator/assets/shrimp_happy_sheet.png
   Loader memotongnya menjadi N frame.

Jika tidak ada file animasi sama sekali, modul ini mengembalikan None dan pemanggil
(main.load_asset / Shrimp) memakai fallback prototipe programatik seperti sebelumnya.

Semua fungsi di sini murni visual (tidak menyentuh src/fis_fixed.py atau src/fis_paper.py).
"""
from __future__ import annotations

from pathlib import Path

import pygame

# Jumlah frame per detik default untuk animasi udang.
DEFAULT_FPS = 8.0


def _load_surface(path):
    """Muat gambar dari path dengan aman.

    convert_alpha() butuh display surface aktif; jika belum ada (mis. saat unit test
    headless tanpa set_mode), pakai surface apa adanya. Return None jika gagal.
    """
    try:
        img = pygame.image.load(str(path))
    except Exception:
        return None
    try:
        if pygame.display.get_surface() is not None:
            return img.convert_alpha()
    except Exception:
        pass
    return img


def _scale_frames(frames, size):
    """Scale semua frame ke `size` (w, h) dengan smoothscale."""
    w, h = max(1, int(size[0])), max(1, int(size[1]))
    return [pygame.transform.smoothscale(f, (w, h)) for f in frames]


def load_frame_sequence(assets_dir, name, size):
    """Muat frame PNG berurutan `{name}_0.png`, `{name}_1.png`, ... dari assets_dir.

    Return list[Surface] (sudah di-scale ke `size`) atau None jika tidak ada frame.
    """
    assets_dir = Path(assets_dir)
    frames = []
    i = 0
    while True:
        path = assets_dir / f"{name}_{i}.png"
        if not path.is_file():
            break
        img = _load_surface(path)
        if img is None:
            # File rusak di tengah urutan -> berhenti, pakai frame yang sudah termuat.
            break
        frames.append(img)
        i += 1
    if not frames:
        return None
    return _scale_frames(frames, size)


def load_sprite_sheet(assets_dir, name, size, n_frames=None):
    """Muat sprite sheet `{name}_sheet.png` (strip horizontal) dan potong jadi frame.

    Parameter
    ---------
    n_frames : int | None
        Jumlah frame. Jika None, ditebak dari rasio lebar:tinggi (asumsi tiap frame
        persegi setinggi gambar). Jika hasil tebakan < 1, dianggap 1 frame.

    Return list[Surface] (sudah di-scale ke `size`) atau None jika file tidak ada.
    """
    assets_dir = Path(assets_dir)
    path = assets_dir / f"{name}_sheet.png"
    if not path.is_file():
        return None
    sheet = _load_surface(path)
    if sheet is None:
        return None

    sw, sh = sheet.get_size()
    if n_frames is None:
        n_frames = max(1, round(sw / sh)) if sh > 0 else 1
    n_frames = max(1, int(n_frames))
    fw = sw // n_frames
    if fw <= 0:
        return None

    frames = []
    for i in range(n_frames):
        rect = pygame.Rect(i * fw, 0, fw, sh)
        frames.append(sheet.subsurface(rect).copy())
    return _scale_frames(frames, size)


def load_animation(assets_dir, name, size, n_frames=None):
    """Coba muat animasi dari frame PNG berurutan, lalu sprite sheet.

    Return list[Surface] atau None jika tidak ada aset animasi.
    """
    frames = load_frame_sequence(assets_dir, name, size)
    if frames:
        return frames
    return load_sprite_sheet(assets_dir, name, size, n_frames=n_frames)


class FrameAnimator:
    """Pemutar animasi frame sederhana berbasis waktu.

    Pemakaian:
        anim = FrameAnimator(frames, fps=8.0)
        anim.update(dt)          # dt dalam detik
        surf = anim.current()    # Surface frame aktif (atau None jika frames kosong)

    Catatan: `self.frames` menyimpan REFERENSI list yang sama (tidak di-copy), sehingga
    pemanggil bisa membandingkan `anim.frames is frames` untuk mendeteksi perubahan set
    frame tanpa membuat ulang animator setiap frame.
    """

    def __init__(self, frames, fps=DEFAULT_FPS):
        self.frames = frames if frames else []
        self.fps = max(0.1, float(fps))
        self._t = 0.0
        self._idx = 0

    def __bool__(self):
        return bool(self.frames)

    def __len__(self):
        return len(self.frames)

    def set_frames(self, frames, fps=None):
        """Ganti set frame (dan opsional fps) tanpa membuat objek baru."""
        self.frames = frames if frames else []
        if fps is not None:
            self.fps = max(0.1, float(fps))
        self._t = 0.0
        self._idx = 0

    def update(self, dt):
        if len(self.frames) <= 1:
            return
        # Batasi dt agar lonjakan frame (mis. game sempat lag) tidak melompati banyak
        # frame sekaligus -> mencegah animasi "kejang" saat ada hiccup.
        dt = min(max(dt, 0.0), 0.25)
        self._t += dt
        step = 1.0 / self.fps
        while self._t >= step:
            self._t -= step
            self._idx = (self._idx + 1) % len(self.frames)

    def current(self):
        if not self.frames:
            return None
        return self.frames[self._idx % len(self.frames)]

    @property
    def index(self):
        return self._idx
