"""Unit tests for consumptive water calculations."""

import pytest

from estimation.models import EnergyEstimate, UncertaintyRange
from estimation.water_calculator import (
    calculate_water_consumption_ml,
    calculate_water_estimate,
)


def test_water_consumption_standard_conversion() -> None:
    # 500 Wh = 0.5 kWh. At 1.2 L/kWh => 0.6 Litres = 600 mL
    result = calculate_water_consumption_ml(
        energy_wh=500.0,
        wue_l_per_kwh=1.2,
    )
    assert result == pytest.approx(600.0)


@pytest.mark.parametrize(
    ("energy", "wue"),
    [
        (-1.0, 1.0),
        (10.0, -0.5),
    ],
)
def test_water_consumption_rejects_negative_inputs(energy: float, wue: float) -> None:
    with pytest.raises(ValueError):
        calculate_water_consumption_ml(energy_wh=energy, wue_l_per_kwh=wue)


def test_calculate_water_estimate_derives_bounds() -> None:
    energy_est = EnergyEstimate(
        range_wh=UncertaintyRange(low=10.0, central=20.0, high=30.0),
        input_energy_wh=5.0,
        output_energy_wh=15.0,
        overhead_wh=0.0,
        measurement_boundary="Server-level IT equipment",
        methodology="Test model",
    )

    water_est = calculate_water_estimate(
        energy_estimate=energy_est,
        wue_l_per_kwh=1.5,
    )

    assert water_est is not None
    assert water_est.range_ml.low == pytest.approx(15.0)
    assert water_est.central_ml == pytest.approx(30.0)
    assert water_est.range_ml.high == pytest.approx(45.0)


def test_calculate_water_estimate_returns_none_if_wue_missing() -> None:
    energy_est = EnergyEstimate(
        range_wh=UncertaintyRange(low=10.0, central=20.0, high=30.0),
        input_energy_wh=5.0,
        output_energy_wh=15.0,
        overhead_wh=0.0,
        measurement_boundary="Server-level IT equipment",
        methodology="Test model",
    )

    assert calculate_water_estimate(energy_est, wue_l_per_kwh=None) is None
    assert calculate_water_estimate(energy_est, wue_l_per_kwh=0.0) is None
