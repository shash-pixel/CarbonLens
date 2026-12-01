"""Carbon conversion helper preserving backward compatibility."""

from __future__ import annotations

from estimation.carbon_calculator import calculate_operational_carbon


def carbon_gco2e(
    energy_wh: float,
    carbon_intensity_gco2e_per_kwh: float,
) -> float:
    """Convert energy in Wh and carbon intensity in gCO2e/kWh to gCO2e.

    This function delegates to calculate_operational_carbon with PUE=1.0.
    """
    return calculate_operational_carbon(
        energy_wh=energy_wh,
        carbon_intensity_gco2e_per_kwh=carbon_intensity_gco2e_per_kwh,
        pue=1.0,
        energy_includes_pue=True,
    )