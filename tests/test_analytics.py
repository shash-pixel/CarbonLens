from datetime import UTC, date, datetime

import pytest

from analytics.analytics_service import (
    cumulative_footprint_data,
    daily_estimated_emissions,
    daily_estimated_energy,
    daily_reference_emissions,
    daily_request_activity,
    filter_history_dataframe,
    history_summary,
    input_vs_output_tokens_data,
    proxy_vs_calibrated_distribution,
    records_to_dataframe,
)
from tracking.usage_tracker import TrackedInference


def make_record(
    request_id: str,
    timestamp: datetime,
    status: str = "success",
    model: str = "gemini-3.5-flash-lite",
    latency_ms: float | None = 100,
    total_tokens: int | None = 12,
    reference_carbon_gco2e: float | None = 0.03,
    estimation_classification: str | None = "reference_benchmark",
    input_tokens: int | None = None,
    output_tokens: int | None = None,
    estimated_energy_wh: float | None = None,
    estimated_carbon_gco2e: float | None = None,
    estimated_water_ml: float | None = None,
    estimation_status: str | None = None,
    estimation_pathway: str | None = None,
) -> TrackedInference:
    return TrackedInference(
        request_id=request_id,
        timestamp=timestamp,
        provider="google",
        model=model,
        status=status,
        latency_ms=latency_ms,
        total_tokens=total_tokens,
        reference_carbon_gco2e=reference_carbon_gco2e,
        estimation_classification=estimation_classification,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        estimated_energy_wh=estimated_energy_wh,
        estimated_carbon_gco2e=estimated_carbon_gco2e,
        estimated_water_ml=estimated_water_ml,
        estimation_status=estimation_status,
        estimation_pathway=estimation_pathway or ("empirical" if estimation_status == "calibrated" else ("research_proxy" if estimation_status == "research_proxy" else "none")),
    )



def test_history_summary_counts_only_available_metadata() -> None:
    records = [
        make_record(
            "request-1",
            datetime(2026, 10, 20, tzinfo=UTC),
        ),
        make_record(
            "request-2",
            datetime(2026, 10, 20, tzinfo=UTC),
            total_tokens=None,
            reference_carbon_gco2e=None,
            estimation_classification="unavailable",
        ),
        make_record(
            "request-3",
            datetime(2026, 10, 20, tzinfo=UTC),
            status="failed",
            latency_ms=None,
            total_tokens=None,
            reference_carbon_gco2e=None,
            estimation_classification="unavailable",
        ),
    ]

    summary = history_summary(records)

    assert summary.total_requests == 3
    assert summary.successful_requests == 2
    assert summary.token_metadata_count == 1
    assert summary.reference_benchmark_count == 1
    assert summary.published_reference_carbon_total_gco2e == 0.03
    assert summary.average_latency_ms == 100


def test_history_summary_aggregates_calibrated_estimates_strictly_non_null() -> None:
    records = [
        make_record(
            "request-1",
            datetime(2026, 10, 20, tzinfo=UTC),
            input_tokens=100,
            output_tokens=50,
            total_tokens=150,
            estimated_energy_wh=0.10,
            estimated_carbon_gco2e=0.04,
            estimated_water_ml=0.10,
            estimation_status="calibrated",
        ),
        make_record(
            "request-2",
            datetime(2026, 10, 21, tzinfo=UTC),
            input_tokens=200,
            output_tokens=100,
            total_tokens=300,
            estimated_energy_wh=0.20,
            estimated_carbon_gco2e=0.08,
            estimated_water_ml=0.20,
            estimation_status="calibrated",
        ),
        make_record(
            "request-3",
            datetime(2026, 10, 22, tzinfo=UTC),
            input_tokens=50,
            output_tokens=25,
            total_tokens=75,
            estimated_energy_wh=None,  # Uncalibrated (must NOT be treated as 0 in averages)
            estimated_carbon_gco2e=None,
            estimated_water_ml=None,
            estimation_status="unavailable",
        ),
    ]

    summary = history_summary(records)

    assert summary.total_requests == 3
    assert summary.successful_requests == 3
    assert summary.total_input_tokens == 350
    assert summary.total_output_tokens == 175
    assert summary.total_tokens_count == 525
    assert summary.calibrated_estimates_count == 2

    # Sum of only calibrated non-nulls: 0.10 + 0.20 = 0.30 Wh
    assert summary.total_estimated_energy_wh == pytest.approx(0.30)
    assert summary.average_estimated_energy_wh == pytest.approx(0.15)  # Average over 2 records, not 3!

    assert summary.total_estimated_carbon_gco2e == pytest.approx(0.12)
    assert summary.average_estimated_carbon_gco2e == pytest.approx(0.06)

    assert summary.total_estimated_water_ml == pytest.approx(0.30)
    assert summary.average_estimated_water_ml == pytest.approx(0.15)


def test_history_filter_supports_dates_and_models() -> None:
    records = [
        make_record(
            "request-1",
            datetime(2026, 10, 20, tzinfo=UTC),
            model="gemini-3.5-flash-lite",
        ),
        make_record(
            "request-2",
            datetime(2026, 10, 22, tzinfo=UTC),
            model="gemini-3.5-flash",
        ),
    ]

    dataframe = records_to_dataframe(records)

    filtered = filter_history_dataframe(
        dataframe,
        start_date=date(2026, 10, 21),
        end_date=date(2026, 10, 22),
        model="gemini-3.5-flash",
    )

    assert len(filtered) == 1
    assert filtered.iloc[0]["model"] == "gemini-3.5-flash"


def test_daily_aggregations_use_actual_records() -> None:
    records = [
        make_record(
            "request-1",
            datetime(2026, 10, 20, 9, tzinfo=UTC),
            estimated_energy_wh=0.05,
            estimated_carbon_gco2e=0.02,
        ),
        make_record(
            "request-2",
            datetime(2026, 10, 20, 10, tzinfo=UTC),
            estimated_energy_wh=0.07,
            estimated_carbon_gco2e=0.03,
        ),
    ]

    dataframe = records_to_dataframe(records)

    activity = daily_request_activity(dataframe)
    emissions = daily_reference_emissions(dataframe)
    est_energy = daily_estimated_energy(dataframe)
    est_carbon = daily_estimated_emissions(dataframe)

    assert activity.iloc[0]["request_count"] == 2
    assert emissions.iloc[0]["reference_carbon_gco2e"] == pytest.approx(0.06)
    assert est_energy.iloc[0]["estimated_energy_wh"] == pytest.approx(0.12)
    assert est_carbon.iloc[0]["estimated_carbon_gco2e"] == pytest.approx(0.05)


def test_analytics_ignore_records_with_invalid_timestamps() -> None:
    dataframe = records_to_dataframe(
        [
            make_record(
                "request-1",
                datetime(2026, 10, 20, 9, tzinfo=UTC),
            )
        ]
    )
    dataframe["timestamp"] = dataframe["timestamp"].astype("object")
    dataframe.loc[1] = dataframe.loc[0]
    dataframe.loc[1, "request_id"] = "request-invalid"
    dataframe.loc[1, "timestamp"] = "not-a-timestamp"

    filtered = filter_history_dataframe(dataframe)
    activity = daily_request_activity(dataframe)
    emissions = daily_reference_emissions(dataframe)

    assert filtered["request_id"].tolist() == ["request-1"]
    assert activity.iloc[0]["request_count"] == 1
    assert emissions.iloc[0]["reference_carbon_gco2e"] == 0.03


def test_history_summary_counts_proxy_estimates() -> None:
    records = [
        make_record(
            "req-cal",
            datetime(2026, 10, 20, tzinfo=UTC),
            estimated_energy_wh=0.20,
            estimation_status="calibrated",
            estimation_pathway="empirical",
        ),
        make_record(
            "req-proxy",
            datetime(2026, 10, 20, tzinfo=UTC),
            estimated_energy_wh=0.03,
            estimation_status="research_proxy",
            estimation_pathway="research_proxy",
        ),
        make_record(
            "req-none",
            datetime(2026, 10, 20, tzinfo=UTC),
            estimated_energy_wh=None,
            estimation_status="unavailable",
            estimation_pathway="none",
        ),
    ]

    summary = history_summary(records)
    assert summary.total_requests == 3
    assert summary.calibrated_estimates_count == 1
    assert summary.proxy_estimates_count == 1
    assert summary.total_estimated_energy_wh == pytest.approx(0.23)


def test_proxy_vs_calibrated_distribution() -> None:
    records = [
        make_record("r1", datetime(2026, 10, 20, tzinfo=UTC), estimation_status="calibrated", estimation_pathway="empirical"),
        make_record("r2", datetime(2026, 10, 20, tzinfo=UTC), estimation_status="research_proxy", estimation_pathway="research_proxy"),
        make_record("r3", datetime(2026, 10, 20, tzinfo=UTC), estimation_status="research_proxy", estimation_pathway="research_proxy"),
        make_record("r4", datetime(2026, 10, 20, tzinfo=UTC), estimation_status="unavailable", estimation_pathway="none"),
    ]

    df = records_to_dataframe(records)
    dist = proxy_vs_calibrated_distribution(df)
    counts = dict(zip(dist["category"], dist["count"]))
    pcts = dict(zip(dist["category"], dist["percentage"]))
    assert counts["Empirical / Calibrated"] == 1
    assert counts["Research-Based Proxy"] == 2
    assert counts["Unavailable"] == 1
    assert pcts["Empirical / Calibrated"] == 25.0
    assert pcts["Research-Based Proxy"] == 50.0
    assert pcts["Unavailable"] == 25.0


