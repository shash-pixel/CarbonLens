"""SQLite connection and safe non-destructive schema migration."""

from __future__ import annotations

import sqlite3
from pathlib import Path

EXPECTED_NEW_COLUMNS: dict[str, str] = {
    "estimation_classification": "TEXT",
    "reference_water_ml": "REAL",
    "estimated_energy_wh": "REAL",
    "energy_lower_bound_wh": "REAL",
    "energy_upper_bound_wh": "REAL",
    "estimated_carbon_gco2e": "REAL",
    "carbon_lower_bound_gco2e": "REAL",
    "carbon_upper_bound_gco2e": "REAL",
    "estimated_water_ml": "REAL",
    "water_lower_bound_ml": "REAL",
    "water_upper_bound_ml": "REAL",
    "estimation_status": "TEXT",
    "calibration_id": "TEXT",
    "carbon_intensity_source": "TEXT",
    "water_source": "TEXT",
    "methodology_version": "TEXT",
    "estimation_pathway": "TEXT",
    "research_source": "TEXT",
}


class Database:
    """Create SQLite connections and initialize CarbonLens tables."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path

    def connect(self) -> sqlite3.Connection:
        """Return a connection whose rows can be accessed by column name."""
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        """Create the database folder, table, and safe non-destructive schema upgrades."""
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        with self.connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS inference_records (
                    request_id TEXT PRIMARY KEY,
                    timestamp TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    model TEXT NOT NULL,
                    status TEXT NOT NULL,
                    latency_ms REAL,
                    input_tokens INTEGER,
                    output_tokens INTEGER,
                    total_tokens INTEGER,
                    provider_request_id TEXT,
                    reference_energy_wh REAL,
                    reference_carbon_gco2e REAL,
                    reference_water_ml REAL,
                    estimation_method TEXT,
                    estimation_classification TEXT,
                    estimation_note TEXT,
                    error_category TEXT,
                    error_message TEXT,
                    estimated_energy_wh REAL,
                    energy_lower_bound_wh REAL,
                    energy_upper_bound_wh REAL,
                    estimated_carbon_gco2e REAL,
                    carbon_lower_bound_gco2e REAL,
                    carbon_upper_bound_gco2e REAL,
                    estimated_water_ml REAL,
                    water_lower_bound_ml REAL,
                    water_upper_bound_ml REAL,
                    estimation_status TEXT,
                    calibration_id TEXT,
                    carbon_intensity_source TEXT,
                    water_source TEXT,
                    methodology_version TEXT,
                    estimation_pathway TEXT,
                    research_source TEXT
                )
                """
            )

            # Check existing columns to dynamically upgrade pre-existing tables
            existing_columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(inference_records)"
                ).fetchall()
            }

            for col_name, col_type in EXPECTED_NEW_COLUMNS.items():
                if col_name not in existing_columns:
                    connection.execute(
                        f"ALTER TABLE inference_records ADD COLUMN {col_name} {col_type}"
                    )