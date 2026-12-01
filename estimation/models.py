"""Structured domain models for environmental estimation and benchmark comparisons."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EstimationPathway(str, Enum):
    """Estimation methodology pathway representing empirical vs proxy approaches."""

    EMPIRICAL = "empirical"
    RESEARCH_PROXY = "research_proxy"
    NONE = "none"


class EstimationStatus(str, Enum):
    """Categorical estimation states reflecting scientific observability."""

    CALIBRATED = "calibrated"
    RESEARCH_PROXY = "research_proxy"
    PARTIAL = "partial"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class UncertaintyRange:
    """Bounded estimate capturing parametric and measurement uncertainty."""

    low: float
    central: float
    high: float

    def __post_init__(self) -> None:
        if self.low < 0 or self.central < 0 or self.high < 0:
            raise ValueError("Uncertainty range values must be non-negative.")
        if self.low > self.central or self.central > self.high:
            raise ValueError(
                f"Invalid range ordering: low ({self.low}) <= central ({self.central}) <= high ({self.high})"
            )


@dataclass(frozen=True)
class EnergyEstimate:
    """Estimated electrical energy consumption of an LLM inference request."""

    range_wh: UncertaintyRange
    input_energy_wh: float
    output_energy_wh: float
    overhead_wh: float
    measurement_boundary: str
    methodology: str

    @property
    def central_wh(self) -> float:
        return self.range_wh.central


@dataclass(frozen=True)
class CarbonEstimate:
    """Estimated operational greenhouse gas emissions in CO2-equivalent."""

    range_gco2e: UncertaintyRange
    carbon_intensity_gco2e_per_kwh: float
    intensity_source: str
    pue_applied: float
    scope: str = "operational_scope_2"

    @property
    def central_gco2e(self) -> float:
        return self.range_gco2e.central


@dataclass(frozen=True)
class WaterEstimate:
    """Estimated consumptive on-site and off-site cooling water usage."""

    range_ml: UncertaintyRange
    wue_l_per_kwh: float
    wue_source: str
    water_type: str = "consumptive_cooling"

    @property
    def central_ml(self) -> float:
        return self.range_ml.central


@dataclass(frozen=True)
class EnvironmentalEstimationResult:
    """Complete environmental assessment result for an inference request."""

    status: EstimationStatus
    model_id: str
    pathway: EstimationPathway = EstimationPathway.NONE
    energy: EnergyEstimate | None = None
    carbon: CarbonEstimate | None = None
    water: WaterEstimate | None = None
    calibration_id: str | None = None
    hardware_config: str | None = None
    research_source: str = ""
    explanation: str = ""
    limitations: str = ""

    # Mathematical audit breakdown fields
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    input_coeff_wh: float | None = None
    output_coeff_wh: float | None = None
    fixed_overhead_wh: float | None = None
    carbon_intensity_used: float | None = None
    wue_used: float | None = None

    @property
    def is_calibrated(self) -> bool:
        return self.status == EstimationStatus.CALIBRATED or self.pathway == EstimationPathway.EMPIRICAL

    @property
    def is_proxy(self) -> bool:
        return (
            self.status == EstimationStatus.RESEARCH_PROXY
            or self.pathway == EstimationPathway.RESEARCH_PROXY
        )

    @property
    def is_available(self) -> bool:
        return self.status in (
            EstimationStatus.CALIBRATED,
            EstimationStatus.RESEARCH_PROXY,
            EstimationStatus.PARTIAL,
        )

    @property
    def has_energy(self) -> bool:
        return self.energy is not None

    @property
    def has_carbon(self) -> bool:
        return self.carbon is not None

    @property
    def has_water(self) -> bool:
        return self.water is not None


@dataclass(frozen=True)
class BenchmarkComparisonResult:
    """Contextual comparison between an estimated request and a published benchmark."""

    metric_name: str
    estimated_value: float
    reference_value: float
    unit: str
    relative_difference_pct: float
    is_compatible: bool
    explanation: str
    boundary_warning: str | None = None
