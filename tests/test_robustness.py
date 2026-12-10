import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import robustness as rb  # noqa: E402
from data_qc import label_standard  # noqa: E402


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
    features = pd.DataFrame([[6.0, 7.5, 30.0, 20.0]], columns=rb.FEAT)
    features.loc[0, feature] = value

    actual = rb.class_from_thresholds(features)

    assert actual.tolist() == [expected]
    assert actual.tolist() == label_standard(features).tolist()


def test_class_from_index_preserves_missing_fis_outputs():
    actual = rb.class_from_index([10.0, np.nan, 80.0])
    assert actual.tolist() == ["Very Bad", "NoOutput", "Good"]


def test_flip_rate_index_delta_uses_only_pairs_with_finite_outputs():
    result = rb.flip_rate(
        ["Bad", "NoOutput"],
        np.array([["Medium", "NoOutput"], ["Bad", "Good"]], dtype=object),
        index_base=[37.5, np.nan],
        index_pert=[[62.5, np.nan], [37.5, 80.0]],
    )
    assert result["flip_rate"] == 0.5
    assert result["index_pair_coverage"] == 0.5
    assert result["mean_abs_delta_index"] == 12.5
    assert result["pct_spike_ge20"] == 0.5
    assert np.isnan(result["per_record_mean_abs_delta"][1])


def test_session_bootstrap_ci_is_reproducible_and_weights_valid_pairs():
    values = [0.0, 0.5, 0.25, 1.0]
    sessions = ["a", "a", "b", "b"]
    weights = [1.0, 0.5, 1.0, 0.0]
    first = rb.session_bootstrap_ci(values, sessions, weights=weights, n_boot=200, seed=7)
    second = rb.session_bootstrap_ci(values, sessions, weights=weights, n_boot=200, seed=7)
    assert first == second
    assert 0.0 <= first[0] <= first[1] <= 1.0
