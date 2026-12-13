"""Uji unit simulator/adapter.py + smoke-test headless UI Pygame (simulator/app.py).

Jalankan dari root repo: pytest tests/test_simulator_adapter.py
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

EXAMPLE = (5.2, 7.45, 29, 20)


def _find_paper_no_output():
    for do in np.linspace(0.5, 13.5, 27):
        for ph in np.linspace(6.1, 9.9, 20):
            for temp in np.linspace(18.5, 39.5, 22):
                for sal in np.linspace(0.5, 39.5, 20):
                    _, cls, _ = P.infer_paper(np.array([[do, ph, temp, sal]], float), 'mamdani')
                    if cls[0] == -1:
                        return (float(do), float(ph), float(temp), float(sal))
    raise AssertionError('tidak menemukan input NoOutput untuk FIS paper')


def test_evaluate_returns_all_five_methods():
    hasil = A.evaluate(*EXAMPLE)
    for m in ('mamdani', 'sugeno', 'tsukamoto', 'paper', 'crisp'):
        assert m in hasil
        assert hasil[m]['method'] == m
    assert set(A.METHODS) == {'mamdani', 'sugeno', 'tsukamoto', 'paper', 'crisp'}


def test_evaluate_echoes_input():
    assert A.evaluate(*EXAMPLE)['input'] == {'do': 5.2, 'ph': 7.45, 'temp': 29.0, 'sal': 20.0}


def test_disclaimer_present():
    hasil = A.evaluate(*EXAMPLE)
    assert isinstance(hasil['disclaimer'], str) and hasil['disclaimer']
    assert 'bukan validasi lapangan' in hasil['disclaimer'].lower()


def test_paper_coverage_indicator_is_18_1():
    assert A.evaluate(*EXAMPLE)['paper_coverage_pct'] == pytest.approx(18.1)


def test_normal_input_all_methods_have_valid_class():
    hasil = A.evaluate(*EXAMPLE)
    for m in A.METHODS:
        r = hasil[m]
        assert r['class'] in F.CL
        assert r['class_id'] in (0, 1, 2, 3)
        assert r['no_output'] is False
        assert r['index'] is not None and 0.0 <= r['index'] <= 100.0


def test_normal_input_matches_src_directly():
    X = np.array([EXAMPLE], float)
    hasil = A.evaluate(*EXAMPLE)
    for m in ('mamdani', 'sugeno', 'tsukamoto'):
        index, cls, _ = F.infer(X, m)
        assert hasil[m]['index'] == pytest.approx(float(index[0]))
        assert hasil[m]['class_id'] == int(cls[0])
    _, p_cls, _ = P.infer_paper(X, 'mamdani')
    assert hasil['paper']['class_id'] == int(p_cls[0])


def test_example_6_2_known_values():
    hasil = A.evaluate(*EXAMPLE)
    assert round(hasil['mamdani']['index'], 2) == 69.97
    assert round(hasil['sugeno']['index'], 2) == 67.86
    assert round(hasil['tsukamoto']['index'], 2) == 61.06
    assert hasil['mamdani']['class'] == 'Medium'


def test_crisp_equals_infer_mult_zero():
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


def test_paper_no_output_is_flagged():
    x = _find_paper_no_output()
    hasil = A.evaluate(*x)
    assert hasil['paper']['no_output'] is True
    assert hasil['paper']['class'] == 'NoOutput'
    assert hasil['paper']['class_id'] == -1
    assert hasil['paper']['index'] is None
    assert hasil['paper_no_output'] is True


def test_paper_no_output_does_not_break_other_methods():
    x = _find_paper_no_output()
    hasil = A.evaluate(*x)
    for m in ('mamdani', 'sugeno', 'tsukamoto', 'crisp'):
        assert hasil[m]['no_output'] is False
        assert hasil[m]['class'] in F.CL


def test_paper_no_output_matches_src():
    x = _find_paper_no_output()
    _, cls, _ = P.infer_paper(np.array([x], float), 'mamdani')
    assert int(cls[0]) == -1
    assert A.evaluate(*x)['paper']['class_id'] == -1


def test_class_argmax_matches_src_for_fixed_methods():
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
    assert A.evaluate(*EXAMPLE)['paper']['class_argmax_id'] == expected


def test_argmax_differs_flag_is_consistent():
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


def test_predict_returns_json_friendly_summary():
    ringkas = A.predict(*EXAMPLE)
    assert set(ringkas['classes']) == set(A.METHODS)
    assert set(ringkas['class_argmax']) == set(A.METHODS)
    assert ringkas['paper_coverage_pct'] == pytest.approx(18.1)
    for v in ringkas['classes'].values():
        assert isinstance(v, str)
    for v in ringkas['class_argmax'].values():
        assert isinstance(v, str)


os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')


def test_app_builds_and_draws_headless():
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


def _make_png(path, color, size=(16, 16)):
    import pygame
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill(color)
    pygame.image.save(surf, str(path))


def test_frame_animator_cycles_and_wraps():
    import pygame
    from simulator.animation import FrameAnimator
    pygame.init()
    try:
        frames = [pygame.Surface((8, 8)) for _ in range(3)]
        anim = FrameAnimator(frames, fps=10.0)
        assert len(anim) == 3
        assert anim.current() is frames[0]
        anim.update(0.1)
        assert anim.index == 1
        anim.update(0.1)
        assert anim.index == 2
        anim.update(0.1)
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
    import pygame
    from simulator.animation import FrameAnimator
    pygame.init()
    try:
        frames = [pygame.Surface((8, 8)) for _ in range(5)]
        anim = FrameAnimator(frames, fps=4.0)
        anim.update(10.0)
        assert anim.index == 1
    finally:
        pygame.quit()


def test_load_frame_sequence_from_pngs(tmp_path):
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
        sh2 = Shrimp(bounds, rng, size=20)
        assert sh2.animator is None
        sh2.draw(target, pygame.Surface((20, 20)), 1.0)
    finally:
        pygame.quit()


def test_four_shrimp_states_defined():
    from simulator import main as M
    assert M.SHRIMP_STATES == ('happy', 'mid', 'mad', 'dead')
    for state in M.SHRIMP_STATES:
        assert state in M.SHRIMP_STATE_LABELS
        assert state in M.SHRIMP_STATE_COLORS


def test_class_to_shrimp_state_mapping():
    from simulator import main as M
    assert M.CLASS_TO_SHRIMP_STATE['Good'] == 'happy'
    assert M.CLASS_TO_SHRIMP_STATE['Medium'] == 'mid'
    assert M.CLASS_TO_SHRIMP_STATE['Bad'] == 'mad'
    assert M.CLASS_TO_SHRIMP_STATE['Very Bad'] == 'dead'
    assert M.CLASS_TO_SHRIMP_STATE['NoOutput'] == 'dead'


def test_proto_shrimp_all_states_render():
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


def test_shrimp_state_scale_defined_for_all_states():
    from simulator import main as M
    for state in M.SHRIMP_STATES:
        assert state in M.SHRIMP_STATE_SCALE
        assert M.SHRIMP_STATE_SCALE[state] > 0
    assert M.SHRIMP_STATE_SCALE['happy'] > 1.0
    assert M.SHRIMP_STATE_SCALE['dead'] > 1.0


def test_dead_shrimp_floats_at_water_surface():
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
        assert abs(y_dead - water_top) < 40
        assert y_dead < (water_top + water_bottom) / 2
        _, y_happy = sh.pos(1.0, state='happy')
        assert water_top <= y_happy <= water_bottom
    finally:
        pygame.quit()


def test_water_tints_defined_for_all_classes():
    from simulator import main as M
    for cls in ('Good', 'Medium', 'Bad', 'Very Bad', 'NoOutput'):
        assert cls in M.WATER_TINTS
        assert len(M.WATER_TINTS[cls]) == 4


def test_medium_tint_lighter_than_bad():
    from simulator import main as M
    alpha_medium = M.WATER_TINTS['Medium'][3]
    assert alpha_medium < M.WATER_TINTS['Bad'][3]
    assert alpha_medium < M.WATER_TINTS['Very Bad'][3]


def test_draw_water_animation_accepts_tint():
    import pygame
    from simulator.effects import draw_water_animation
    pygame.init()
    try:
        surf = pygame.Surface((400, 300), pygame.SRCALPHA)
        bounds = pygame.Rect(0, 0, 400, 300)
        draw_water_animation(surf, bounds, (90, 205, 225), 1.0, tint=(70, 200, 230, 70))
    finally:
        pygame.quit()


def test_presets_include_very_bad():
    from simulator import main as M
    labels = [p[0] for p in M.PRESETS]
    assert 'Very Bad' in labels
    assert len(M.PRESETS) == 4


def test_very_bad_preset_yields_very_bad_class():
    from simulator import main as M
    preset = next(p for p in M.PRESETS if p[0] == 'Very Bad')
    _, do, ph, temp, sal, _ = preset
    assert A.evaluate(do, ph, temp, sal)['mamdani']['class'] == 'Very Bad'


def test_all_presets_map_to_expected_shrimp_states():
    from simulator import main as M
    expected = {'Baik': 'happy', 'Medium': 'mid', 'Buruk': 'mad', 'Very Bad': 'dead'}
    for label, do, ph, temp, sal, _ in M.PRESETS:
        cls = A.evaluate(do, ph, temp, sal)['mamdani']['class']
        assert M.CLASS_TO_SHRIMP_STATE[cls] == expected[label]


def test_app_animator_not_recreated_each_frame(tmp_path, monkeypatch):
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
            assert a_after is a_before
    finally:
        pygame.quit()


def test_app_animator_index_advances_by_time_not_random(tmp_path):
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
        sh.animator.update(0.1)
        assert sh.animator._idx == 1
    finally:
        pygame.quit()


def test_convert_gif_parse_state_valid():
    from simulator.convert_gif import parse_state
    assert parse_state(Path('shrimp_happy.gif')) == 'happy'
    assert parse_state(Path('shrimp_mid.gif')) == 'mid'
    assert parse_state(Path('shrimp_mad.gif')) == 'mad'
    assert parse_state(Path('shrimp_dead.gif')) == 'dead'
    assert parse_state(Path('Shrimp_HAPPY.GIF')) == 'happy'


def test_convert_gif_parse_state_invalid():
    from simulator.convert_gif import parse_state
    assert parse_state(Path('udang.gif')) is None
    assert parse_state(Path('shrimp_marah.gif')) is None
    assert parse_state(Path('happy.gif')) is None


def test_convert_gif_produces_frames(tmp_path):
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
    Image = pytest.importorskip('PIL.Image')
    from simulator.convert_gif import convert_gif
    gif_path = tmp_path / 'udang.gif'
    Image.new('RGB', (16, 16), (1, 2, 3)).save(gif_path)
    assert convert_gif(gif_path, tmp_path) is None
    assert not list(tmp_path.glob('shrimp_*_0.png'))


def test_convert_all_roundtrip_to_loader(tmp_path):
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


# ---------------------------------------------------------------- fitur UI baru

def test_preset_rects_form_2x2_grid():
    """Preset demo ditata grid 2x2: 2 kolom, 2 baris, tanpa tumpang tindih."""
    from simulator.app import build_app
    app = build_app(headless=True)
    try:
        rects = app.preset_rects
        assert len(rects) == 4
        assert rects[0].top == rects[1].top
        assert rects[2].top == rects[3].top
        assert rects[2].top > rects[0].top
        assert rects[0].left == rects[2].left
        assert rects[1].left == rects[3].left
        assert rects[1].left > rects[0].left
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                assert not rects[i].colliderect(rects[j])
    finally:
        import pygame
        pygame.quit()


def test_preset_rects_inside_tablet_panel():
    from simulator.app import build_app
    app = build_app(headless=True)
    try:
        for r in app.preset_rects:
            assert app.left_rect.contains(r)
    finally:
        import pygame
        pygame.quit()


def test_button_draws_solid_without_asset():
    """Tombol digambar solid tanpa menyentuh asset button_*."""
    from simulator.app import build_app
    app = build_app(headless=True)
    try:
        app.assets.pop('button_normal', None)
        app.assets.pop('button_hover', None)
        app.button_hovered = False
        app._draw_button()
        app.button_hovered = True
        app._draw_button()
    finally:
        import pygame
        pygame.quit()


def test_splash_inactive_by_default():
    from simulator.app import build_app
    app = build_app(headless=True)
    try:
        assert app.splash_active is False
    finally:
        import pygame
        pygame.quit()


def test_splash_start_skip_and_draw():
    from simulator.app import build_app
    app = build_app(headless=True)
    try:
        app._start_splash()
        assert app.splash_active is True
        app.draw()
        app._skip_splash()
        assert app.splash_active is False
    finally:
        import pygame
        pygame.quit()


def test_splash_auto_closes_after_timeout(monkeypatch):
    import pygame
    from simulator import app as appmod
    app = appmod.build_app(headless=True)
    try:
        app._start_splash()
        monkeypatch.setattr(pygame.time, 'get_ticks',
                            lambda: app.splash_start + appmod.SPLASH_MS + 1)
        app.update()
        assert app.splash_active is False
    finally:
        pygame.quit()


def test_splash_skip_on_click_and_space():
    import pygame
    from simulator.app import build_app
    app = build_app(headless=True)
    try:
        app._start_splash()
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, {'button': 1, 'pos': (10, 10)}))
        app.handle_events()
        assert app.splash_active is False
        app._start_splash()
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, {'key': pygame.K_SPACE}))
        app.handle_events()
        assert app.splash_active is False
    finally:
        pygame.quit()


def test_splash_has_large_shrimp_asset():
    from simulator.app import build_app
    app = build_app(headless=True)
    try:
        assert app.splash_shrimp is not None
        w, h = app.splash_shrimp.get_size()
        assert w >= 200 and h >= 200
    finally:
        import pygame
        pygame.quit()


def test_splash_uses_animation_frames_when_available():
    """Splash memakai frame animasi shrimp_happy_* (bukan hanya gambar statis)."""
    from simulator.app import build_app
    app = build_app(headless=True)
    try:
        # Bila aset animasi tersedia, splash_animator harus ada dan memutar frame.
        if app.splash_frames:
            assert app.splash_animator is not None
            assert len(app.splash_animator) == len(app.splash_frames)
            # Frame animasi splash berukuran besar (>= 200px).
            fw, fh = app.splash_frames[0].get_size()
            assert fw >= 200 and fh >= 200
        else:
            # Tanpa aset animasi, splash tetap punya gambar statis sebagai fallback.
            assert app.splash_animator is None
            assert app.splash_shrimp is not None
    finally:
        import pygame
        pygame.quit()


def test_splash_animator_advances_during_update():
    """Saat splash aktif, update() memajukan frame animator udang splash."""
    import pygame
    from simulator.app import build_app
    app = build_app(headless=True)
    try:
        if not app.splash_frames or len(app.splash_frames) < 2:
            pytest.skip('tidak ada aset animasi splash multi-frame')
        app._start_splash()
        app.splash_animator.fps = 10.0
        app.splash_animator._idx = 0
        app.splash_animator._t = 0.0
        app.update()  # dt kecil -> belum ganti frame
        assert app.splash_animator._idx == 0
        app.splash_animator.update(0.1)  # 1 langkah pada 10 fps
        assert app.splash_animator._idx == 1
    finally:
        pygame.quit()


def test_app_title_renamed():
    from simulator import main as M
    assert 'Shrimp Fuzz Fuzz Fuzz' in M.APP_TITLE
    assert 'Shrimp Huzz' not in M.APP_TITLE


# ---------------------------------------------------------------- audio placeholder

def test_generate_audio_creates_all_files():
    """Generator membuat semua file .wav placeholder yang didefinisikan audio.py."""
    import wave
    from simulator import audio as AUD
    from simulator import generate_audio as G

    created = G.generate_all(force=True)
    assert len(created) == len(G._GENERATORS)

    expected = {
        AUD.BGM_THEME, AUD.AMB_UNDERWATER,
        AUD.SFX_CLICK, AUD.SFX_HOVER, AUD.SFX_SLIDER,
        AUD.SFX_SPLASH, AUD.SFX_ANALYZING, AUD.SFX_CELEBRATION,
        AUD.SFX_RESULT['Good'], AUD.SFX_RESULT['Medium'],
        AUD.SFX_RESULT['Bad'], AUD.SFX_RESULT['VeryBad'],
        AUD.SFX_RESULT['NoOutput'],
    }
    for fname in expected:
        path = os.path.join(AUD._AUDIO_DIR, fname)
        assert os.path.isfile(path), f"file hilang: {fname}"
        assert os.path.getsize(path) > 44  # lebih dari header WAV
        with wave.open(path, 'rb') as wf:
            assert wf.getnchannels() == 1
            assert wf.getsampwidth() == 2
            assert wf.getframerate() == G.SAMPLE_RATE
            assert wf.getnframes() > 0


def test_generate_audio_all_wav_extension():
    """Semua konstanta audio memakai ekstensi .wav (placeholder)."""
    from simulator import audio as AUD
    names = [AUD.BGM_THEME, AUD.AMB_UNDERWATER, AUD.SFX_CLICK, AUD.SFX_HOVER,
             AUD.SFX_SLIDER, AUD.SFX_SPLASH, AUD.SFX_ANALYZING, AUD.SFX_CELEBRATION]
    names += list(AUD.SFX_RESULT.values())
    for n in names:
        assert n.endswith('.wav'), n
