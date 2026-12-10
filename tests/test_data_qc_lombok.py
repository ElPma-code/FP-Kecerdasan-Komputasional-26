"""Uji loader data eksternal Lombok (Zenodo 24384619). Jalankan dari root repo: pytest tests/"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import data_qc as D  # noqa: E402

RAW = ROOT / D.EXT_PATH
pytestmark = pytest.mark.skipif(not RAW.exists(), reason='data Lombok belum ada di data/raw')


@pytest.mark.parametrize('ph', ['mean', 'morning', 'afternoon'])
def test_struktur(ph):
    df = D.build_lombok_qc(RAW, ph)
    assert list(df.columns) == D.EXT_COLS
    assert len(df) == 64
    assert df.groupby('pond').size().to_dict() == {'A11': 16, 'A12': 16, 'A13': 16, 'A14': 16}
    assert (df['session'] == df['pond']).all()
    assert df[D.FEAT].notna().all().all()


def test_qc_dan_label_pagi():
    df = D.build_lombok_qc(RAW, 'morning')
    assert (df['qc_flag'] == 'ok').all()
    assert df['label_std'].value_counts().to_dict() == {'Bad': 47, 'Medium': 17}


def test_ph_rata_rata_default():
    df = D.build_lombok_qc(RAW)
    pagi, sore = D.load_lombok(RAW, 'morning')['ph'], D.load_lombok(RAW, 'afternoon')['ph']
    assert (df['ph'] - (pagi + sore) / 2).abs().max() < 1e-9
    assert df['label_std'].value_counts().to_dict() == {'Bad': 47, 'Medium': 17}


def test_ph_salah():
    with pytest.raises(ValueError):
        D.load_lombok(RAW, ph='siang')
