"""Unit tests for operational carbon calculations and boundary handling."""

import pytest

from estimation.carbon_calculator import (
    calculate_carbon_estimate,
    calculate_operational_carbon,
)
from estimation.models import EnergyEstimate, UncertaintyRange


def test_operational_carbon_standard_conversion() -> None:
    # 250 Wh = 0.25 kWh. At 400 gCO2e/kWh and PUE 1.0 => 100 gCO2e
    result = calculate_operational_carbon(
        energy_wh=250.0,
        carbon_intensity_gco2e_per_kwh=400.0,
        pue=1.0,
    )
    assert result == pytest.approx(100.0)


def test_operational_carbon_applies_pue() -> None:
    # 100 Wh = 0.1 kWh. PUE 1.2, intensity 500 => 0.1 * 1.2 * 500 = 60 gCO2e
    result = calculate_operational_carbon(
        energy_wh=100.0,
        carbon_intensity_gco2e_per_kwh=500.0,
        pue=1.2,
    )
    assert result == pytest.approx(60.0)


def test_operational_carbon_does_not_double_count_pue() -> None:
    # When energy_includes_pue=True, effective PUE must be 1.0 even if pue=1.5 is passed
    result = calculate_operational_carbon(
        energy_wh=100.0,
        carbon_intensity_gco2e_per_kwh=500.0,
        pue=1.5,
        energy_includes_pue=True,
    )
    assert result == pytest.approx(50.0)


@pytest.mark.parametrize(
    ("energy", "intensity", "pue"),
    [
        (-1.0, 400.0, 1.1),
        (100.0, -10.0, 1.1),
        (100.0, 400.0, 0.9),
    ],
)
def test_operational_carbon_rejects_invalid_inputs(
    energy: float, intensity: float, pue: float
) -> None:
    with pytest.raises(ValueError):
        calculate_operational_carbon(
            energy_wh=energy,
            carbon_intensity_gco2e_per_kwh=intensity,
            pue=pue,
        )


def test_calculate_carbon_estimate_derives_bounds() -> None:
    energy_est = EnergyEstimate(
        range_wh=UncertaintyRange(low=10.0, central=20.0, high=30.0),
        input_energy_wh=5.0,
        output_energy_wh=15.0,
        overhead_wh=0.0,
        measurement_boundary="Server-level IT equipment",
        methodology="Test model",
    )

    carbon_est = calculate_carbon_estimate(
        energy_estimate=energy_est,
        carbon_intensity_gco2e_per_kwh=500.0,
        pue=1.1,
    )

    # 10 Wh * 1.1 * 0.5 = 5.5 gCO2e
    assert carbon_est.range_gco2e.low == pytest.approx(5.5)
    # 20 Wh * 1.1 * 0.5 = 11.0 gCO2e
    assert carbon_est.central_gco2e == pytest.approx(11.0)
    # 30 Wh * 1.1 * 0.5 = 16.5 gCO2e
    assert carbon_est.range_gco2e.high == pytest.approx(16.5)
    assert carbon_est.pue_applied == 1.1
