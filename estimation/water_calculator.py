"""Consumptive cooling and thermoelectric water usage calculations."""

from __future__ import annotations

from estimation.models import EnergyEstimate, UncertaintyRange, WaterEstimate


def calculate_water_consumption_ml(
    energy_wh: float,
    wue_l_per_kwh: float,
) -> float:
    """Calculate consumptive water usage in millilitres.

    Formula:
        Water (mL) = (Energy (Wh) / 1000) * WUE (L/kWh) * 1000
                   = Energy (Wh) * WUE (L/kWh)

    Args:
        energy_wh: Electrical energy consumed in Watt-hours (non-negative).
        wue_l_per_kwh: Water Usage Effectiveness in litres evaporated per kWh (non-negative).

    Raises:
        ValueError: If energy or WUE are negative.
    """
    if energy_wh < 0:
        raise ValueError("Energy must be non-negative.")
    if wue_l_per_kwh < 0:
        raise ValueError("Water Usage Effectiveness must be non-negative.")

    energy_kwh = energy_wh / 1000.0
    water_litres = energy_kwh * wue_l_per_kwh
    return water_litres * 1000.0


def calculate_water_estimate(
    energy_estimate: EnergyEstimate,
    wue_l_per_kwh: float | None = 1.08,
    wue_source: str = "US Data Center Consumptive Water Average (Shehabi et al., 2016)",
) -> WaterEstimate | None:
    """Derive bounded consumptive water estimate from an energy estimate."""
    if wue_l_per_kwh is None or wue_l_per_kwh <= 0:
        return None

    low_ml = calculate_water_consumption_ml(
        energy_wh=energy_estimate.range_wh.low,
        wue_l_per_kwh=wue_l_per_kwh,
    )
    central_ml = calculate_water_consumption_ml(
        energy_wh=energy_estimate.range_wh.central,
        wue_l_per_kwh=wue_l_per_kwh,
    )
    high_ml = calculate_water_consumption_ml(
        energy_wh=energy_estimate.range_wh.high,
        wue_l_per_kwh=wue_l_per_kwh,
    )

    return WaterEstimate(
        range_ml=UncertaintyRange(low=low_ml, central=central_ml, high=high_ml),
        wue_l_per_kwh=wue_l_per_kwh,
        wue_source=wue_source,
        water_type="consumptive_cooling",
    )
