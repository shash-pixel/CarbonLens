"""Create normalized records from Gemini and LLM request outcomes."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from estimation.environmental_estimator import ENVIRONMENTAL_ESTIMATOR, EnvironmentalEstimator
from estimation.methodology import GOOGLE_GEMINI_APPS_REFERENCE
from integrations.base import ProviderResult


@dataclass(frozen=True)
class TrackedInference:
    """One CarbonLens request outcome.

    response_text is session-only content and must not be persisted by default.
    """

    request_id: str
    timestamp: datetime
    provider: str
    model: str
    status: str
    latency_ms: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    provider_request_id: str | None = None
    reference_energy_wh: float | None = None
    reference_carbon_gco2e: float | None = None
    reference_water_ml: float | None = None
    estimation_method: str | None = None
    estimation_classification: str | None = None
    estimation_note: str | None = None
    error_category: str | None = None
    error_message: str | None = None
    response_text: str | None = None

    # Research-backed estimation fields
    estimated_energy_wh: float | None = None
    energy_lower_bound_wh: float | None = None
    energy_upper_bound_wh: float | None = None
    estimated_carbon_gco2e: float | None = None
    carbon_lower_bound_gco2e: float | None = None
    carbon_upper_bound_gco2e: float | None = None
    estimated_water_ml: float | None = None
    water_lower_bound_ml: float | None = None
    water_upper_bound_ml: float | None = None
    estimation_status: str | None = None
    estimation_pathway: str | None = None
    calibration_id: str | None = None
    research_source: str | None = None
    carbon_intensity_source: str | None = None
    water_source: str | None = None
    methodology_version: str | None = None


def build_success_record(
    provider_result: ProviderResult,
    latency_ms: float,
    estimator: EnvironmentalEstimator | None = None,
) -> TrackedInference:
    """Create a successful tracked request with unscaled published references and hybrid estimation."""
    reference = GOOGLE_GEMINI_APPS_REFERENCE
    est = estimator or ENVIRONMENTAL_ESTIMATOR

    # Run hybrid environmental estimation decision engine
    estimation_res = est.estimate(
        model_id=provider_result.model,
        input_tokens=provider_result.input_tokens,
        output_tokens=provider_result.output_tokens,
        total_tokens=provider_result.total_tokens,
        latency_ms=latency_ms,
    )

    estimated_energy = None
    energy_low = None
    energy_high = None
    if estimation_res.energy is not None:
        estimated_energy = estimation_res.energy.central_wh
        energy_low = estimation_res.energy.range_wh.low
        energy_high = estimation_res.energy.range_wh.high

    estimated_carbon = None
    carbon_low = None
    carbon_high = None
    carbon_source = None
    if estimation_res.carbon is not None:
        estimated_carbon = estimation_res.carbon.central_gco2e
        carbon_low = estimation_res.carbon.range_gco2e.low
        carbon_high = estimation_res.carbon.range_gco2e.high
        carbon_source = estimation_res.carbon.intensity_source

    estimated_water = None
    water_low = None
    water_high = None
    water_source = None
    if estimation_res.water is not None:
        estimated_water = estimation_res.water.central_ml
        water_low = estimation_res.water.range_ml.low
        water_high = estimation_res.water.range_ml.high
        water_source = estimation_res.water.wue_source

    return TrackedInference(
        request_id=str(uuid4()),
        timestamp=datetime.now(UTC),
        provider=provider_result.provider,
        model=provider_result.model,
        status="success",
        latency_ms=latency_ms,
        input_tokens=provider_result.input_tokens,
        output_tokens=provider_result.output_tokens,
        total_tokens=provider_result.total_tokens,
        provider_request_id=provider_result.provider_request_id,
        reference_energy_wh=reference.energy_wh,
        reference_carbon_gco2e=reference.carbon_gco2e,
        reference_water_ml=reference.water_ml,
        estimation_method=reference.method_name,
        estimation_classification="reference_benchmark",
        estimation_note=estimation_res.explanation or reference.explanation,
        response_text=provider_result.response_text,
        estimated_energy_wh=estimated_energy,
        energy_lower_bound_wh=energy_low,
        energy_upper_bound_wh=energy_high,
        estimated_carbon_gco2e=estimated_carbon,
        carbon_lower_bound_gco2e=carbon_low,
        carbon_upper_bound_gco2e=carbon_high,
        estimated_water_ml=estimated_water,
        water_lower_bound_ml=water_low,
        water_upper_bound_ml=water_high,
        estimation_status=estimation_res.status.value,
        estimation_pathway=estimation_res.pathway.value,
        calibration_id=estimation_res.calibration_id,
        research_source=estimation_res.research_source,
        carbon_intensity_source=carbon_source,
        water_source=water_source,
        methodology_version="2.0-hybrid",
    )


def build_failed_record(
    provider: str,
    model: str,
    error_category: str,
    error_message: str,
) -> TrackedInference:
    """Create a record for a failed request without fabricated reference values."""
    return TrackedInference(
        request_id=str(uuid4()),
        timestamp=datetime.now(UTC),
        provider=provider,
        model=model,
        status="failed",
        error_category=error_category,
        error_message=error_message,
        estimation_method="unavailable",
        estimation_classification="unavailable",
        estimation_note="No environmental reference is stored for a failed request.",
        estimation_status="unavailable",
        estimation_pathway="none",
        methodology_version="2.0-hybrid",
    )