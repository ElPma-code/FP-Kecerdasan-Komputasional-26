"""Uji unit simulator/adapter.py (jembatan UI Pygame ke src/fis_fixed.py & src/fis_paper.py).

Jalankan dari root repo: pytest tests/test_simulator_adapter.py

Yang diuji:
- evaluate() mengembalikan 5 metode: mamdani, sugeno, tsukamoto, paper, crisp.
- Input normal: semua metode menghasilkan kelas valid (0..3) dan skor 0..100.
- Crisp = wrapper eksplisit infer(X, 'mamdani', mult=0) dari fis_fixed.py.
- FIS paper menghasilkan NoOutput (-1) untuk input yang tidak tercakup rule base,
  dan adapter menandainya dengan 'no_output' == True dan 'class' == 'NoOutput'.
- Disclaimer simulasi selalu ada.
"""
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
    """Cari satu input yang membuat FIS paper NoOutput (tidak ada aturan aktif).

    Rule base paper hanya 68 dari 256 kombinasi anteseden, jadi banyak titik input
    tidak memicu aturan apa pun. Kita pindai grid kasar sampai menemukannya.
    """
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


# ---------------------------------------------------------------- predict (smoke)

def test_predict_returns_json_friendly_summary():
    ringkas = A.predict(*EXAMPLE)
    assert set(ringkas['classes']) == set(A.METHODS)
    assert ringkas['paper_coverage_pct'] == pytest.approx(18.1)
    # tidak boleh ada array numpy (harus JSON-friendly)
    for v in ringkas['classes'].values():
        assert isinstance(v, str)
