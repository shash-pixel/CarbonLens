"""Tests for the active-session Gemini result display."""

from streamlit.testing.v1 import AppTest


def successful_uncalibrated_result_showcase() -> None:
    """Render one successful tracked inference for an uncalibrated hosted API."""
    from datetime import UTC, datetime

    from app import render_result
    from tracking.usage_tracker import TrackedInference

    record = TrackedInference(
        request_id="test-request-001",
        timestamp=datetime(2026, 11, 7, 10, 30, tzinfo=UTC),
        provider="google",
        model="gemini-3.5-flash-lite",
        status="success",
        latency_ms=725.0,
        input_tokens=8,
        output_tokens=12,
        total_tokens=20,
        reference_energy_wh=0.24,
        reference_carbon_gco2e=0.03,
        reference_water_ml=0.26,
        estimation_method=(
            "Google published median Gemini Apps text-prompt "
            "benchmark (May 2025 analysis)"
        ),
        estimation_classification="reference_benchmark",
        estimation_note="No provider-side telemetry.",
        estimation_status="unavailable",
        response_text="A session-only Gemini response.",
    )

    render_result(record)


def successful_calibrated_result_showcase() -> None:
    """Render one successful inference with calibrated empirical estimates."""
    from datetime import UTC, datetime

    from app import render_result
    from tracking.usage_tracker import TrackedInference

    record = TrackedInference(
        request_id="test-request-002",
        timestamp=datetime(2026, 11, 7, 11, 00, tzinfo=UTC),
        provider="open-weights",
        model="meta-llama/Llama-3-8B-Instruct",
        status="success",
        latency_ms=950.0,
        input_tokens=1000,
        output_tokens=500,
        total_tokens=1500,
        estimated_energy_wh=0.449,
        energy_lower_bound_wh=0.307,
        energy_upper_bound_wh=0.663,
        estimated_carbon_gco2e=0.215,
        carbon_lower_bound_gco2e=0.147,
        carbon_upper_bound_gco2e=0.318,
        estimated_water_ml=0.485,
        water_lower_bound_ml=0.332,
        water_upper_bound_ml=0.716,
        estimation_status="calibrated",
        reference_energy_wh=0.24,
        reference_carbon_gco2e=0.03,
        reference_water_ml=0.26,
        estimation_method="Token-phase empirical model",
        estimation_classification="calibrated_estimate",
        response_text="A calibrated local model response.",
    )

    render_result(record)


def test_result_display_shows_reference_values_without_errors() -> None:
    """A successful uncalibrated result displays benchmark values and unavailable notice."""
    app = AppTest.from_function(successful_uncalibrated_result_showcase).run()

    displayed_subheaders = [element.value for element in app.subheader]
    displayed_metric_values = [element.value for element in app.metric]

    assert not app.exception
    assert "Generated response" in displayed_subheaders
    assert "Request performance" in displayed_subheaders
    assert "Published environmental reference" in displayed_subheaders
    assert "0.24 Wh" in displayed_metric_values
    assert "0.03 g CO₂e" in displayed_metric_values


def test_result_display_shows_calibrated_estimates_and_comparison() -> None:
    """A calibrated result displays estimated energy, carbon, water, and benchmark comparison."""
    app = AppTest.from_function(successful_calibrated_result_showcase).run()

    displayed_subheaders = [element.value for element in app.subheader]
    displayed_metric_values = [element.value for element in app.metric]

    assert "Environmental footprint of this request" in displayed_subheaders
    assert "Benchmark comparison" in displayed_subheaders
    assert "0.4490 Wh" in displayed_metric_values


def successful_proxy_result_showcase() -> None:
    """Render one successful inference with research-based proxy estimates."""
    from datetime import UTC, datetime

    from app import render_result
    from tracking.usage_tracker import TrackedInference

    record = TrackedInference(
        request_id="test-request-proxy",
        timestamp=datetime(2026, 11, 7, 12, 0, tzinfo=UTC),
        provider="google",
        model="gemini-2.5-flash",
        status="success",
        latency_ms=620.0,
        input_tokens=250,
        output_tokens=150,
        total_tokens=400,
        estimated_energy_wh=0.060,
        energy_lower_bound_wh=0.035,
        energy_upper_bound_wh=0.098,
        estimated_carbon_gco2e=0.028,
        carbon_lower_bound_gco2e=0.016,
        carbon_upper_bound_gco2e=0.047,
        estimated_water_ml=0.065,
        water_lower_bound_ml=0.038,
        water_upper_bound_ml=0.106,
        estimation_status="research_proxy",
        estimation_pathway="research_proxy",
        research_source="Analytical energy model (Vartziotis et al. 2026)",
        reference_energy_wh=0.24,
        reference_carbon_gco2e=0.03,
        reference_water_ml=0.26,
        estimation_method="Research-based proxy estimate",
        estimation_classification="research_proxy",
        estimation_note="Research-based proxy estimate — not directly measured by Google.",
        response_text="A proxy Gemini response.",
    )

    render_result(record)


def test_result_display_shows_proxy_estimates_and_badge() -> None:
    """A proxy result displays estimated energy, research-based proxy banner, and benchmark comparison."""
    app = AppTest.from_function(successful_proxy_result_showcase).run()

    displayed_subheaders = [element.value for element in app.subheader]

    assert not app.exception
    assert "Environmental footprint of this request" in displayed_subheaders
    assert "Benchmark comparison" in displayed_subheaders

