"""Unit tests for the hybrid environmental estimation engine."""

import pytest

from estimation.environmental_estimator import EnvironmentalEstimator
from estimation.models import EstimationPathway, EstimationStatus


def test_estimator_computes_phase_aware_energy_for_calibrated_model() -> None:
    estimator = EnvironmentalEstimator()

    # PATH A: Empirical hardware calibration: meta-llama/Llama-3-8B-Instruct
    result = estimator.estimate(
        model_id="meta-llama/Llama-3-8B-Instruct",
        input_tokens=1000,
        output_tokens=500,
        latency_ms=1200.0,
    )

    assert result.status == EstimationStatus.CALIBRATED
    assert result.pathway == EstimationPathway.EMPIRICAL
    assert result.is_calibrated is True
    assert result.is_proxy is False
    assert result.energy is not None
    assert result.carbon is not None
    assert result.water is not None

    # Verify bounds ordering
    assert result.energy.range_wh.low <= result.energy.central_wh <= result.energy.range_wh.high
    assert result.carbon.range_gco2e.low <= result.carbon.central_gco2e <= result.carbon.range_gco2e.high
    assert result.water.range_ml.low <= result.water.central_ml <= result.water.range_ml.high

    # Verify breakdown fields
    assert result.input_tokens == 1000
    assert result.output_tokens == 500
    assert result.input_coeff_wh is not None
    assert result.output_coeff_wh is not None


def test_estimator_computes_dynamic_proxy_for_gemini_api_requests() -> None:
    estimator = EnvironmentalEstimator()

    # PATH B: Research-based proxy: gemini-3.5-flash-lite
    result = estimator.estimate(
        model_id="gemini-3.5-flash-lite",
        input_tokens=200,
        output_tokens=100,
        latency_ms=650.0,
    )

    assert result.status == EstimationStatus.RESEARCH_PROXY
    assert result.pathway == EstimationPathway.RESEARCH_PROXY
    assert result.is_proxy is True
    assert result.is_calibrated is False
    assert result.energy is not None
    assert result.carbon is not None
    assert result.water is not None

    # Energy must be dynamically non-zero and bounded
    assert result.energy.central_wh > 0
    assert result.energy.range_wh.low < result.energy.central_wh < result.energy.range_wh.high
    assert "proxy" in result.explanation.lower()
    assert "not directly measured by google" in result.explanation.lower()


def test_estimator_returns_unavailable_for_unregistered_model() -> None:
    estimator = EnvironmentalEstimator()

    # PATH C: Unregistered model with no empirical or proxy profile
    result = estimator.estimate(
        model_id="nonexistent-model-xyz",
        input_tokens=100,
        output_tokens=50,
    )

    assert result.status == EstimationStatus.UNAVAILABLE
    assert result.pathway == EstimationPathway.NONE
    assert result.energy is None
    assert result.carbon is None
    assert result.water is None


def test_estimator_handles_missing_token_counts() -> None:
    estimator = EnvironmentalEstimator()

    result = estimator.estimate(
        model_id="gemini-3.5-flash-lite",
        input_tokens=None,
        output_tokens=None,
    )

    assert result.status == EstimationStatus.UNAVAILABLE
    assert result.pathway == EstimationPathway.NONE
    assert result.energy is None


@pytest.mark.parametrize(
    ("in_tok", "out_tok"),
    [
        (-1, 50),
        (50, -5),
    ],
)
def test_estimator_rejects_negative_token_counts(in_tok: int, out_tok: int) -> None:
    estimator = EnvironmentalEstimator()

    with pytest.raises(ValueError):
        estimator.estimate(
            model_id="gemini-3.5-flash-lite",
            input_tokens=in_tok,
            output_tokens=out_tok,
        )


def test_estimator_returns_partial_status_if_factors_zero() -> None:
    estimator = EnvironmentalEstimator()

    result = estimator.estimate(
        model_id="gemini-3.5-flash-lite",
        input_tokens=200,
        output_tokens=100,
        carbon_intensity_override=0.0,
        wue_override=0.0,
    )

    # Energy is calculable, but carbon and water factors are disabled
    assert result.energy is not None
    assert result.carbon is None
    assert result.water is None
    assert result.status == EstimationStatus.PARTIAL
    assert result.pathway == EstimationPathway.RESEARCH_PROXY
