import numpy as np
import pytest

from vse.eval.metrics import (
    interval_coverage,
    log_mae,
    revenue_mae,
    spearman,
    top_k_hit,
    top_k_lift,
)


def test_spearman_perfect_and_reverse():
    y = np.arange(20)
    assert spearman(y, y) == pytest.approx(1.0)
    assert spearman(y, -y) == pytest.approx(-1.0)


def test_spearman_constant_is_nan():
    assert np.isnan(spearman(np.arange(10), np.ones(10)))


def test_log_mae_identical_is_zero():
    assert log_mae([0, 10, 1000], [0, 10, 1000]) == pytest.approx(0.0)


def test_top_k_hit_and_lift():
    y = np.arange(100, dtype=float)
    assert top_k_hit(y, y, 0.1) == pytest.approx(1.0)
    assert top_k_hit(y, -y, 0.1) == pytest.approx(0.0)
    assert top_k_lift(y, y, 0.1) > 1.5


def test_interval_coverage():
    y = np.array([1.0, 2.0, 3.0])
    assert interval_coverage(y, [0, 0, 0], [2, 3, 10]) == pytest.approx(1.0)
    assert interval_coverage(y, [0, 0, 0], [0.5, 0.5, 0.5]) == pytest.approx(0.0)


def test_revenue_mae():
    assert revenue_mae([10.0, 20.0], [10.0, 25.0]) == pytest.approx(2.5)
