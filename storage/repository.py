"""Repository functions for persisted CarbonLens request metadata."""

from __future__ import annotations

from datetime import datetime

from storage.database import Database
from tracking.usage_tracker import TrackedInference


class RequestRepository:
    """Save and retrieve safe inference metadata and environmental estimates."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def save(self, record: TrackedInference) -> None:
        """Persist metadata while deliberately excluding session-only response text."""
        values = {
            "request_id": record.request_id,
            "timestamp": record.timestamp.isoformat(),
            "provider": record.provider,
            "model": record.model,
            "status": record.status,
            "latency_ms": record.latency_ms,
            "input_tokens": record.input_tokens,
            "output_tokens": record.output_tokens,
            "total_tokens": record.total_tokens,
            "provider_request_id": record.provider_request_id,
            "reference_energy_wh": record.reference_energy_wh,
            "reference_carbon_gco2e": record.reference_carbon_gco2e,
            "reference_water_ml": record.reference_water_ml,
            "estimation_method": record.estimation_method,
            "estimation_classification": record.estimation_classification,
            "estimation_note": record.estimation_note,
            "error_category": record.error_category,
            "error_message": record.error_message,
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
            "calibration_id": record.calibration_id,
            "carbon_intensity_source": record.carbon_intensity_source,
            "water_source": record.water_source,
            "methodology_version": record.methodology_version,
            "estimation_pathway": record.estimation_pathway,
            "research_source": record.research_source,
        }

        with self.database.connect() as connection:
            connection.execute(
                """
                INSERT INTO inference_records (
                    request_id,
                    timestamp,
                    provider,
                    model,
                    status,
                    latency_ms,
                    input_tokens,
                    output_tokens,
                    total_tokens,
                    provider_request_id,
                    reference_energy_wh,
                    reference_carbon_gco2e,
                    reference_water_ml,
                    estimation_method,
                    estimation_classification,
                    estimation_note,
                    error_category,
                    error_message,
                    estimated_energy_wh,
                    energy_lower_bound_wh,
                    energy_upper_bound_wh,
                    estimated_carbon_gco2e,
                    carbon_lower_bound_gco2e,
                    carbon_upper_bound_gco2e,
                    estimated_water_ml,
                    water_lower_bound_ml,
                    water_upper_bound_ml,
                    estimation_status,
                    calibration_id,
                    carbon_intensity_source,
                    water_source,
                    methodology_version,
                    estimation_pathway,
                    research_source
                )
                VALUES (
                    :request_id,
                    :timestamp,
                    :provider,
                    :model,
                    :status,
                    :latency_ms,
                    :input_tokens,
                    :output_tokens,
                    :total_tokens,
                    :provider_request_id,
                    :reference_energy_wh,
                    :reference_carbon_gco2e,
                    :reference_water_ml,
                    :estimation_method,
                    :estimation_classification,
                    :estimation_note,
                    :error_category,
                    :error_message,
                    :estimated_energy_wh,
                    :energy_lower_bound_wh,
                    :energy_upper_bound_wh,
                    :estimated_carbon_gco2e,
                    :carbon_lower_bound_gco2e,
                    :carbon_upper_bound_gco2e,
                    :estimated_water_ml,
                    :water_lower_bound_ml,
                    :water_upper_bound_ml,
                    :estimation_status,
                    :calibration_id,
                    :carbon_intensity_source,
                    :water_source,
                    :methodology_version,
                    :estimation_pathway,
                    :research_source
                )
                """,
                values,
            )

    def list_recent(self, limit: int = 100) -> list[TrackedInference]:
        """Return newest records first, without session response text."""
        with self.database.connect() as connection:
            rows = connection.execute(
                """
                SELECT *
                FROM inference_records
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [self._record_from_row(row) for row in rows]

    def clear_all(self) -> None:
        """Delete all locally stored request metadata."""
        with self.database.connect() as connection:
            connection.execute("DELETE FROM inference_records")

    @staticmethod
    def _record_from_row(row: object) -> TrackedInference:
        """Convert one SQLite row back into the tracking model."""
        values = dict(row)
        values["timestamp"] = datetime.fromisoformat(values["timestamp"])

        return TrackedInference(
            request_id=values["request_id"],
            timestamp=values["timestamp"],
            provider=values["provider"],
            model=values["model"],
            status=values["status"],
            latency_ms=values.get("latency_ms"),
            input_tokens=values.get("input_tokens"),
            output_tokens=values.get("output_tokens"),
            total_tokens=values.get("total_tokens"),
            provider_request_id=values.get("provider_request_id"),
            reference_energy_wh=values.get("reference_energy_wh"),
            reference_carbon_gco2e=values.get("reference_carbon_gco2e"),
            reference_water_ml=values.get("reference_water_ml"),
            estimation_method=values.get("estimation_method"),
            estimation_classification=values.get("estimation_classification"),
            estimation_note=values.get("estimation_note"),
            error_category=values.get("error_category"),
            error_message=values.get("error_message"),
            estimated_energy_wh=values.get("estimated_energy_wh"),
            energy_lower_bound_wh=values.get("energy_lower_bound_wh"),
            energy_upper_bound_wh=values.get("energy_upper_bound_wh"),
            estimated_carbon_gco2e=values.get("estimated_carbon_gco2e"),
            carbon_lower_bound_gco2e=values.get("carbon_lower_bound_gco2e"),
            carbon_upper_bound_gco2e=values.get("carbon_upper_bound_gco2e"),
            estimated_water_ml=values.get("estimated_water_ml"),
            water_lower_bound_ml=values.get("water_lower_bound_ml"),
            water_upper_bound_ml=values.get("water_upper_bound_ml"),
            estimation_status=values.get("estimation_status"),
            calibration_id=values.get("calibration_id"),
            carbon_intensity_source=values.get("carbon_intensity_source"),
            water_source=values.get("water_source"),
            methodology_version=values.get("methodology_version"),
            estimation_pathway=values.get("estimation_pathway"),
            research_source=values.get("research_source"),
            response_text=None,
        )