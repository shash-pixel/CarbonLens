"""Operational greenhouse gas emissions calculation with PUE and grid intensity handling."""

from __future__ import annotations

from estimation.models import CarbonEstimate, EnergyEstimate, UncertaintyRange


def calculate_operational_carbon(
    energy_wh: float,
    carbon_intensity_gco2e_per_kwh: float,
    pue: float = 1.0,
    intensity_source: str = "Unspecified",
    energy_includes_pue: bool = False,
) -> float:
    """Calculate operational carbon emissions in grams CO2-equivalent.

    Formula:
        Carbon (g CO2e) = (Energy (Wh) / 1000) * Effective_PUE * Carbon_Intensity (g CO2e/kWh)

    Args:
        energy_wh: Electrical energy in Watt-hours (non-negative).
        carbon_intensity_gco2e_per_kwh: Grid carbon intensity (non-negative).
        pue: Power Usage Effectiveness (>= 1.0).
        intensity_source: Documented source for the carbon intensity factor.
        energy_includes_pue: If True, energy already accounts for facility overhead;
            PUE is set to 1.0 to prevent double-counting.

    Raises:
        ValueError: If energy, carbon intensity, or PUE are negative or out of bounds.
    """
    if energy_wh < 0:
        raise ValueError("Energy consumption must be non-negative.")
    if carbon_intensity_gco2e_per_kwh < 0:
        raise ValueError("Carbon intensity must be non-negative.")
    if pue < 1.0:
        raise ValueError(f"PUE cannot be less than 1.0 (got {pue}).")

    effective_pue = 1.0 if energy_includes_pue else pue
    energy_kwh = energy_wh / 1000.0

    return energy_kwh * effective_pue * carbon_intensity_gco2e_per_kwh


def calculate_carbon_estimate(
    energy_estimate: EnergyEstimate,
    carbon_intensity_gco2e_per_kwh: float,
    pue: float = 1.10,
    intensity_source: str = "IEA Global Average Electricity Carbon Intensity (2023)",
) -> CarbonEstimate:
    """Derive bounded operational carbon estimate from an energy estimate."""
    energy_includes_pue = (
        "datacenter_pue_included" in energy_estimate.measurement_boundary.lower()
        or "full serving system" in energy_estimate.measurement_boundary.lower()
    )

    effective_pue = 1.0 if energy_includes_pue else pue

    low_g = calculate_operational_carbon(
        energy_wh=energy_estimate.range_wh.low,
        carbon_intensity_gco2e_per_kwh=carbon_intensity_gco2e_per_kwh,
        pue=effective_pue,
        intensity_source=intensity_source,
        energy_includes_pue=energy_includes_pue,
    )
    central_g = calculate_operational_carbon(
        energy_wh=energy_estimate.range_wh.central,
        carbon_intensity_gco2e_per_kwh=carbon_intensity_gco2e_per_kwh,
        pue=effective_pue,
        intensity_source=intensity_source,
        energy_includes_pue=energy_includes_pue,
    )
    high_g = calculate_operational_carbon(
        energy_wh=energy_estimate.range_wh.high,
        carbon_intensity_gco2e_per_kwh=carbon_intensity_gco2e_per_kwh,
        pue=effective_pue,
        intensity_source=intensity_source,
        energy_includes_pue=energy_includes_pue,
    )

    return CarbonEstimate(
        range_gco2e=UncertaintyRange(low=low_g, central=central_g, high=high_g),
        carbon_intensity_gco2e_per_kwh=carbon_intensity_gco2e_per_kwh,
        intensity_source=intensity_source,
        pue_applied=effective_pue,
        scope="operational_scope_2",
    )
