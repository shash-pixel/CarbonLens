from datetime import UTC, datetime
import sqlite3

from storage.database import Database
from storage.repository import RequestRepository
from tracking.usage_tracker import TrackedInference


def make_record(
    request_id: str = "request-1",
    status: str = "success",
    estimated_energy_wh: float | None = None,
    estimation_pathway: str | None = None,
    research_source: str | None = None,
) -> TrackedInference:
    return TrackedInference(
        request_id=request_id,
        timestamp=datetime.now(UTC),
        provider="google",
        model="gemini-2.5-flash",
        status=status,
        latency_ms=120.5 if status == "success" else None,
        input_tokens=10 if status == "success" else None,
        output_tokens=20 if status == "success" else None,
        total_tokens=30 if status == "success" else None,
        reference_energy_wh=0.24 if status == "success" else None,
        reference_carbon_gco2e=0.03 if status == "success" else None,
        reference_water_ml=0.26 if status == "success" else None,
        estimation_method=(
            "Google published benchmark"
            if status == "success"
            else "unavailable"
        ),
        estimation_classification=(
            "reference_benchmark"
            if status == "success"
            else "unavailable"
        ),
        estimation_note="Test record",
        response_text="This response must not be stored.",
        estimated_energy_wh=estimated_energy_wh,
        estimated_carbon_gco2e=0.01 if estimated_energy_wh else None,
        estimated_water_ml=0.02 if estimated_energy_wh else None,
        estimation_status="calibrated" if estimated_energy_wh else "unavailable",
        estimation_pathway=estimation_pathway or ("empirical" if estimated_energy_wh else "none"),
        research_source=research_source,
    )


def test_repository_saves_safe_metadata_not_response_text(tmp_path) -> None:
    database = Database(tmp_path / "carbonlens.db")
    database.initialize()
    repository = RequestRepository(database)

    repository.save(make_record())

    stored_record = repository.list_recent()[0]

    assert stored_record.request_id == "request-1"
    assert stored_record.total_tokens == 30
    assert stored_record.reference_energy_wh == 0.24
    assert stored_record.reference_water_ml == 0.26
    assert stored_record.response_text is None
    assert stored_record.estimation_classification == "reference_benchmark"


def test_repository_persists_calibrated_estimates_and_nulls(tmp_path) -> None:
    database = Database(tmp_path / "carbonlens.db")
    database.initialize()
    repository = RequestRepository(database)

    # Record with calibrated estimates
    repository.save(make_record(request_id="req-calibrated", estimated_energy_wh=0.15))
    # Record without estimates (NULL)
    repository.save(make_record(request_id="req-null", estimated_energy_wh=None))

    records = {r.request_id: r for r in repository.list_recent()}

    assert records["req-calibrated"].estimated_energy_wh == 0.15
    assert records["req-calibrated"].estimation_status == "calibrated"

    assert records["req-null"].estimated_energy_wh is None
    assert records["req-null"].estimated_carbon_gco2e is None
    assert records["req-null"].estimated_water_ml is None
    assert records["req-null"].estimation_status == "unavailable"


def test_schema_has_no_prompt_or_response_columns(tmp_path) -> None:
    database = Database(tmp_path / "carbonlens.db")
    database.initialize()

    with database.connect() as connection:
        columns = connection.execute(
            "PRAGMA table_info(inference_records)"
        ).fetchall()

    column_names = {column["name"] for column in columns}

    assert "prompt" not in column_names
    assert "response_text" not in column_names


def test_database_upgrades_legacy_schema_non_destructively(tmp_path) -> None:
    db_path = tmp_path / "legacy.db"
    # Create old-format table without the new columns
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE inference_records (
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
                estimation_method TEXT,
                estimation_classification TEXT,
                estimation_note TEXT,
                error_category TEXT,
                error_message TEXT
            )
            """
        )
        conn.execute(
            """
            INSERT INTO inference_records (request_id, timestamp, provider, model, status)
            VALUES ('old-1', '2026-10-01T00:00:00+00:00', 'google', 'gemini-1.5-flash', 'success')
            """
        )

    # Initialize via CarbonLens Database class
    database = Database(db_path)
    database.initialize()
    repo = RequestRepository(database)

    records = repo.list_recent()
    assert len(records) == 1
    assert records[0].request_id == "old-1"
    assert records[0].estimated_energy_wh is None  # Defaults safely to None


def test_clear_all_removes_local_history(tmp_path) -> None:
    database = Database(tmp_path / "carbonlens.db")
    database.initialize()
    repository = RequestRepository(database)

    repository.save(make_record(request_id="request-1"))
    repository.save(make_record(request_id="request-2"))

    repository.clear_all()

    assert repository.list_recent() == []


def test_repository_persists_hybrid_pathway_and_research_source(tmp_path) -> None:
    database = Database(tmp_path / "carbonlens.db")
    database.initialize()
    repository = RequestRepository(database)

    # Save a proxy record with research_source
    record = make_record(
        request_id="proxy-1",
        estimated_energy_wh=0.025,
        estimation_pathway="research_proxy",
        research_source="Analytical energy model (Vartziotis et al. 2026)",
    )
    repository.save(record)

    stored = repository.list_recent()[0]
    assert stored.request_id == "proxy-1"
    assert stored.estimated_energy_wh == 0.025
    assert stored.estimation_pathway == "research_proxy"
    assert stored.research_source == "Analytical energy model (Vartziotis et al. 2026)"