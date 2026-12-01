"""History aggregation and filtering helpers for CarbonLens."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd

from tracking.usage_tracker import TrackedInference

DATAFRAME_COLUMNS = [
    "request_id",
    "timestamp",
    "provider",
    "model",
    "status",
    "latency_ms",
    "input_tokens",
    "output_tokens",
    "total_tokens",
    "reference_energy_wh",
    "reference_carbon_gco2e",
    "reference_water_ml",
    "estimated_energy_wh",
    "energy_lower_bound_wh",
    "energy_upper_bound_wh",
    "estimated_carbon_gco2e",
    "carbon_lower_bound_gco2e",
    "carbon_upper_bound_gco2e",
    "estimated_water_ml",
    "water_lower_bound_ml",
    "water_upper_bound_ml",
    "estimation_status",
    "estimation_pathway",
    "calibration_id",
    "research_source",
    "carbon_intensity_source",
    "water_source",
    "methodology_version",
    "estimation_method",
    "estimation_classification",
    "error_category",
]


@dataclass(frozen=True)
class HistorySummary:
    """Truthful dashboard summary derived from persisted records."""

    total_requests: int
    successful_requests: int
    token_metadata_count: int
    reference_benchmark_count: int
    published_reference_carbon_total_gco2e: float | None
    average_latency_ms: float | None

    # Upgraded hybrid research-backed analytical aggregations
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_tokens_count: int = 0
    calibrated_estimates_count: int = 0
    proxy_estimates_count: int = 0
    total_estimated_energy_wh: float | None = None
    total_estimated_carbon_gco2e: float | None = None
    total_estimated_water_ml: float | None = None
    average_estimated_energy_wh: float | None = None
    average_estimated_carbon_gco2e: float | None = None
    average_estimated_water_ml: float | None = None


def history_summary(records: list[TrackedInference]) -> HistorySummary:
    """Calculate summary metrics without replacing missing data with zero."""
    successful_records = [
        record for record in records if record.status == "success"
    ]

    token_metadata_records = [
        record
        for record in successful_records
        if (
            record.input_tokens is not None
            or record.output_tokens is not None
            or record.total_tokens is not None
        )
    ]

    reference_records = [
        record
        for record in successful_records
        if (
            record.estimation_classification == "reference_benchmark"
            and record.reference_carbon_gco2e is not None
        )
    ]

    latency_values = [
        record.latency_ms
        for record in successful_records
        if record.latency_ms is not None
    ]

    reference_total = None
    if reference_records:
        reference_total = sum(
            record.reference_carbon_gco2e
            for record in reference_records
            if record.reference_carbon_gco2e is not None
        )

    average_latency = None
    if latency_values:
        average_latency = sum(latency_values) / len(latency_values)

    # Token aggregates
    total_in_tokens = sum(
        record.input_tokens for record in token_metadata_records if record.input_tokens is not None
    )
    total_out_tokens = sum(
        record.output_tokens for record in token_metadata_records if record.output_tokens is not None
    )
    total_toks = sum(
        record.total_tokens for record in token_metadata_records if record.total_tokens is not None
    )

    # Estimated environmental aggregates (strictly non-null)
    energy_records = [
        record.estimated_energy_wh
        for record in successful_records
        if record.estimated_energy_wh is not None
    ]
    carbon_records = [
        record.estimated_carbon_gco2e
        for record in successful_records
        if record.estimated_carbon_gco2e is not None
    ]
    water_records = [
        record.estimated_water_ml
        for record in successful_records
        if record.estimated_water_ml is not None
    ]

    total_est_energy = sum(energy_records) if energy_records else None
    avg_est_energy = (sum(energy_records) / len(energy_records)) if energy_records else None

    total_est_carbon = sum(carbon_records) if carbon_records else None
    avg_est_carbon = (sum(carbon_records) / len(carbon_records)) if carbon_records else None

    total_est_water = sum(water_records) if water_records else None
    avg_est_water = (sum(water_records) / len(water_records)) if water_records else None

    calibrated_count = len(
        [
            r for r in successful_records
            if r.estimation_pathway == "empirical" or r.estimation_status == "calibrated"
        ]
    )
    proxy_count = len(
        [
            r for r in successful_records
            if r.estimation_pathway == "research_proxy" or r.estimation_status == "research_proxy"
        ]
    )

    return HistorySummary(
        total_requests=len(records),
        successful_requests=len(successful_records),
        token_metadata_count=len(token_metadata_records),
        reference_benchmark_count=len(reference_records),
        published_reference_carbon_total_gco2e=reference_total,
        average_latency_ms=average_latency,
        total_input_tokens=total_in_tokens,
        total_output_tokens=total_out_tokens,
        total_tokens_count=total_toks,
        calibrated_estimates_count=calibrated_count,
        proxy_estimates_count=proxy_count,
        total_estimated_energy_wh=total_est_energy,
        total_estimated_carbon_gco2e=total_est_carbon,
        total_estimated_water_ml=total_est_water,
        average_estimated_energy_wh=avg_est_energy,
        average_estimated_carbon_gco2e=avg_est_carbon,
        average_estimated_water_ml=avg_est_water,
    )


def records_to_dataframe(
    records: list[TrackedInference],
) -> pd.DataFrame:
    """Create a safe dataframe without raw prompts or responses."""
    rows = [
        {
            "request_id": record.request_id,
            "timestamp": record.timestamp,
            "provider": record.provider,
            "model": record.model,
            "status": record.status,
            "latency_ms": record.latency_ms,
            "input_tokens": record.input_tokens,
            "output_tokens": record.output_tokens,
            "total_tokens": record.total_tokens,
            "reference_energy_wh": record.reference_energy_wh,
            "reference_carbon_gco2e": record.reference_carbon_gco2e,
            "reference_water_ml": record.reference_water_ml,
            "estimated_energy_wh": record.estimated_energy_wh,
            "energy_lower_bound_wh": record.energy_lower_bound_wh,
            "energy_upper_bound_wh": record.energy_upper_bound_wh,
            "estimated_carbon_gco2e": record.estimated_carbon_gco2e,
            "carbon_lower_bound_gco2e": record.carbon_lower_bound_gco2e,
            "carbon_upper_bound_gco2e": record.carbon_upper_bound_gco2e,
            "estimated_water_ml": record.estimated_water_ml,
            "water_lower_bound_ml": record.water_lower_bound_ml,
            "water_upper_bound_ml": record.water_upper_bound_ml,
            "estimation_status": record.estimation_status,
            "estimation_pathway": record.estimation_pathway,
            "calibration_id": record.calibration_id,
            "research_source": record.research_source,
            "carbon_intensity_source": record.carbon_intensity_source,
            "water_source": record.water_source,
            "methodology_version": record.methodology_version,
            "estimation_method": record.estimation_method,
            "estimation_classification": record.estimation_classification,
            "error_category": record.error_category,
        }
        for record in records
    ]

    return pd.DataFrame(rows, columns=DATAFRAME_COLUMNS)


def filter_history_dataframe(
    dataframe: pd.DataFrame,
    start_date: date | None = None,
    end_date: date | None = None,
    model: str | None = None,
    status: str | None = None,
) -> pd.DataFrame:
    """Filter records by inclusive date range, model, and status."""
    if dataframe.empty:
        return dataframe.copy()

    filtered = dataframe.copy()
    filtered["timestamp"] = pd.to_datetime(
        filtered["timestamp"],
        errors="coerce",
        utc=True,
    )
    filtered = filtered.dropna(subset=["timestamp"])

    if start_date is not None:
        filtered = filtered[filtered["timestamp"].dt.date >= start_date]

    if end_date is not None:
        filtered = filtered[filtered["timestamp"].dt.date <= end_date]

    if model is not None and model != "All models":
        filtered = filtered[filtered["model"] == model]

    if status is not None and status != "All":
        filtered = filtered[filtered["status"].str.lower() == status.lower()]

    return filtered


def daily_request_activity(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """Count actual recorded requests per day."""
    if dataframe.empty:
        return pd.DataFrame(columns=["date", "request_count"])

    chart_data = dataframe.copy()
    chart_data["date"] = pd.to_datetime(
        chart_data["timestamp"],
        errors="coerce",
        utc=True,
    ).dt.date
    chart_data = chart_data.dropna(subset=["date"])

    if chart_data.empty:
        return pd.DataFrame(columns=["date", "request_count"])

    return (
        chart_data.groupby("date", as_index=False)
        .size()
        .rename(columns={"size": "request_count"})
    )


def daily_reference_emissions(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate only published-reference benchmark records by day."""
    if dataframe.empty:
        return pd.DataFrame(columns=["date", "reference_carbon_gco2e"])

    reference_records = dataframe[
        (dataframe["status"] == "success")
        & (dataframe["estimation_classification"] == "reference_benchmark")
        & dataframe["reference_carbon_gco2e"].notna()
    ].copy()

    if reference_records.empty:
        return pd.DataFrame(columns=["date", "reference_carbon_gco2e"])

    reference_records["date"] = pd.to_datetime(
        reference_records["timestamp"],
        errors="coerce",
        utc=True,
    ).dt.date
    reference_records = reference_records.dropna(subset=["date"])

    if reference_records.empty:
        return pd.DataFrame(columns=["date", "reference_carbon_gco2e"])

    return (
        reference_records.groupby(
            "date",
            as_index=False,
        )["reference_carbon_gco2e"]
        .sum()
    )


def daily_estimated_energy(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate estimated energy consumption by day for valid requests."""
    if dataframe.empty:
        return pd.DataFrame(columns=["date", "estimated_energy_wh"])

    valid_records = dataframe[
        (dataframe["status"] == "success")
        & dataframe["estimated_energy_wh"].notna()
    ].copy()

    if valid_records.empty:
        return pd.DataFrame(columns=["date", "estimated_energy_wh"])

    valid_records["date"] = pd.to_datetime(
        valid_records["timestamp"], errors="coerce", utc=True
    ).dt.date
    valid_records = valid_records.dropna(subset=["date"])

    if valid_records.empty:
        return pd.DataFrame(columns=["date", "estimated_energy_wh"])

    return (
        valid_records.groupby("date", as_index=False)["estimated_energy_wh"]
        .sum()
    )


def daily_estimated_emissions(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """Aggregate estimated operational emissions by day for valid requests."""
    if dataframe.empty:
        return pd.DataFrame(columns=["date", "estimated_carbon_gco2e"])

    valid_records = dataframe[
        (dataframe["status"] == "success")
        & dataframe["estimated_carbon_gco2e"].notna()
    ].copy()

    if valid_records.empty:
        return pd.DataFrame(columns=["date", "estimated_carbon_gco2e"])

    valid_records["date"] = pd.to_datetime(
        valid_records["timestamp"], errors="coerce", utc=True
    ).dt.date
    valid_records = valid_records.dropna(subset=["date"])

    if valid_records.empty:
        return pd.DataFrame(columns=["date", "estimated_carbon_gco2e"])

    return (
        valid_records.groupby("date", as_index=False)["estimated_carbon_gco2e"]
        .sum()
    )


def input_vs_output_tokens_data(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """Return non-empty subset with input and output token counts."""
    if dataframe.empty:
        return pd.DataFrame(columns=["input_tokens", "output_tokens", "model", "latency_ms"])

    subset = dataframe[
        dataframe["input_tokens"].notna() & dataframe["output_tokens"].notna()
    ].copy()

    return subset[["input_tokens", "output_tokens", "model", "latency_ms", "timestamp"]]


def cumulative_footprint_data(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """Compute cumulative request activity and estimated footprint over time."""
    if dataframe.empty:
        return pd.DataFrame(
            columns=["timestamp", "cum_requests", "cum_energy_wh", "cum_carbon_gco2e"]
        )

    df = dataframe.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
    df = df.dropna(subset=["timestamp"]).sort_values("timestamp")

    if df.empty:
        return pd.DataFrame(
            columns=["timestamp", "cum_requests", "cum_energy_wh", "cum_carbon_gco2e"]
        )

    df["cum_requests"] = range(1, len(df) + 1)
    df["clean_energy"] = df["estimated_energy_wh"].fillna(0.0)
    df["cum_energy_wh"] = df["clean_energy"].cumsum()
    df["clean_carbon"] = df["estimated_carbon_gco2e"].fillna(0.0)
    df["cum_carbon_gco2e"] = df["clean_carbon"].cumsum()

    return df[["timestamp", "cum_requests", "cum_energy_wh", "cum_carbon_gco2e", "model"]]


def proxy_vs_calibrated_distribution(
    dataframe: pd.DataFrame,
) -> pd.DataFrame:
    """Return mutually exclusive counts and shares across estimation pathways."""
    if dataframe.empty:
        return pd.DataFrame(columns=["category", "count", "percentage"])

    is_empirical = (dataframe["estimation_pathway"] == "empirical") | (
        dataframe["estimation_status"] == "calibrated"
    )
    is_proxy = (~is_empirical) & (
        (dataframe["estimation_pathway"] == "research_proxy")
        | (dataframe["estimation_status"] == "research_proxy")
    )
    is_unavailable = (~is_empirical) & (~is_proxy)

    calibrated_count = int(is_empirical.sum())
    proxy_count = int(is_proxy.sum())
    unavailable_count = int(is_unavailable.sum())
    total = len(dataframe)

    data = [
        {
            "category": "Empirical / Calibrated",
            "count": calibrated_count,
            "percentage": round((calibrated_count / total) * 100.0, 1) if total else 0.0,
        },
        {
            "category": "Research-Based Proxy",
            "count": proxy_count,
            "percentage": round((proxy_count / total) * 100.0, 1) if total else 0.0,
        },
        {
            "category": "Unavailable",
            "count": unavailable_count,
            "percentage": round((unavailable_count / total) * 100.0, 1) if total else 0.0,
        },
    ]

    return pd.DataFrame([row for row in data if row["count"] > 0])
