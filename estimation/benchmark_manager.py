"""Centralized manager for published research benchmarks and contextual comparisons."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from estimation.models import BenchmarkComparisonResult

BENCHMARKS_CONFIG_PATH = (
    Path(__file__).parent.parent / "config" / "environmental_benchmarks.json"
)


@dataclass(frozen=True)
class PublishedBenchmark:
    """A cited, peer-reviewed or production environmental reference benchmark."""

    id: str
    title: str
    author: str
    organization: str
    citation: str
    url: str
    publication_date: str
    evaluation_period: str
    energy_wh: float
    carbon_gco2e: float
    water_ml: float
    measurement_boundary: str
    workload_type: str
    explanation: str


class BenchmarkManager:
    """Loads, validates, and provides comparisons against published research benchmarks."""

    def __init__(self, config_path: Path | None = None) -> None:
        self.config_path = config_path or BENCHMARKS_CONFIG_PATH
        self._benchmarks: dict[str, PublishedBenchmark] = {}
        self._load_benchmarks()

    def _load_benchmarks(self) -> None:
        if not self.config_path.exists():
            # Fallback to hardcoded Google benchmark if config file is not found
            self._benchmarks["google_gemini_apps_may_2025"] = PublishedBenchmark(
                id="google_gemini_apps_may_2025",
                title="Google Gemini Apps Median Text Prompt Benchmark",
                author="Cooper Elsworth, Keguo Huang, David Patterson, Jeff Dean, Amin Vahdat, et al.",
                organization="Google",
                citation="Elsworth et al. (2025), 'Measuring the Environmental Impact of Delivering AI at Google Scale', arXiv:2508.15734",
                url="https://arxiv.org/abs/2508.15734",
                publication_date="2025-08-21",
                evaluation_period="May 2025",
                energy_wh=0.24,
                carbon_gco2e=0.03,
                water_ml=0.26,
                measurement_boundary=(
                    "Full serving system: active accelerator (TPU), host CPU and DRAM, "
                    "provisioned idle machine capacity, data-center PUE (~1.10)"
                ),
                workload_type="Median production Gemini Apps text prompt",
                explanation=(
                    "Published reference values from Google's comprehensive full-stack production "
                    "measurement in May 2025. These represent population-level median metrics for "
                    "consumer Gemini Apps interactions, not direct telemetry of an API request."
                ),
            )
            return

        with open(self.config_path, encoding="utf-8") as file:
            data = json.load(file)

        for bench_id, info in data.get("benchmarks", {}).items():
            metrics = info.get("metrics", {})
            self._benchmarks[bench_id] = PublishedBenchmark(
                id=bench_id,
                title=info.get("title", ""),
                author=info.get("author", ""),
                organization=info.get("organization", ""),
                citation=info.get("citation", ""),
                url=info.get("url", ""),
                publication_date=info.get("publication_date", ""),
                evaluation_period=info.get("evaluation_period", ""),
                energy_wh=float(metrics.get("energy_wh", 0.0)),
                carbon_gco2e=float(metrics.get("carbon_gco2e", 0.0)),
                water_ml=float(metrics.get("water_ml", 0.0)),
                measurement_boundary=info.get("measurement_boundary", ""),
                workload_type=info.get("workload_type", ""),
                explanation=info.get("explanation", ""),
            )

    def get_benchmark(
        self, benchmark_id: str = "google_gemini_apps_may_2025"
    ) -> PublishedBenchmark:
        """Retrieve a published benchmark by identifier."""
        if benchmark_id not in self._benchmarks:
            raise KeyError(f"Unknown benchmark: '{benchmark_id}'. Available: {list(self._benchmarks)}")
        return self._benchmarks[benchmark_id]

    def compare_energy(
        self,
        estimated_wh: float,
        benchmark_id: str = "google_gemini_apps_may_2025",
        target_boundary: str | None = None,
    ) -> BenchmarkComparisonResult:
        """Compare an estimated energy value with a published benchmark."""
        ref = self.get_benchmark(benchmark_id)
        if ref.energy_wh <= 0:
            diff_pct = 0.0
        else:
            diff_pct = ((estimated_wh - ref.energy_wh) / ref.energy_wh) * 100.0

        is_compatible = target_boundary == ref.measurement_boundary
        warning = None
        if not is_compatible:
            warning = (
                "Contextual comparison only: The Google reference measures a full-stack Gemini Apps median "
                "prompt with custom TPUs and fleet PUE (~1.10). Differences in batching, idle allocation, "
                "and model routing prevent direct equivalence."
            )

        return BenchmarkComparisonResult(
            metric_name="Electrical Energy",
            estimated_value=estimated_wh,
            reference_value=ref.energy_wh,
            unit="Wh",
            relative_difference_pct=diff_pct,
            is_compatible=is_compatible,
            explanation=f"{diff_pct:+.1f}% vs. published reference ({ref.energy_wh:.2f} Wh)",
            boundary_warning=warning,
        )

    def compare_carbon(
        self,
        estimated_gco2e: float,
        benchmark_id: str = "google_gemini_apps_may_2025",
        target_boundary: str | None = None,
    ) -> BenchmarkComparisonResult:
        """Compare estimated operational carbon emissions with a published benchmark."""
        ref = self.get_benchmark(benchmark_id)
        if ref.carbon_gco2e <= 0:
            diff_pct = 0.0
        else:
            diff_pct = ((estimated_gco2e - ref.carbon_gco2e) / ref.carbon_gco2e) * 100.0

        is_compatible = target_boundary == ref.measurement_boundary
        warning = None
        if not is_compatible:
            warning = (
                "Boundary difference: The Google benchmark uses Google data center hourly carbon-free energy (CFE) "
                "matching and specific fleet locations, which differs from standard grid average emission factors."
            )

        return BenchmarkComparisonResult(
            metric_name="Operational GHG Emissions",
            estimated_value=estimated_gco2e,
            reference_value=ref.carbon_gco2e,
            unit="g CO₂e",
            relative_difference_pct=diff_pct,
            is_compatible=is_compatible,
            explanation=f"{diff_pct:+.1f}% vs. published reference ({ref.carbon_gco2e:.2f} g CO₂e)",
            boundary_warning=warning,
        )

    def compare_water(
        self,
        estimated_ml: float,
        benchmark_id: str = "google_gemini_apps_may_2025",
        target_boundary: str | None = None,
    ) -> BenchmarkComparisonResult:
        """Compare estimated consumptive water with a published benchmark."""
        ref = self.get_benchmark(benchmark_id)
        if ref.water_ml <= 0:
            diff_pct = 0.0
        else:
            diff_pct = ((estimated_ml - ref.water_ml) / ref.water_ml) * 100.0

        is_compatible = target_boundary == ref.measurement_boundary
        warning = None
        if not is_compatible:
            warning = (
                "Boundary difference: Consumptive water use varies by orders of magnitude depending on "
                "on-site cooling technology (air vs. evaporative cooling) and regional power plant cooling."
            )

        return BenchmarkComparisonResult(
            metric_name="Consumptive Water",
            estimated_value=estimated_ml,
            reference_value=ref.water_ml,
            unit="mL",
            relative_difference_pct=diff_pct,
            is_compatible=is_compatible,
            explanation=f"{diff_pct:+.1f}% vs. published reference ({ref.water_ml:.2f} mL)",
            boundary_warning=warning,
        )


# Global singleton instance for clean access across modules
BENCHMARK_MANAGER = BenchmarkManager()
