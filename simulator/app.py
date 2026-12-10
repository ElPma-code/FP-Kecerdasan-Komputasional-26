"""Class App (UI utama) + entry point untuk Shrimp Huzz.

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

from simulator import main as M  # noqa: E402  (konstanta, prototipe, Slider, Shrimp, load_asset)
from simulator.adapter import METHODS, evaluate  # noqa: E402
from simulator.effects import Celebration, draw_water_animation  # noqa: E402

# Ukuran sprite udang (kecil & imut). Bisa diperbesar lewat .png asli bila ada.
SHRIMP_SIZE = 52
PINATA_SIZE = 90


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
        self.font_button = M._font(26, bold=True)
        self.font_preset = M._font(18, bold=True)
        self.font_yay = M._font(44, bold=True)

        # ---- muat aset (prototipe otomatis bila .png belum ada) ----
        self.assets = {
            'bg_aquarium': M.load_asset('bg_aquarium', (560, 470)),
            'tablet_panel': M.load_asset('tablet_panel', (520, 470)),
            'button_normal': M.load_asset('button_normal', (360, 64)),
            'button_hover': M.load_asset('button_hover', (360, 64)),
            'shrimp_happy': M.load_asset('shrimp_happy', (SHRIMP_SIZE, SHRIMP_SIZE)),
            'shrimp_sad': M.load_asset('shrimp_sad', (SHRIMP_SIZE, SHRIMP_SIZE)),
            'pinata': M.load_asset('pinata', (PINATA_SIZE, PINATA_SIZE)),
        }

        # ---- layout ----
        self.left_rect = pygame.Rect(40, 110, 520, 470)
        self.right_rect = pygame.Rect(600, 110, 560, 470)
        self.button_rect = pygame.Rect(120, 600, 360, 64)
        self.results_rect = pygame.Rect(600, 590, 560, 130)

        # ---- slider di atas tablet ----
        self.sliders = []
        sx = self.left_rect.left + 40
        sw = self.left_rect.width - 80
        sy = self.left_rect.top + 90
        gap = 78
        for i, (key, label, lo, hi, default, step, unit) in enumerate(M.SLIDERS):
            rect = pygame.Rect(sx, sy + i * gap, sw, 10)
            self.sliders.append(M.Slider(key, label, lo, hi, default, step, unit, rect))

        # ---- tombol preset demo (di bawah slider, dalam tablet) ----
        self.preset_rects = []
        pw, ph = 130, 34
        px0 = self.left_rect.left + 40
        py0 = self.left_rect.bottom - 60
        for i, _ in enumerate(M.PRESETS):
            self.preset_rects.append(pygame.Rect(px0 + i * (pw + 12), py0, pw, ph))
        self.preset_hover = -1

        # ---- kawanan udang ----
        self.shrimps = []
        self._spawn_shrimps()

        # ---- selebrasi (pinata + confetti + Yay!) ----
        self.celebration = Celebration(self.right_rect, rng=self.rng, duration=3.0)
        self.celebration.set_pinata(self.assets['pinata'])

        # ---- state interaksi ----
        self.result = None
        self.analyzing = False
        self.analyze_start = 0
        self.ANALYZE_MS = 1000
        self.shrimp_state = 'happy'
        self.button_hovered = False
        self.water_color = M.WATER_COLORS['Good']
        self.water_target = M.WATER_COLORS['Good']
        self.bubbles = []

        self._recompute()

    def _spawn_shrimps(self):
        self.shrimps = []
        for _ in range(6):
            self.shrimps.append(M.Shrimp(self.right_rect, self.rng, size=SHRIMP_SIZE))

    def _inputs(self):
        return {s.key: s.value for s in self.sliders}

    def _recompute(self):
        inp = self._inputs()
        self.result = evaluate(inp['do'], inp['ph'], inp['temp'], inp['sal'])
        cls = self.result['mamdani']['class']
        self.water_target = M.WATER_COLORS.get(cls, M.WATER_COLORS['NoOutput'])

    def _apply_preset(self, idx):
        _, do, ph, temp, sal, _ = M.PRESETS[idx]
        vals = {'do': do, 'ph': ph, 'temp': temp, 'sal': sal}
        for s in self.sliders:
            s.value = s._quantize(vals[s.key])
        self._recompute()

    def _start_analysis(self):
        self.analyzing = True
        self.analyze_start = pygame.time.get_ticks()

    def _finish_analysis(self):
        self._recompute()
        self.analyzing = False
        mamdani_cls = self.result['mamdani']['class']
        self.shrimp_state = 'happy' if mamdani_cls in ('Good', 'Medium') else 'sad'
        # Selebrasi hanya saat kualitas Good.
        if mamdani_cls == 'Good':
            self.celebration.trigger()
        else:
            self.celebration.stop()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.running = False
            elif event.type == pygame.MOUSEMOTION:
                self.button_hovered = self.button_rect.collidepoint(event.pos)
                self.preset_hover = -1
                for i, r in enumerate(self.preset_rects):
                    if r.collidepoint(event.pos):
                        self.preset_hover = i
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.button_rect.collidepoint(event.pos) and not self.analyzing:
                    self._start_analysis()
                    continue
                for i, r in enumerate(self.preset_rects):
                    if r.collidepoint(event.pos) and not self.analyzing:
                        self._apply_preset(i)
                        break
            if not self.analyzing:
                for s in self.sliders:
                    s.handle_event(event)

    def update(self):
        now = pygame.time.get_ticks()
        dt = self.clock.get_time() / 1000.0
        t = now / 1000.0

        if self.analyzing and now - self.analyze_start >= self.ANALYZE_MS:
            self._finish_analysis()

        # animasi udang + gelembung
        for sh in self.shrimps:
            sh.update(dt)
            if sh.bubble_timer <= 0:
                sh.bubble_timer = self.rng.uniform(1.2, 3.0)
                px, py = sh.pos(t)
                self.bubbles.append([px + 12, py - 8, self.rng.uniform(2, 4)])

        for b in self.bubbles:
            b[1] -= 40 * dt
        self.bubbles = [b for b in self.bubbles if b[1] > self.right_rect.top + 20]

        # transisi warna air halus
        self.water_color = tuple(
            int(self.water_color[i] + (self.water_target[i] - self.water_color[i]) * min(1.0, dt * 3))
            for i in range(3)
        )

        # selebrasi (pinata + confetti)
        self.celebration.update(dt)

    def draw(self):
        self.screen.fill(M.SAND)
        self._draw_header()
        self._draw_tablet()
        self._draw_aquarium()
        self._draw_button()
        self._draw_results()
        self._draw_disclaimer()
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

        title = self.font_title.render("Shrimp Huzz", True, M.SEA_DEEP)
        self.screen.blit(title, (40, 24))
        sub = self.font_small.render(
            "Simulator Perbandingan Metode FIS — cek kualitas air untuk si udang!",
            True, M.TEXT_DIM)
        self.screen.blit(sub, (42, 70))

    def _draw_tablet(self):
        self.screen.blit(self.assets['tablet_panel'], self.left_rect.topleft)
        hdr = self.font_h2.render("Input Sensor", True, M.TEXT)
        self.screen.blit(hdr, (self.left_rect.left + 40, self.left_rect.top + 34))
        for s in self.sliders:
            s.draw(self.screen, self.font_label, self.font_value)

        # preset demo
        lbl = self.font_tiny.render("Contoh demo:", True, M.TEXT_DIM)
        self.screen.blit(lbl, (self.left_rect.left + 40, self.preset_rects[0].top - 22))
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
        # background akuarium
        self.screen.blit(self.assets['bg_aquarium'], self.right_rect.topleft)

        # lapisan warna air sesuai kualitas (menutupi area laut, semi transparan)
        water = pygame.Surface((self.right_rect.width - 12, self.right_rect.height - 12),
                               pygame.SRCALPHA)
        water.fill((*self.water_color, 90))
        self.screen.blit(water, (self.right_rect.left + 6, self.right_rect.top + 6))

        t = pygame.time.get_ticks() / 1000.0

        # animasi air: gelombang permukaan + shimmer bergerak
        draw_water_animation(self.screen, self.right_rect, self.water_color, t)

        # gelembung naik
        for bx, by, br in self.bubbles:
            pygame.draw.circle(self.screen, (255, 255, 255, 180),
                               (int(bx), int(by)), int(br), 1)

        # kawanan udang (di dalam zona air)
        sprite = self.assets['shrimp_happy' if self.shrimp_state == 'happy' else 'shrimp_sad']
        for sh in self.shrimps:
            sh.draw(self.screen, sprite, t)

        # selebrasi (pinata + confetti + Yay!) saat Good
        self.celebration.draw(self.screen, self.font_yay)

        # label status
        status = "Udang: Senang" if self.shrimp_state == 'happy' else "Udang: Sedih"
        col = M.GOOD if self.shrimp_state == 'happy' else M.BAD
        tag = self.font_small.render(status, True, col)
        self.screen.blit(tag, (self.right_rect.left + 16, self.right_rect.top + 12))

    def _draw_button(self):
        img = self.assets['button_hover' if self.button_hovered else 'button_normal']
        self.screen.blit(img, self.button_rect.topleft)
        label = self.font_button.render("CEK KUALITAS AIR!", True, (255, 255, 255))
        self.screen.blit(label, (self.button_rect.centerx - label.get_width() // 2,
                                 self.button_rect.centery - label.get_height() // 2))

    def _draw_results(self):
        panel = self.results_rect
        pygame.draw.rect(self.screen, M.PANEL, panel, border_radius=14)
        pygame.draw.rect(self.screen, M.SEA, panel, width=2, border_radius=14)
        hdr = self.font_small.render("Hasil Perbandingan 5 Metode", True, M.TEXT)
        self.screen.blit(hdr, (panel.left + 14, panel.top + 8))

        if self.result is None:
            return

        n = len(METHODS)
        col_w = (panel.width - 28) // n
        y0 = panel.top + 34
        for i, m in enumerate(METHODS):
            r = self.result[m]
            x = panel.left + 14 + i * col_w
            name = self.font_tiny.render(M.METHOD_LABELS[m], True, M.TEXT_DIM)
            self.screen.blit(name, (x, y0))
            cls = r['class']
            col = M.CLASS_COLORS.get(cls, M.TEXT)
            cls_txt = self.font_small.render(cls, True, col)
            self.screen.blit(cls_txt, (x, y0 + 20))
            idx_txt = "—" if r['index'] is None else f"{r['index']:.1f}"
            idx = self.font_small.render(idx_txt, True, M.TEXT)
            self.screen.blit(idx, (x, y0 + 44))

        if self.result.get('paper_no_output'):
            cov = self.result.get('paper_coverage_pct', 18.1)
            warn = self.font_tiny.render(
                f"! Paper NoOutput (coverage {cov}%)", True, M.BANNER_RED)
            self.screen.blit(warn, (panel.left + 14, panel.bottom - 22))

    def _draw_analyzing_overlay(self):
        overlay = pygame.Surface((M.WIDTH, M.HEIGHT), pygame.SRCALPHA)
        overlay.fill(M.OVERLAY)
        self.screen.blit(overlay, (0, 0))
        msg = self.font_h2.render("Sedang Menganalisis Air...", True, M.SEA_DEEP)
        self.screen.blit(msg, (M.WIDTH // 2 - msg.get_width() // 2, M.HEIGHT // 2 - 20))
        dots = "." * (1 + (pygame.time.get_ticks() // 300) % 3)
        d = self.font_h2.render(dots, True, M.CORAL)
        self.screen.blit(d, (M.WIDTH // 2 - d.get_width() // 2, M.HEIGHT // 2 + 16))

    def _draw_disclaimer(self):
        txt = self.font_tiny.render(
            "Simulasi standar evaluasi, bukan validasi lapangan", True, M.TEXT_DIM)
        self.screen.blit(txt, (40, M.HEIGHT - 24))

    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(M.FPS)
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


if __name__ == '__main__':
    main()
