"""Unit tests for PöpöMeter, early-warning alerts, and weather context analytics."""

from __future__ import annotations

import pytest

from src.analytics.early_warning import (
    build_clinical_alert_messages,
    build_wastewater_alert_messages,
)
from src.analytics.popometer import (
    classify_tier,
    compute_popometer_score,
    empirical_percentile_score,
)
from src.analytics.weather_context import (
    classify_weather_context,
    compute_absolute_humidity_g_m3,
)


@pytest.mark.parametrize(
    ("score", "expected_key"),
    [
        (0, "all_clear"),
        (25, "all_clear"),
        (26, "sniffle_watch"),
        (50, "sniffle_watch"),
        (51, "tea_wool_socks"),
        (75, "tea_wool_socks"),
        (76, "peak_wave"),
        (100, "peak_wave"),
    ],
)
def test_classify_tier_boundaries(score: int, expected_key: str) -> None:
    assert classify_tier(score).key == expected_key


def test_compute_popometer_score_with_and_without_wastewater() -> None:
    score_ww, tier_ww, has_ww = compute_popometer_score(
        clinical_score=40.0,
        momentum_score=60.0,
        wastewater_score=80.0,
    )
    # 0.45*80 + 0.35*40 + 0.20*60 = 36 + 14 + 12 = 62
    assert score_ww == 62
    assert tier_ww.key == "tea_wool_socks"
    assert has_ww is True

    score_fb, tier_fb, has_fb = compute_popometer_score(
        clinical_score=40.0,
        momentum_score=60.0,
        wastewater_score=None,
    )
    # 0.65*40 + 0.35*60 = 26 + 21 = 47
    assert score_fb == 47
    assert tier_fb.key == "sniffle_watch"
    assert has_fb is False


def test_compute_popometer_clamps_extremes() -> None:
    low, _, _ = compute_popometer_score(-50.0, -10.0, -5.0)
    high, _, _ = compute_popometer_score(150.0, 200.0, 180.0)
    assert low == 0
    assert high == 100


def test_empirical_percentile_score() -> None:
    history = [100.0, 500.0, 1000.0, 5000.0]
    assert empirical_percentile_score(0.0, history) == 0.0
    assert empirical_percentile_score(500.0, []) == 0.0
    assert empirical_percentile_score(500.0, history) == 50.0
    assert empirical_percentile_score(5000.0, history) == 100.0
    assert empirical_percentile_score(9999.0, history) == 100.0


def test_weather_absolute_humidity_and_badges() -> None:
    ah_cold = compute_absolute_humidity_g_m3(temp_c=-5.0, rh_pct=85.0)
    assert 2.5 <= ah_cold <= 3.5

    cold_dry = classify_weather_context(-5.0, 85.0)
    assert cold_dry["condition_key"] == "cold_dry"
    assert "Cold, dry air" in cold_dry["badge_en"]
    assert "Kylmä ja kuiva" in cold_dry["badge_fi"]

    chilly = classify_weather_context(3.0, 80.0)
    assert chilly["condition_key"] == "chilly"

    mild = classify_weather_context(14.0, 65.0)
    assert mild["condition_key"] == "mild"


def test_bilingual_alert_messages() -> None:
    en, fi = build_wastewater_alert_messages("Uusimaa", "Uusimaa", "influenza_a", 45.2)
    assert "+45%" in en
    assert "Influenza A" in en
    assert "+45%" in fi
    assert "Influenssa A" in fi

    cen, cfi = build_clinical_alert_messages("Helsinki", "Helsinki", "rsv", 60.0, 22)
    assert "22 cases" in cen
    assert "22 tapausta" in cfi
