"""Class App (UI utama) + entry point untuk Shrimp Fuzz Fuzz Fuzz.

Dipisah dari main.py agar file tidak terlalu panjang. main.py meng-import dari sini.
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

from simulator import audio as A  # noqa: E402
from simulator import main as M  # noqa: E402
from simulator.adapter import METHODS, evaluate  # noqa: E402
from simulator.effects import Celebration, draw_water_animation  # noqa: E402

SHRIMP_SIZE = 52
PINATA_SIZE = 90
# FPS animasi frame udang (dipakai bila aset animasi tersedia).
SHRIMP_ANIM_FPS = 4.0

# Durasi splash screen (milidetik) sebelum otomatis masuk ke layar utama.
SPLASH_MS = 3000
# Ukuran gambar udang besar di splash screen.
SPLASH_SHRIMP_SIZE = 260
# FPS animasi udang di splash screen (lebih hidup dari udang akuarium).
SPLASH_ANIM_FPS = 8.0

# Teks subjudul (dipakai di splash screen & header layar utama).
SUBTITLE = "Bandingkan 5 metode FIS"

# Ukuran & posisi tombol mute (pojok kanan atas).
MUTE_BUTTON_SIZE = 44


def _fit_text(text, font, max_w):
    """Render `text`; bila lebih lebar dari `max_w`, perkecil font bertahap."""
    surf = font.render(text, True, (0, 0, 0))
    if surf.get_width() <= max_w:
        return surf, font
    size = font.get_height()
    while size > 10:
        size -= 1
        smaller = M._font(size)
        surf = smaller.render(text, True, (0, 0, 0))
        if surf.get_width() <= max_w:
            return surf, smaller
    return surf, font


class App:
    def __init__(self, headless=False):
        self.headless = headless
        pygame.init()
        pygame.display.set_caption(M.APP_TITLE)
        self.screen = pygame.display.set_mode((M.WIDTH, M.HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.rng = random.Random(42)

        # Font
        self.font_title = M._font(40, bold=True)
        self.font_h2 = M._font(26, bold=True)
        self.font_label = M._font(22)
        self.font_value = M._font(22, bold=True)
        self.font_small = M._font(18)
        self.font_tiny = M._font(15)
        self.font_micro = M._font(13)
        self.font_button = M._font(24, bold=True)   # tombol: sedikit lebih kecil
        self.font_preset = M._font(18, bold=True)
        self.font_yay = M._font(44, bold=True)
        # Font splash screen.
        self.font_splash_title = M._font(56, bold=True)
        self.font_splash_sub = M._font(20)
        # Font ikon mute.
        self.font_mute = M._font(26, bold=True)

        # ---- muat aset ----
        self.assets = {
            'bg_aquarium': M.load_asset('bg_aquarium', (560, 470)),
            'tablet_panel': M.load_asset('tablet_panel', (520, 470)),
            'button_normal': M.load_asset('button_normal', (360, 64)),
            'button_hover': M.load_asset('button_hover', (360, 64)),
            'pinata': M.load_asset('pinata', (PINATA_SIZE, PINATA_SIZE)),
        }
        for state in M.SHRIMP_STATES:
            self.assets[f'shrimp_{state}'] = M.load_asset(
                f'shrimp_{state}', (SHRIMP_SIZE, SHRIMP_SIZE))

        # ---- muat ANIMASI FRAME udang (opsional) ----
        self.shrimp_frames = {
            state: M.load_animation_asset(f'shrimp_{state}', (SHRIMP_SIZE, SHRIMP_SIZE))
            for state in M.SHRIMP_STATES
        }

        # ---- splash screen: udang besar BERANIMASI (pakai frame shrimp_happy_*) ----
        # Fallback ke gambar statis bila tidak ada frame animasi.
        self.splash_shrimp = M.load_asset('shrimp_happy', (SPLASH_SHRIMP_SIZE, SPLASH_SHRIMP_SIZE))
        self.splash_frames = M.load_animation_asset(
            'shrimp_happy', (SPLASH_SHRIMP_SIZE, SPLASH_SHRIMP_SIZE))
        self.splash_animator = (
            M.FrameAnimator(self.splash_frames, fps=SPLASH_ANIM_FPS)
            if self.splash_frames else None
        )

        # ---- layout ----
        self.left_rect = pygame.Rect(40, 110, 520, 470)
        self.right_rect = pygame.Rect(600, 110, 560, 470)
        self.button_rect = pygame.Rect(120, 600, 360, 64)
        self.results_rect = pygame.Rect(560, 584, 600, 168)
        # Tombol mute di pojok kanan atas.
        self.mute_rect = pygame.Rect(
            M.WIDTH - MUTE_BUTTON_SIZE - 20, 20, MUTE_BUTTON_SIZE, MUTE_BUTTON_SIZE)

        # ---- slider ----
        self.sliders = []
        sx = self.left_rect.left + 40
        sw = self.left_rect.width - 80
        sy = self.left_rect.top + 90
        gap = 78
        for i, (key, label, lo, hi, default, step, unit) in enumerate(M.SLIDERS):
            rect = pygame.Rect(sx, sy + i * gap, sw, 10)
            self.sliders.append(M.Slider(key, label, lo, hi, default, step, unit, rect))

        # ---- preset: grid 2x2 di dalam panel tablet ----
        # Baris 1: Baik, Medium | Baris 2: Buruk, Very Bad
        self.preset_rects = []
        pw, ph = 200, 40
        gap_x, gap_y = 20, 14
        px0 = self.left_rect.left + 40
        py0 = self.left_rect.bottom - 130
        for i, _ in enumerate(M.PRESETS):
            row, col = divmod(i, 2)
            x = px0 + col * (pw + gap_x)
            y = py0 + row * (ph + gap_y)
            self.preset_rects.append(pygame.Rect(x, y, pw, ph))
        self.preset_hover = -1

        # ---- kawanan udang ----
        self.shrimps = []
        self._spawn_shrimps()

        # ---- selebrasi ----
        self.celebration = Celebration(self.right_rect, rng=self.rng, duration=3.0)
        self.celebration.set_pinata(self.assets['pinata'])

        # ---- state interaksi ----
        self.result = None
        self.analyzing = False
        self.analyze_start = 0
        self.ANALYZE_MS = 1000
        self.shrimp_state = 'happy'
        self.button_hovered = False
        self.mute_hovered = False
        self.water_color = M.WATER_COLORS['Good']
        self.water_target = M.WATER_COLORS['Good']
        self.water_tint = M.WATER_TINTS['Good']
        self.water_tint_target = M.WATER_TINTS['Good']
        self.bubbles = []

        # ---- audio ----
        # AudioManager aman: silent bila mixer gagal init / file tidak ada.
        # Di headless, tetap dibuat (no-op) agar API konsisten untuk test.
        self.audio = A.create_audio(enabled=True)
        self._bgm_started = False

        # ---- splash screen ----
        # Default nonaktif agar test headless (draw/update langsung) tidak terpengaruh.
        # Diaktifkan oleh run() saat aplikasi benar-benar dijalankan.
        self.splash_active = False
        self.splash_start = 0

        self._recompute()
        self._sync_animators()

    # ------------------------------------------------------------------ splash
    def _start_splash(self):
        """Aktifkan splash screen dan mulai hitung mundur."""
        self.splash_active = True
        self.splash_start = pygame.time.get_ticks()
        # Mulai animasi udang splash dari frame acak agar terasa hidup.
        if self.splash_animator is not None and len(self.splash_animator) > 0:
            self.splash_animator._idx = self.rng.randrange(len(self.splash_animator))
            self.splash_animator._t = 0.0
        # SFX splash saat splash muncul.
        self.audio.play_splash()

    def _skip_splash(self):
        """Tutup splash screen dan masuk ke layar utama."""
        self.splash_active = False
        # BGM + ambience mulai setelah splash selesai.
        self._start_bgm()

    def _start_bgm(self):
        """Putar BGM & ambience sekali (idempoten)."""
        if self._bgm_started:
            return
        self._bgm_started = True
        self.audio.play_bgm()
        self.audio.play_ambience()

    def _draw_splash(self):
        """Gambar splash screen: udang besar BERANIMASI + judul ceria + subjudul kecil."""
        self.screen.fill(M.SKY_LIGHT)

        # Latar bergradasi lembut (langit -> pasir) agar ceria.
        bands = 40
        for i in range(bands):
            t = i / (bands - 1)
            col = (int(M.SKY_LIGHT[0] + (M.SAND[0] - M.SKY_LIGHT[0]) * t),
                   int(M.SKY_LIGHT[1] + (M.SAND[1] - M.SKY_LIGHT[1]) * t),
                   int(M.SKY_LIGHT[2] + (M.SAND[2] - M.SKY_LIGHT[2]) * t))
            y = int(M.HEIGHT * i / bands)
            pygame.draw.rect(self.screen, col, (0, y, M.WIDTH, M.HEIGHT // bands + 1))

        # Udang besar di tengah: pakai frame animasi bila ada, jika tidak gambar statis.
        t = pygame.time.get_ticks() / 1000.0
        bob = math.sin(t * 2.0) * 8
        img = None
        if self.splash_animator is not None:
            img = self.splash_animator.current()
        if img is None:
            img = self.splash_shrimp
        ix = M.WIDTH // 2 - img.get_width() // 2
        iy = int(M.HEIGHT * 0.30) - img.get_height() // 2 + bob
        self.screen.blit(img, (ix, iy))

        # Judul ceria dengan stroke.
        title = M.render_text_with_stroke(
            self.font_splash_title, "Shrimp Fuzz Fuzz Fuzz",
            M.CORAL, M.CORAL_DARK, stroke_width=3)
        self.screen.blit(title, (M.WIDTH // 2 - title.get_width() // 2,
                                 int(M.HEIGHT * 0.62)))

        # Subjudul kecil di paling bawah.
        sub = self.font_splash_sub.render(SUBTITLE, True, M.TEXT_DIM)
        self.screen.blit(sub, (M.WIDTH // 2 - sub.get_width() // 2, M.HEIGHT - 60))

        # Petunjuk skip.
        hint = self.font_tiny.render(
            "Klik layar atau tekan Spasi untuk mulai", True, M.TEXT_DIM)
        self.screen.blit(hint, (M.WIDTH // 2 - hint.get_width() // 2, M.HEIGHT - 34))

    # ------------------------------------------------------------------ helpers
    def _spawn_shrimps(self):
        self.shrimps = []
        for _ in range(6):
            self.shrimps.append(M.Shrimp(self.right_rect, self.rng, size=SHRIMP_SIZE))

    def _frames_for_state(self):
        return self.shrimp_frames.get(self.shrimp_state)

    def _sync_animators(self):
        """Setel animator tiap udang sesuai state saat ini (dipanggil saat state berubah)."""
        frames = self._frames_for_state()
        for sh in self.shrimps:
            if frames:
                if sh.animator is None:
                    sh.animator = M.FrameAnimator(frames, fps=SHRIMP_ANIM_FPS)
                    sh.animator._idx = self.rng.randrange(len(frames))
                elif sh.animator.frames is not frames:
                    sh.animator.set_frames(frames, fps=SHRIMP_ANIM_FPS)
                    sh.animator._idx = self.rng.randrange(len(frames))
            else:
                sh.animator = None

    def _inputs(self):
        return {s.key: s.value for s in self.sliders}

    def _recompute(self):
        inp = self._inputs()
        self.result = evaluate(inp['do'], inp['ph'], inp['temp'], inp['sal'])
        cls = self.result['mamdani']['class']
        self.water_target = M.WATER_COLORS.get(cls, M.WATER_COLORS['NoOutput'])
        self.water_tint_target = M.WATER_TINTS.get(cls, M.WATER_TINTS['NoOutput'])

    def _apply_preset(self, idx):
        _, do, ph, temp, sal, _ = M.PRESETS[idx]
        vals = {'do': do, 'ph': ph, 'temp': temp, 'sal': sal}
        for s in self.sliders:
            s.value = s._quantize(vals[s.key])
        self._recompute()
        # SFX klik saat preset dipilih.
        self.audio.play_click()

    def _start_analysis(self):
        self.analyzing = True
        self.analyze_start = pygame.time.get_ticks()
        # SFX klik + analyzing.
        self.audio.play_click()
        self.audio.play_analyzing()

    def _finish_analysis(self):
        self._recompute()
        self.analyzing = False
        mamdani_cls = self.result['mamdani']['class']
        self.shrimp_state = M.CLASS_TO_SHRIMP_STATE.get(mamdani_cls, 'dead')
        self._sync_animators()
        # SFX hasil sesuai kelas Mamdani.
        self.audio.play_result(mamdani_cls)
        if mamdani_cls == 'Good':
            self.celebration.trigger()
            # SFX selebrasi barengan confetti/pinata.
            self.audio.play_celebration()
        else:
            self.celebration.stop()

    def _toggle_mute(self):
        """Balik mute audio. Return status muted baru."""
        return self.audio.toggle_mute()

    # ------------------------------------------------------------------ events
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                continue
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.running = False
                continue
            # Tombol 'M' untuk mute/unmute (berlaku juga saat splash).
            if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                self._toggle_mute()
                continue

            # Saat splash aktif: klik / spasi untuk skip, selain itu abaikan input.
            if self.splash_active:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self._skip_splash()
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    self._skip_splash()
                continue

            if event.type == pygame.MOUSEMOTION:
                was_button = self.button_hovered
                was_mute = self.mute_hovered
                self.button_hovered = self.button_rect.collidepoint(event.pos)
                self.mute_hovered = self.mute_rect.collidepoint(event.pos)
                self.preset_hover = -1
                for i, r in enumerate(self.preset_rects):
                    if r.collidepoint(event.pos):
                        self.preset_hover = i
                # SFX hover saat mulai hover tombol/preset/mute.
                if (self.button_hovered and not was_button) or \
                        (self.mute_hovered and not was_mute) or \
                        (self.preset_hover >= 0):
                    self.audio.play_hover()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Tombol mute.
                if self.mute_rect.collidepoint(event.pos):
                    self._toggle_mute()
                    self.audio.play_click()
                    continue
                if self.button_rect.collidepoint(event.pos) and not self.analyzing:
                    self._start_analysis()
                    continue
                for i, r in enumerate(self.preset_rects):
                    if r.collidepoint(event.pos) and not self.analyzing:
                        self._apply_preset(i)
                        break
            if not self.analyzing:
                for s in self.sliders:
                    if s.handle_event(event):
                        # SFX slider (throttle di AudioManager).
                        self.audio.play_slider()

    # ------------------------------------------------------------------ update
    def update(self):
        now = pygame.time.get_ticks()
        dt = min(max(self.clock.get_time() / 1000.0, 0.0), 0.1)
        t = now / 1000.0

        # Splash screen: animasikan udang + auto-tutup setelah SPLASH_MS.
        if self.splash_active:
            if self.splash_animator is not None:
                self.splash_animator.update(dt)
            if now - self.splash_start >= SPLASH_MS:
                self._skip_splash()
            return

        if self.analyzing and now - self.analyze_start >= self.ANALYZE_MS:
            self._finish_analysis()

        # Saat menganalisis, udang BERHENTI bergerak (tidak update posisi/animasi).
        if not self.analyzing:
            for sh in self.shrimps:
                sh.update(dt)
                if sh.bubble_timer <= 0:
                    sh.bubble_timer = self.rng.uniform(1.2, 3.0)
                    px, py = sh.pos(t, state=self.shrimp_state)
                    self.bubbles.append([px + 12, py - 8, self.rng.uniform(2, 4)])

        for b in self.bubbles:
            b[1] -= 40 * dt
        self.bubbles = [b for b in self.bubbles if b[1] > self.right_rect.top + 20]

        # transisi warna & tint air halus
        self.water_color = tuple(
            int(self.water_color[i] + (self.water_target[i] - self.water_color[i]) * min(1.0, dt * 3))
            for i in range(3)
        )
        self.water_tint = tuple(
            int(self.water_tint[i] + (self.water_tint_target[i] - self.water_tint[i]) * min(1.0, dt * 3))
            for i in range(4)
        )

        self.celebration.update(dt)

    # ------------------------------------------------------------------ draw
    def draw(self):
        if self.splash_active:
            self._draw_splash()
            pygame.display.flip()
            return

        self.screen.fill(M.SAND)
        self._draw_header()
        self._draw_tablet()
        self._draw_aquarium()
        self._draw_button()
        self._draw_results()
        self._draw_disclaimer()
        self._draw_mute_button()
        if self.analyzing:
            self._draw_analyzing_overlay()
        pygame.display.flip()

    def _draw_header(self):
        pygame.draw.circle(self.screen, M.SUN, (M.WIDTH - 60, 46), 26)
        for a in range(0, 360, 45):
            rad = math.radians(a)
            x1 = M.WIDTH - 60 + math.cos(rad) * 32
            y1 = 46 + math.sin(rad) * 32
            x2 = M.WIDTH - 60 + math.cos(rad) * 40
            y2 = 46 + math.sin(rad) * 40
            pygame.draw.line(self.screen, M.SUN, (x1, y1), (x2, y2), 3)

        title = self.font_title.render("Shrimp Fuzz Fuzz Fuzz", True, M.SEA_DEEP)
        self.screen.blit(title, (40, 24))
        sub = self.font_small.render(
            f"{SUBTITLE} — cek kualitas air untuk si udang!", True, M.TEXT_DIM)
        self.screen.blit(sub, (42, 70))

    def _draw_mute_button(self):
        """Tombol mute 🔊/🔇 di pojok kanan atas."""
        r = self.mute_rect
        base = (255, 158, 112) if self.mute_hovered else M.PANEL
        border = M.CORAL if self.mute_hovered else M.SEA
        pygame.draw.rect(self.screen, base, r, border_radius=r.height // 2)
        pygame.draw.rect(self.screen, border, r, width=2, border_radius=r.height // 2)
        label = self.audio.mute_label()
        # Render emoji/teks; fallback ke teks ASCII bila font tidak mendukung emoji.
        try:
            txt = self.font_mute.render(label, True, M.TEXT)
        except Exception:
            txt = self.font_mute.render("M", True, M.TEXT)
        if txt.get_width() == 0:
            txt = self.font_mute.render("M", True, M.TEXT)
        self.screen.blit(txt, (r.centerx - txt.get_width() // 2,
                               r.centery - txt.get_height() // 2))

    def _draw_tablet(self):
        self.screen.blit(self.assets['tablet_panel'], self.left_rect.topleft)
        hdr = self.font_h2.render("Input Sensor", True, M.TEXT)
        self.screen.blit(hdr, (self.left_rect.left + 40, self.left_rect.top + 34))
        for s in self.sliders:
            s.draw(self.screen, self.font_label, self.font_value)

        for i, (name, *_rest) in enumerate(M.PRESETS):
            r = self.preset_rects[i]
            hovered = (self.preset_hover == i)
            col = M.CORAL if hovered else (200, 214, 220)
            pygame.draw.rect(self.screen, col, r, border_radius=10)
            pygame.draw.rect(self.screen, M.CORAL_DARK, r, width=2, border_radius=10)
            txt = self.font_preset.render(name, True, (255, 255, 255) if hovered else M.TEXT)
            self.screen.blit(txt, (r.centerx - txt.get_width() // 2,
                                   r.centery - txt.get_height() // 2))

    def _draw_aquarium(self):
        self.screen.blit(self.assets['bg_aquarium'], self.right_rect.topleft)

        # Lapisan warna air (semi transparan) + tint kontras per kualitas.
        water = pygame.Surface((self.right_rect.width - 12, self.right_rect.height - 12),
                               pygame.SRCALPHA)
        water.fill((*self.water_color, 90))
        self.screen.blit(water, (self.right_rect.left + 6, self.right_rect.top + 6))

        t = pygame.time.get_ticks() / 1000.0
        # draw_water_animation menggambar tint kontras + gelombang + shimmer.
        draw_water_animation(self.screen, self.right_rect, self.water_color, t,
                             tint=self.water_tint)

        for bx, by, br in self.bubbles:
            pygame.draw.circle(self.screen, (255, 255, 255, 180),
                               (int(bx), int(by)), int(br), 1)

        sprite = self.assets[f'shrimp_{self.shrimp_state}']
        # Saat menganalisis, udang berputar (spin) sebagai efek loading.
        spin = 0.0
        if self.analyzing:
            spin = (pygame.time.get_ticks() / 1000.0 * 360.0) % 360.0
        for sh in self.shrimps:
            sh.draw(self.screen, sprite, t, spin=spin, state=self.shrimp_state)

        self.celebration.draw(self.screen, self.font_yay)

        status = M.SHRIMP_STATE_LABELS.get(self.shrimp_state, 'Udang')
        col = M.SHRIMP_STATE_COLORS.get(self.shrimp_state, M.TEXT_DIM)
        tag = self.font_small.render(status, True, col)
        self.screen.blit(tag, (self.right_rect.left + 16, self.right_rect.top + 12))

    def _draw_button(self):
        """Tombol 'CEK KUALITAS AIR!' sebagai SATU rounded rectangle oranye solid.

        Tidak memakai asset gambar (yang bisa menimbulkan efek shadow/highlight dobel).
        Warna berubah sedikit saat hover agar tetap terasa interaktif.
        """
        base = (255, 158, 112) if self.button_hovered else M.CORAL
        dark = M.CORAL if self.button_hovered else M.CORAL_DARK
        # Bayangan tipis di bawah (satu lapis saja, tidak menutupi teks).
        shadow = self.button_rect.move(0, 4)
        pygame.draw.rect(self.screen, dark, shadow, border_radius=self.button_rect.height // 2)
        # Badan tombol solid.
        pygame.draw.rect(self.screen, base, self.button_rect, border_radius=self.button_rect.height // 2)
        pygame.draw.rect(self.screen, dark, self.button_rect, width=3,
                         border_radius=self.button_rect.height // 2)
        # Teks putih dengan stroke gelap, tepat di tengah.
        label = M.render_text_with_stroke(
            self.font_button, "CEK KUALITAS AIR!",
            M.BUTTON_TEXT, M.BUTTON_TEXT_STROKE, stroke_width=2)
        self.screen.blit(label, (self.button_rect.centerx - label.get_width() // 2,
                                 self.button_rect.centery - label.get_height() // 2))

    def _draw_results(self):
        """Panel hasil 5 metode: nama, kelas (warna dinamis), indeks, n aturan. Tanpa legenda kecil."""
        panel = self.results_rect
        pygame.draw.rect(self.screen, M.PANEL, panel, border_radius=14)
        pygame.draw.rect(self.screen, M.SEA, panel, width=2, border_radius=14)

        hdr = self.font_small.render("Hasil Perbandingan 5 Metode", True, M.TEXT)
        self.screen.blit(hdr, (panel.left + 16, panel.top + 8))

        if self.result is None:
            return

        n = len(METHODS)
        pad_x = 16
        col_w = (panel.width - 2 * pad_x) // n
        y_name = panel.top + 40
        y_class = y_name + 26
        y_index = y_class + 26
        y_fired = y_index + 26

        for i, m in enumerate(METHODS):
            r = self.result[m]
            x = panel.left + pad_x + i * col_w
            max_w = col_w - 6

            name_surf, _ = _fit_text(M.METHOD_LABELS[m], self.font_micro, max_w)
            name_surf = name_surf.copy()
            name_surf.fill(M.TEXT_DIM, special_flags=pygame.BLEND_RGBA_MULT)
            self.screen.blit(name_surf, (x, y_name))

            # Kelas dengan warna dinamis (Good=hijau, Medium=oranye, Bad=merah).
            cls = r['class']
            col = M.CLASS_COLORS.get(cls, M.TEXT)
            cls_surf, _ = _fit_text(cls, self.font_small, max_w)
            cls_surf = cls_surf.copy()
            cls_surf.fill(col, special_flags=pygame.BLEND_RGBA_MULT)
            self.screen.blit(cls_surf, (x, y_class))

            idx_txt = "—" if r['index'] is None else f"{r['index']:.1f}"
            idx = self.font_small.render(idx_txt, True, M.TEXT)
            self.screen.blit(idx, (x, y_index))

            nf = r.get('n_fired', 0)
            nf_txt = self.font_micro.render(f"{nf} aturan", True, M.TEXT_DIM)
            self.screen.blit(nf_txt, (x, y_fired))

        # Peringatan Paper NoOutput (coverage 18.1%) di baris paling bawah.
        if self.result.get('paper_no_output'):
            cov = self.result.get('paper_coverage_pct', 18.1)
            warn = self.font_micro.render(
                f"! Paper NoOutput (coverage {cov}%)", True, M.BANNER_RED)
            self.screen.blit(warn, (panel.left + pad_x, panel.bottom - 20))

    def _draw_analyzing_overlay(self):
        overlay = pygame.Surface((M.WIDTH, M.HEIGHT), pygame.SRCALPHA)
        overlay.fill(M.OVERLAY)
        self.screen.blit(overlay, (0, 0))
        msg = self.font_h2.render("Menganalisis Air...", True, M.SEA_DEEP)
        self.screen.blit(msg, (M.WIDTH // 2 - msg.get_width() // 2, M.HEIGHT // 2 - 20))
        dots = "." * (1 + (pygame.time.get_ticks() // 300) % 3)
        d = self.font_h2.render(dots, True, M.CORAL)
        self.screen.blit(d, (M.WIDTH // 2 - d.get_width() // 2, M.HEIGHT // 2 + 16))

    def _draw_disclaimer(self):
        txt = self.font_tiny.render(
            "Simulasi standar evaluasi, bukan validasi lapangan", True, M.TEXT_DIM)
        self.screen.blit(txt, (40, M.HEIGHT - 24))

    def run(self):
        # Tampilkan splash screen dulu sebelum layar utama.
        self._start_splash()
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(M.FPS)
        self.audio.stop_all()
        pygame.quit()


# ----------------------------------------------------------------------------- entry point
def _ensure_headless_if_needed():
    if os.environ.get('SDL_VIDEODRIVER'):
        return False
    has_display = bool(os.environ.get('DISPLAY')) or sys.platform in ('win32', 'darwin')
    if not has_display:
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        return True
    return False


def build_app(headless=None):
    if headless is None:
        headless = _ensure_headless_if_needed()
    elif headless:
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    return App(headless=headless)


def main():
    app = build_app()
    app.run()


if __name__ == "__main__":
    main()
