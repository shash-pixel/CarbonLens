"""Unit tests for centralized research benchmarks and comparison engine."""

import pytest

from estimation.benchmark_manager import BenchmarkManager


def test_google_benchmark_has_accurate_values() -> None:
    bm = BenchmarkManager()
    ref = bm.get_benchmark("google_gemini_apps_may_2025")

    assert ref.energy_wh == 0.24
    assert ref.carbon_gco2e == 0.03
    assert ref.water_ml == 0.26
    assert "Elsworth" in ref.author or "Google" in ref.organization
    assert "2508.15734" in ref.citation


def test_compare_energy_calculates_percentage_difference() -> None:
    bm = BenchmarkManager()
    # 0.48 Wh vs 0.24 Wh => +100%
    comp = bm.compare_energy(estimated_wh=0.48)

    assert comp.metric_name == "Electrical Energy"
    assert comp.reference_value == 0.24
    assert comp.estimated_value == 0.48
    assert comp.relative_difference_pct == pytest.approx(100.0)
    assert "+100.0%" in comp.explanation
    assert comp.boundary_warning is not None  # Warns about boundary difference


def test_compare_carbon_calculates_percentage_difference() -> None:
    bm = BenchmarkManager()
    # 0.015 g vs 0.03 g => -50%
    comp = bm.compare_carbon(estimated_gco2e=0.015)

    assert comp.relative_difference_pct == pytest.approx(-50.0)
    assert "-50.0%" in comp.explanation


def test_compare_water_calculates_percentage_difference() -> None:
    bm = BenchmarkManager()
    # 0.52 mL vs 0.26 mL => +100%
    comp = bm.compare_water(estimated_ml=0.52)

    assert comp.relative_difference_pct == pytest.approx(100.0)


def test_unknown_benchmark_raises_keyerror() -> None:
    bm = BenchmarkManager()
    with pytest.raises(KeyError):
        bm.get_benchmark("nonexistent_benchmark_id")
