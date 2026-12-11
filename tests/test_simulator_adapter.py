"""Uji unit simulator/adapter.py + smoke-test headless UI Pygame (simulator/app.py).

Jalankan dari root repo: pytest tests/test_simulator_adapter.py

Mencakup: 5 metode FIS, crisp wrapper, paper NoOutput, state perhitungan (D7),
UI headless, animasi frame udang, 4 state udang, konversi GIF->PNG, regresi
anti-seizure, fitur visual (skala per-state, dead mengambang, tint), dan preset demo.
"""
import os
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from simulator import adapter as A  # noqa: E402
from src import fis_fixed as F  # noqa: E402
from src import fis_paper as P  # noqa: E402

# Contoh hitung §6.2 (input normal, semua metode punya output).
EXAMPLE = (5.2, 7.45, 29, 20)


def _find_paper_no_output():
    """Cari satu input yang membuat FIS paper NoOutput (tidak ada aturan aktif)."""
    for do in np.linspace(0.5, 13.5, 27):
        for ph in np.linspace(6.1, 9.9, 20):
            for temp in np.linspace(18.5, 39.5, 22):
                for sal in np.linspace(0.5, 39.5, 20):
                    _, cls, _ = P.infer_paper(np.array([[do, ph, temp, sal]], float), 'mamdani')
                    if cls[0] == -1:
                        return (float(do), float(ph), float(temp), float(sal))
    raise AssertionError('tidak menemukan input NoOutput untuk FIS paper')


# ---------------------------------------------------------------- struktur hasil

def test_evaluate_returns_all_five_methods():
    hasil = A.evaluate(*EXAMPLE)
    for m in ('mamdani', 'sugeno', 'tsukamoto', 'paper', 'crisp'):
        assert m in hasil, f'metode {m} hilang dari hasil'
        assert hasil[m]['method'] == m
    assert set(A.METHODS) == {'mamdani', 'sugeno', 'tsukamoto', 'paper', 'crisp'}


def test_evaluate_echoes_input():
    hasil = A.evaluate(*EXAMPLE)
    assert hasil['input'] == {'do': 5.2, 'ph': 7.45, 'temp': 29.0, 'sal': 20.0}


def test_disclaimer_present():
    hasil = A.evaluate(*EXAMPLE)
    assert isinstance(hasil['disclaimer'], str) and hasil['disclaimer']
    assert 'bukan validasi lapangan' in hasil['disclaimer'].lower()


def test_paper_coverage_indicator_is_18_1():
    hasil = A.evaluate(*EXAMPLE)
    assert hasil['paper_coverage_pct'] == pytest.approx(18.1)


# ---------------------------------------------------------------- input normal

def test_normal_input_all_methods_have_valid_class():
    hasil = A.evaluate(*EXAMPLE)
    for m in A.METHODS:
        r = hasil[m]
        assert r['class'] in F.CL, f'{m}: kelas {r["class"]!r} tidak valid'
        assert r['class_id'] in (0, 1, 2, 3)
        assert r['no_output'] is False
        assert r['index'] is not None and 0.0 <= r['index'] <= 100.0


def test_normal_input_matches_src_directly():
    """Adapter tidak boleh mengubah angka: harus sama persis dengan panggilan langsung ke src."""
    X = np.array([EXAMPLE], float)
    hasil = A.evaluate(*EXAMPLE)
    for m in ('mamdani', 'sugeno', 'tsukamoto'):
        index, cls, _ = F.infer(X, m)
        assert hasil[m]['index'] == pytest.approx(float(index[0]))
        assert hasil[m]['class_id'] == int(cls[0])
    p_index, p_cls, _ = P.infer_paper(X, 'mamdani')
    assert hasil['paper']['class_id'] == int(p_cls[0])


def test_example_6_2_known_values():
    """Contoh §6.2: Mamdani 69.97, Sugeno 67.86, Tsukamoto 61.06, kelas Medium."""
    hasil = A.evaluate(*EXAMPLE)
    assert round(hasil['mamdani']['index'], 2) == 69.97
    assert round(hasil['sugeno']['index'], 2) == 67.86
    assert round(hasil['tsukamoto']['index'], 2) == 61.06
    assert hasil['mamdani']['class'] == 'Medium'


# ---------------------------------------------------------------- crisp wrapper

def test_crisp_equals_infer_mult_zero():
    """Crisp harus identik dengan infer(X, 'mamdani', mult=0) dari fis_fixed.py."""
    X = np.array([EXAMPLE], float)
    index, cls, _ = F.infer(X, 'mamdani', mult=0)
    hasil = A.evaluate(*EXAMPLE)
    assert hasil['crisp']['index'] == pytest.approx(float(index[0]))
    assert hasil['crisp']['class_id'] == int(cls[0])


def test_infer_crisp_wrapper_direct():
    X = np.array([EXAMPLE], float)
    a = A.infer_crisp(X)
    b = F.infer(X, 'mamdani', mult=0)
    np.testing.assert_array_equal(a[0], b[0])
    np.testing.assert_array_equal(a[1], b[1])


# ---------------------------------------------------------------- paper NoOutput

def test_paper_no_output_is_flagged():
    """Input yang tidak tercakup rule base paper -> NoOutput ditandai eksplisit."""
    x = _find_paper_no_output()
    hasil = A.evaluate(*x)
    assert hasil['paper']['no_output'] is True
    assert hasil['paper']['class'] == 'NoOutput'
    assert hasil['paper']['class_id'] == -1
    assert hasil['paper']['index'] is None
    assert hasil['paper_no_output'] is True


def test_paper_no_output_does_not_break_other_methods():
    """Saat paper NoOutput, FIS diperbaiki & crisp tetap memberi kelas valid."""
    x = _find_paper_no_output()
    hasil = A.evaluate(*x)
    for m in ('mamdani', 'sugeno', 'tsukamoto', 'crisp'):
        assert hasil[m]['no_output'] is False
        assert hasil[m]['class'] in F.CL


def test_paper_no_output_matches_src():
    """Penandaan NoOutput konsisten dengan infer_paper() langsung (cls == -1)."""
    x = _find_paper_no_output()
    _, cls, _ = P.infer_paper(np.array([x], float), 'mamdani')
    assert int(cls[0]) == -1
    assert A.evaluate(*x)['paper']['class_id'] == -1


# ---------------------------------------------------------------- state perhitungan (D7 dll.)

def test_class_argmax_matches_src_for_fixed_methods():
    """class_argmax (D7) harus sama dengan F.assess()/F.class_argmax() dari src."""
    X = np.array([EXAMPLE], float)
    hasil = A.evaluate(*EXAMPLE)
    for m in ('mamdani', 'sugeno', 'tsukamoto'):
        detail = F.assess(X[0], method=m)
        assert hasil[m]['class_argmax'] == detail['class_argmax']
        assert hasil[m]['class_argmax_id'] == F.CL.index(detail['class_argmax'])


def test_class_argmax_matches_src_for_paper():
    X = np.array([EXAMPLE], float)
    _, _, p_alpha = P.infer_paper(X, 'mamdani')
    expected = int(P.class_argmax(p_alpha, P.RULES_PAPER[:, 4])[0])
    hasil = A.evaluate(*EXAMPLE)
    assert hasil['paper']['class_argmax_id'] == expected


def test_argmax_differs_flag_is_consistent():
    """argmax_differs True tepat ketika class_argmax_id != class_id (dan bukan NoOutput)."""
    hasil = A.evaluate(*EXAMPLE)
    for m in A.METHODS:
        r = hasil[m]
        expected = (not r['no_output']) and r['class_argmax_id'] >= 0 \
            and r['class_argmax_id'] != r['class_id']
        assert r['argmax_differs'] == expected


def test_class_strength_matches_src():
    X = np.array([EXAMPLE], float)
    hasil = A.evaluate(*EXAMPLE)
    for m in ('mamdani', 'sugeno', 'tsukamoto'):
        detail = F.assess(X[0], method=m)
        for c in F.CL:
            assert hasil[m]['class_strength'][c] == pytest.approx(detail['class_strength'][c])


def test_memberships_match_src():
    X = np.array([EXAMPLE], float)
    hasil = A.evaluate(*EXAMPLE)
    detail = F.assess(X[0], method='mamdani')
    for v in F.FEAT:
        for c in F.CL:
            assert hasil['mamdani']['memberships'][v][c] == pytest.approx(
                detail['memberships'][v][c])


def test_fired_rules_count_matches_alpha():
    """n_fired = jumlah aturan dengan alpha > 0, konsisten dengan array alpha."""
    hasil = A.evaluate(*EXAMPLE)
    for m in A.METHODS:
        r = hasil[m]
        assert r['n_fired'] == int(np.sum(r['alpha'] > 0))
        assert r['n_fired'] == len(r['fired_rules'])


def test_paper_no_output_has_zero_fired_rules():
    x = _find_paper_no_output()
    hasil = A.evaluate(*x)
    assert hasil['paper']['n_fired'] == 0
    assert hasil['paper']['class_argmax'] == 'NoOutput'
    assert hasil['paper']['class_argmax_id'] == -1


# ---------------------------------------------------------------- predict (smoke)

def test_predict_returns_json_friendly_summary():
    ringkas = A.predict(*EXAMPLE)
    assert set(ringkas['classes']) == set(A.METHODS)
    assert set(ringkas['class_argmax']) == set(A.METHODS)
    assert ringkas['paper_coverage_pct'] == pytest.approx(18.1)
    for v in ringkas['classes'].values():
        assert isinstance(v, str)
    for v in ringkas['class_argmax'].values():
        assert isinstance(v, str)


# ---------------------------------------------------------------- UI headless (smoke)

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')


def test_app_builds_and_draws_headless():
    """App bisa dibangun & digambar headless; state perhitungan baru tersedia untuk UI."""
    from simulator.app import build_app

    app = build_app(headless=True)
    try:
        app._recompute()
        app.update()
        app.draw()
        r = app.result
        for m in ('mamdani', 'sugeno', 'tsukamoto', 'paper', 'crisp'):
            assert 'class_argmax' in r[m]
            assert 'n_fired' in r[m]
            assert 'argmax_differs' in r[m]
    finally:
        import pygame
        pygame.quit()


def test_app_preset_and_analysis_cycle_headless():
    """Siklus preset + analisis selesai tidak boleh crash saat menggambar."""
    from simulator.app import build_app

    app = build_app(headless=True)
    try:
        for i in range(len(app.preset_rects)):
            app._apply_preset(i)
            app.update()
            app.draw()
        app._start_analysis()
        app._finish_analysis()
        app.update()
        app.draw()
    finally:
        import pygame
        pygame.quit()


# ---------------------------------------------------------------- animasi frame udang

def _make_png(path, color, size=(16, 16)):
    """Buat file PNG solid kecil untuk menguji loader animasi."""
    import pygame
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill(color)
    pygame.image.save(surf, str(path))


def test_frame_animator_cycles_and_wraps():
    """FrameAnimator memutar frame sesuai fps dan kembali ke awal (loop)."""
    import pygame
    from simulator.animation import FrameAnimator

    pygame.init()
    try:
        frames = [pygame.Surface((8, 8)) for _ in range(3)]
        anim = FrameAnimator(frames, fps=10.0)  # 0.1 s per frame
        assert len(anim) == 3
        assert anim.current() is frames[0]
        anim.update(0.1)
        assert anim.index == 1
        anim.update(0.1)
        assert anim.index == 2
        anim.update(0.1)  # wrap ke 0
        assert anim.index == 0
    finally:
        pygame.quit()


def test_frame_animator_single_frame_is_stable():
    import pygame
    from simulator.animation import FrameAnimator

    pygame.init()
    try:
        frames = [pygame.Surface((8, 8))]
        anim = FrameAnimator(frames, fps=10.0)
        anim.update(5.0)
        assert anim.index == 0
        assert anim.current() is frames[0]
    finally:
        pygame.quit()


def test_frame_animator_keeps_reference_to_frames():
    """FrameAnimator menyimpan referensi list yang sama (bukan copy) -> `is` bisa dipakai."""
    import pygame
    from simulator.animation import FrameAnimator

    pygame.init()
    try:
        frames = [pygame.Surface((8, 8)) for _ in range(2)]
        anim = FrameAnimator(frames, fps=4.0)
        assert anim.frames is frames
    finally:
        pygame.quit()


def test_frame_animator_clamps_large_dt():
    """dt besar (lag) tidak boleh melompati banyak frame sekaligus (anti-seizure)."""
    import pygame
    from simulator.animation import FrameAnimator

    pygame.init()
    try:
        frames = [pygame.Surface((8, 8)) for _ in range(5)]
        anim = FrameAnimator(frames, fps=4.0)  # 0.25 s per frame
        anim.update(10.0)
        assert anim.index == 1
    finally:
        pygame.quit()


def test_load_frame_sequence_from_pngs(tmp_path):
    """Loader memuat {name}_0.png, {name}_1.png, ... berurutan dan meng-scale ke size."""
    import pygame
    from simulator.animation import load_frame_sequence

    pygame.init()
    try:
        _make_png(tmp_path / 'shrimp_happy_0.png', (255, 0, 0))
        _make_png(tmp_path / 'shrimp_happy_1.png', (0, 255, 0))
        _make_png(tmp_path / 'shrimp_happy_2.png', (0, 0, 255))
        frames = load_frame_sequence(tmp_path, 'shrimp_happy', (32, 32))
        assert frames is not None and len(frames) == 3
        for f in frames:
            assert f.get_size() == (32, 32)
    finally:
        pygame.quit()


def test_load_frame_sequence_missing_returns_none(tmp_path):
    import pygame
    from simulator.animation import load_frame_sequence

    pygame.init()
    try:
        assert load_frame_sequence(tmp_path, 'tidak_ada', (16, 16)) is None
    finally:
        pygame.quit()


def test_load_sprite_sheet_splits_frames(tmp_path):
    """Sprite sheet strip horizontal dipotong menjadi N frame sesuai rasio lebar:tinggi."""
    import pygame
    from simulator.animation import load_sprite_sheet

    pygame.init()
    try:
        sheet = pygame.Surface((64, 16), pygame.SRCALPHA)
        for i in range(4):
            sheet.fill((i * 60, 0, 0), pygame.Rect(i * 16, 0, 16, 16))
        pygame.image.save(sheet, str(tmp_path / 'shrimp_mad_sheet.png'))
        frames = load_sprite_sheet(tmp_path, 'shrimp_mad', (24, 24))
        assert frames is not None and len(frames) == 4
        for f in frames:
            assert f.get_size() == (24, 24)
    finally:
        pygame.quit()


def test_load_animation_prefers_sequence_then_sheet(tmp_path):
    """load_animation memakai frame berurutan bila ada; jika tidak, sprite sheet."""
    import pygame
    from simulator.animation import load_animation

    pygame.init()
    try:
        sheet = pygame.Surface((48, 16), pygame.SRCALPHA)
        pygame.image.save(sheet, str(tmp_path / 'x_sheet.png'))
        frames = load_animation(tmp_path, 'x', (16, 16))
        assert frames is not None and len(frames) == 3

        _make_png(tmp_path / 'x_0.png', (10, 10, 10))
        _make_png(tmp_path / 'x_1.png', (20, 20, 20))
        frames2 = load_animation(tmp_path, 'x', (16, 16))
        assert frames2 is not None and len(frames2) == 2
    finally:
        pygame.quit()


def test_shrimp_uses_frames_when_provided():
    """Shrimp dengan frames memutar frame; tanpa frames tetap menggambar sprite tunggal."""
    import pygame
    from simulator.main import Shrimp

    pygame.init()
    try:
        bounds = pygame.Rect(0, 0, 400, 300)
        rng = __import__('random').Random(1)
        frames = [pygame.Surface((20, 20)) for _ in range(3)]
        sh = Shrimp(bounds, rng, size=20, frames=frames, fps=10.0)
        assert sh.animator is not None and len(sh.animator) == 3
        sh.update(0.1)
        target = pygame.Surface((400, 300), pygame.SRCALPHA)
        sh.draw(target, frames[0], 1.0)

        sh2 = Shrimp(bounds, rng, size=20)  # tanpa frames
        assert sh2.animator is None
        sh2.draw(target, pygame.Surface((20, 20)), 1.0)
    finally:
        pygame.quit()


# ---------------------------------------------------------------- 4 state udang

def test_four_shrimp_states_defined():
    """Simulator mendefinisikan 4 state udang: happy, mid, mad, dead."""
    from simulator import main as M

    assert M.SHRIMP_STATES == ('happy', 'mid', 'mad', 'dead')
    for state in M.SHRIMP_STATES:
        assert state in M.SHRIMP_STATE_LABELS
        assert state in M.SHRIMP_STATE_COLORS


def test_class_to_shrimp_state_mapping():
    """Pemetaan kelas kualitas air -> state udang sesuai spesifikasi."""
    from simulator import main as M

    assert M.CLASS_TO_SHRIMP_STATE['Good'] == 'happy'
    assert M.CLASS_TO_SHRIMP_STATE['Medium'] == 'mid'
    assert M.CLASS_TO_SHRIMP_STATE['Bad'] == 'mad'
    assert M.CLASS_TO_SHRIMP_STATE['Very Bad'] == 'dead'
    assert M.CLASS_TO_SHRIMP_STATE['NoOutput'] == 'dead'


def test_proto_shrimp_all_states_render():
    """Prototipe udang untuk keempat state bisa digambar tanpa error (dari proto.py)."""
    import pygame
    from simulator.proto import _proto_shrimp

    pygame.init()
    try:
        for state in ('happy', 'mid', 'mad', 'dead'):
            surf = _proto_shrimp(64, 64, state=state)
            assert surf.get_size() == (64, 64)
    finally:
        pygame.quit()


def test_app_has_four_shrimp_assets_and_frames_headless():
    """App memuat aset & frame untuk 4 state udang (None bila aset animasi tidak ada)."""
    from simulator import main as M
    from simulator.app import build_app

    app = build_app(headless=True)
    try:
        for state in M.SHRIMP_STATES:
            assert f'shrimp_{state}' in app.assets
            assert state in app.shrimp_frames
            v = app.shrimp_frames[state]
            assert v is None or isinstance(v, list)
        app.update()
        app.draw()
    finally:
        import pygame
        pygame.quit()


def test_app_shrimp_state_follows_mamdani_class_headless():
    """Setelah analisis, state udang mengikuti kelas Mamdani (Good->happy, dst)."""
    from simulator import main as M
    from simulator.app import build_app

    app = build_app(headless=True)
    try:
        app._apply_preset(0)
        app._start_analysis()
        app._finish_analysis()
        cls = app.result['mamdani']['class']
        assert app.shrimp_state == M.CLASS_TO_SHRIMP_STATE[cls]
        app.update()
        app.draw()
    finally:
        import pygame
        pygame.quit()


# ---------------------------------------------------------------- fitur visual baru

def test_shrimp_state_scale_defined_for_all_states():
    """Setiap state punya skala sprite (happy & dead diperbesar agar konsisten)."""
    from simulator import main as M

    for state in M.SHRIMP_STATES:
        assert state in M.SHRIMP_STATE_SCALE
        assert M.SHRIMP_STATE_SCALE[state] > 0
    assert M.SHRIMP_STATE_SCALE['happy'] > 1.0
    assert M.SHRIMP_STATE_SCALE['dead'] > 1.0


def test_dead_shrimp_floats_at_water_surface():
    """State 'dead' menempatkan udang di PERMUKAAN air (bukan di dasar)."""
    import pygame
    from simulator.main import Shrimp
    from simulator.effects import water_zone

    pygame.init()
    try:
        bounds = pygame.Rect(0, 0, 400, 300)
        rng = __import__('random').Random(1)
        sh = Shrimp(bounds, rng, size=40)
        water_top, water_bottom = water_zone(bounds)

        _, y_dead = sh.pos(1.0, state='dead')
        assert abs(y_dead - water_top) < 40, 'udang dead harus mengambang dekat permukaan'
        assert y_dead < (water_top + water_bottom) / 2

        _, y_happy = sh.pos(1.0, state='happy')
        assert water_top <= y_happy <= water_bottom
    finally:
        pygame.quit()


def test_water_tints_defined_for_all_classes():
    """Warna tint air didefinisikan untuk semua kelas (kontras kualitas)."""
    from simulator import main as M

    for cls in ('Good', 'Medium', 'Bad', 'Very Bad', 'NoOutput'):
        assert cls in M.WATER_TINTS
        assert len(M.WATER_TINTS[cls]) == 4  # RGBA


def test_medium_tint_lighter_than_bad():
    """Tint Medium dibuat lebih ringan (alpha lebih kecil) daripada Bad & Very Bad."""
    from simulator import main as M

    alpha_medium = M.WATER_TINTS['Medium'][3]
    assert alpha_medium < M.WATER_TINTS['Bad'][3], 'tint Medium harus lebih ringan dari Bad'
    assert alpha_medium < M.WATER_TINTS['Very Bad'][3]


def test_draw_water_animation_accepts_tint():
    """draw_water_animation menerima parameter tint tanpa error."""
    import pygame
    from simulator.effects import draw_water_animation

    pygame.init()
    try:
        surf = pygame.Surface((400, 300), pygame.SRCALPHA)
        bounds = pygame.Rect(0, 0, 400, 300)
        draw_water_animation(surf, bounds, (90, 205, 225), 1.0, tint=(70, 200, 230, 70))
    finally:
        pygame.quit()


# ---------------------------------------------------------------- preset demo

def test_presets_include_very_bad():
    """Preset demo mencakup 'Very Bad' (total 4 preset)."""
    from simulator import main as M

    labels = [p[0] for p in M.PRESETS]
    assert 'Very Bad' in labels
    assert len(M.PRESETS) == 4


def test_very_bad_preset_yields_very_bad_class():
    """Preset 'Very Bad' benar-benar menghasilkan kelas Very Bad (Mamdani)."""
    from simulator import main as M

    preset = next(p for p in M.PRESETS if p[0] == 'Very Bad')
    _, do, ph, temp, sal, _ = preset
    hasil = A.evaluate(do, ph, temp, sal)
    assert hasil['mamdani']['class'] == 'Very Bad', (
        f"preset Very Bad menghasilkan {hasil['mamdani']['class']!r}, bukan 'Very Bad'")


def test_all_presets_map_to_expected_shrimp_states():
    """Setiap preset memetakan ke state udang yang diharapkan."""
    from simulator import main as M

    expected = {
        'Baik': 'happy',
        'Medium': 'mid',
        'Buruk': 'mad',
        'Very Bad': 'dead',
    }
    for label, do, ph, temp, sal, _ in M.PRESETS:
        hasil = A.evaluate(do, ph, temp, sal)
        cls = hasil['mamdani']['class']
        state = M.CLASS_TO_SHRIMP_STATE[cls]
        assert state == expected[label], (
            f"preset {label!r} -> kelas {cls!r} -> state {state!r}, "
            f"diharapkan {expected[label]!r}")


# ---------------------------------------------------------------- regresi anti-seizure

def test_app_animator_not_recreated_each_frame(tmp_path, monkeypatch):
    """REGRESI: animator udang TIDAK boleh dibuat ulang tiap frame (bug 'seizure')."""
    import pygame
    from simulator import app as appmod

    pygame.init()
    try:
        frames = [pygame.Surface((16, 16)) for _ in range(4)]
        app = appmod.build_app(headless=True)
        app.shrimp_frames['happy'] = frames
        app.shrimp_state = 'happy'
        app._sync_animators()

        animators_before = [sh.animator for sh in app.shrimps]
        assert all(a is not None for a in animators_before)

        for _ in range(5):
            app.draw()
        animators_after = [sh.animator for sh in app.shrimps]
        for a_before, a_after in zip(animators_before, animators_after):
            assert a_after is a_before, 'animator dibuat ulang tiap frame (bug seizure)'
    finally:
        pygame.quit()


def test_app_animator_index_advances_by_time_not_random(tmp_path):
    """_idx animator maju sesuai waktu (update), bukan di-reset acak saat draw()."""
    import pygame
    from simulator import app as appmod

    pygame.init()
    try:
        frames = [pygame.Surface((16, 16)) for _ in range(4)]
        app = appmod.build_app(headless=True)
        app.shrimp_frames['happy'] = frames
        app.shrimp_state = 'happy'
        app._sync_animators()

        sh = app.shrimps[0]
        sh.animator.fps = 10.0
        sh.animator._idx = 0
        sh.animator._t = 0.0

        for _ in range(10):
            app.draw()
        assert sh.animator._idx == 0

        sh.animator.update(0.1)  # 1 langkah pada 10 fps
        assert sh.animator._idx == 1
    finally:
        pygame.quit()


# ---------------------------------------------------------------- konversi GIF -> PNG

def test_convert_gif_parse_state_valid():
    """parse_state mengenali nama 'shrimp_<state>.gif' yang valid."""
    from simulator.convert_gif import parse_state

    assert parse_state(Path('shrimp_happy.gif')) == 'happy'
    assert parse_state(Path('shrimp_mid.gif')) == 'mid'
    assert parse_state(Path('shrimp_mad.gif')) == 'mad'
    assert parse_state(Path('shrimp_dead.gif')) == 'dead'
    assert parse_state(Path('Shrimp_HAPPY.GIF')) == 'happy'


def test_convert_gif_parse_state_invalid():
    """Nama yang tidak sesuai pola -> None."""
    from simulator.convert_gif import parse_state

    assert parse_state(Path('udang.gif')) is None
    assert parse_state(Path('shrimp_marah.gif')) is None
    assert parse_state(Path('happy.gif')) is None


def test_convert_gif_produces_frames(tmp_path):
    """Konversi GIF multi-frame menghasilkan shrimp_<state>_0.png, _1.png, ..."""
    Image = pytest.importorskip('PIL.Image')

    from simulator.convert_gif import convert_gif

    frames = [Image.new('RGB', (16, 16), c) for c in ((255, 0, 0), (0, 255, 0), (0, 0, 255))]
    gif_path = tmp_path / 'shrimp_happy.gif'
    frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=100, loop=0)

    res = convert_gif(gif_path, tmp_path)
    assert res is not None
    state, n = res
    assert state == 'happy'
    assert n == 3
    for i in range(3):
        assert (tmp_path / f'shrimp_happy_{i}.png').is_file()


def test_convert_gif_max_frames(tmp_path):
    """--max-frames membatasi jumlah frame yang ditulis."""
    Image = pytest.importorskip('PIL.Image')

    from simulator.convert_gif import convert_gif

    frames = [Image.new('RGB', (16, 16), (i * 40, 0, 0)) for i in range(5)]
    gif_path = tmp_path / 'shrimp_mad.gif'
    frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=100, loop=0)

    res = convert_gif(gif_path, tmp_path, max_frames=2)
    assert res is not None
    _, n = res
    assert n == 2
    assert (tmp_path / 'shrimp_mad_0.png').is_file()
    assert (tmp_path / 'shrimp_mad_1.png').is_file()
    assert not (tmp_path / 'shrimp_mad_2.png').exists()


def test_convert_gif_invalid_name_skipped(tmp_path):
    """GIF dengan nama tidak valid dilewati (return None), tidak menulis frame."""
    Image = pytest.importorskip('PIL.Image')

    from simulator.convert_gif import convert_gif

    gif_path = tmp_path / 'udang.gif'
    Image.new('RGB', (16, 16), (1, 2, 3)).save(gif_path)
    assert convert_gif(gif_path, tmp_path) is None
    assert not list(tmp_path.glob('shrimp_*_0.png'))


def test_convert_all_roundtrip_to_loader(tmp_path):
    """Hasil konversi bisa langsung dimuat oleh loader animasi (integrasi end-to-end)."""
    Image = pytest.importorskip('PIL.Image')
    import pygame

    from simulator.animation import load_frame_sequence
    from simulator.convert_gif import convert_all

    frames = [Image.new('RGB', (16, 16), (i * 50, 100, 200)) for i in range(3)]
    gif_path = tmp_path / 'shrimp_dead.gif'
    frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=100, loop=0)

    results = convert_all(assets_dir=tmp_path)
    assert results.get('dead') == 3

    pygame.init()
    try:
        loaded = load_frame_sequence(tmp_path, 'shrimp_dead', (24, 24))
        assert loaded is not None and len(loaded) == 3
        for f in loaded:
            assert f.get_size() == (24, 24)
    finally:
        pygame.quit()
