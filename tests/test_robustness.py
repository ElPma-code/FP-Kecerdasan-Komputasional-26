import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import data_qc, robustness  # noqa: E402


@pytest.mark.parametrize(
    ("feature", "value", "expected"),
    [
        ("do", 5, "Good"),
        ("ph", 8.5, "Good"),
        ("ph", 8.8, "Medium"),
        ("ph", 9.5, "Bad"),
        ("temp", 32, "Good"),
        ("temp", 33, "Medium"),
        ("temp", 35, "Bad"),
        ("sal", 30, "Good"),
        ("sal", 35, "Medium"),
        ("sal", 40, "Bad"),
    ],
)
def test_class_from_thresholds_matches_official_boundary_labels(feature, value, expected):
    features = pd.DataFrame(
        [[6.0, 7.5, 30.0, 20.0]],
        columns=robustness.FEAT,
    )
    features.loc[0, feature] = value

    actual = robustness.class_from_thresholds(features)

    assert actual.tolist() == [expected]
    assert actual.tolist() == data_qc.label_standard(features).tolist()
