"""Configuration-driven calibration registry and coefficient manager."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from estimation.models import UncertaintyRange

CALIBRATIONS_CONFIG_PATH = (
    Path(__file__).parent.parent / "config" / "environmental_calibrations.json"
)


@dataclass(frozen=True)
class ModelCalibration:
    """Documented hardware calibration for an LLM model architecture."""

    model_id: str
    display_name: str
    hardware_config: str
    quantization: str
    calibration_status: str
    input_coeff: UncertaintyRange | None
    output_coeff: UncertaintyRange | None
    overhead: UncertaintyRange | None
    source_publication: str
    calibration_date: str | None
    measurement_boundary: str
    assumptions: str
    confidence: str
    notes: str
    estimation_pathway: str = "empirical"

    @property
    def is_calibrated(self) -> bool:
        """True if the model has empirically measured physical hardware coefficients."""
        return (
            self.calibration_status == "calibrated"
            and self.input_coeff is not None
            and self.output_coeff is not None
        )

    @property
    def is_proxy(self) -> bool:
        """True if the model uses research-based analytical proxy coefficients."""
        return (
            self.calibration_status == "research_proxy"
            and self.input_coeff is not None
            and self.output_coeff is not None
        )

    @property
    def is_supported(self) -> bool:
        """True if any valid estimation pathway (empirical or proxy) exists."""
        return self.is_calibrated or self.is_proxy


class CalibrationManager:
    """Manages model calibration datasets, coefficients, and environmental defaults."""

    def __init__(self, config_path: Path | None = None) -> None:
        self.config_path = config_path or CALIBRATIONS_CONFIG_PATH
        self._calibrations: dict[str, ModelCalibration] = {}
        self.default_carbon_intensity = 436.0
        self.default_carbon_intensity_source = (
            "IEA Global Average Electricity Carbon Intensity (2023)"
        )
        self.default_pue = 1.10
        self.default_pue_source = "Google Fleet Average Data Center PUE (2024)"
        self.default_wue = 1.08
        self.default_wue_source = (
            "US Data Center Consumptive Water Use Average (Shehabi et al., 2016)"
        )
        self._load_config()

    def _load_config(self) -> None:
        if not self.config_path.exists():
            return

        with open(self.config_path, encoding="utf-8") as file:
            data = json.load(file)

        defaults = data.get("defaults", {})
        self.default_carbon_intensity = float(
            defaults.get("carbon_intensity_gco2e_per_kwh", self.default_carbon_intensity)
        )
        self.default_carbon_intensity_source = str(
            defaults.get("carbon_intensity_source", self.default_carbon_intensity_source)
        )
        self.default_pue = float(defaults.get("data_center_pue", self.default_pue))
        self.default_pue_source = str(defaults.get("pue_source", self.default_pue_source))
        self.default_wue = float(
            defaults.get("water_usage_effectiveness_l_per_kwh", self.default_wue)
        )
        self.default_wue_source = str(defaults.get("wue_source", self.default_wue_source))

        for model_id, entry in data.get("calibrations", {}).items():
            status = entry.get("calibration_status", "unavailable")
            pathway = entry.get("estimation_pathway", "empirical" if status == "calibrated" else "none")
            coeffs = entry.get("coefficients")

            input_coeff = None
            output_coeff = None
            overhead = None

            if coeffs and status in ("calibrated", "research_proxy"):
                in_c = coeffs.get("input_energy_wh_per_token", {})
                out_c = coeffs.get("output_energy_wh_per_token", {})
                ov_c = coeffs.get("fixed_overhead_wh", {})

                input_coeff = UncertaintyRange(
                    low=float(in_c.get("low", 0.0)),
                    central=float(in_c.get("central", 0.0)),
                    high=float(in_c.get("high", 0.0)),
                )
                output_coeff = UncertaintyRange(
                    low=float(out_c.get("low", 0.0)),
                    central=float(out_c.get("central", 0.0)),
                    high=float(out_c.get("high", 0.0)),
                )
                overhead = UncertaintyRange(
                    low=float(ov_c.get("low", 0.0)),
                    central=float(ov_c.get("central", 0.0)),
                    high=float(ov_c.get("high", 0.0)),
                )

            self._calibrations[model_id] = ModelCalibration(
                model_id=model_id,
                display_name=entry.get("display_name", model_id),
                hardware_config=entry.get("hardware_config", "Undisclosed"),
                quantization=entry.get("quantization", "Undisclosed"),
                calibration_status=status,
                estimation_pathway=pathway,
                input_coeff=input_coeff,
                output_coeff=output_coeff,
                overhead=overhead,
                source_publication=entry.get("source_publication", ""),
                calibration_date=entry.get("calibration_date"),
                measurement_boundary=entry.get("measurement_boundary", ""),
                assumptions=entry.get("assumptions", ""),
                confidence=entry.get("confidence", "none"),
                notes=entry.get("notes", ""),
            )

    def get_calibration(self, model_id: str) -> ModelCalibration | None:
        """Fetch calibration profile for a model, matching prefix if versioned."""
        if model_id in self._calibrations:
            return self._calibrations[model_id]

        # Case-insensitive check
        for registered_id, calib in self._calibrations.items():
            if registered_id.lower() == model_id.lower():
                return calib

        return None

    def is_model_calibrated(self, model_id: str) -> bool:
        """Check if empirical calibration data exists for the given model."""
        calib = self.get_calibration(model_id)
        return calib is not None and calib.is_calibrated

    def is_model_proxy(self, model_id: str) -> bool:
        """Check if research-based proxy data exists for the given model."""
        calib = self.get_calibration(model_id)
        return calib is not None and calib.is_proxy

    def is_model_supported(self, model_id: str) -> bool:
        """Check if either empirical or proxy estimation is supported for this model."""
        calib = self.get_calibration(model_id)
        return calib is not None and calib.is_supported

    def get_pathway(self, model_id: str) -> str:
        """Return 'empirical', 'research_proxy', or 'none'."""
        calib = self.get_calibration(model_id)
        if not calib:
            return "none"
        if calib.is_calibrated:
            return "empirical"
        if calib.is_proxy:
            return "research_proxy"
        return "none"

    def list_models(self) -> list[str]:
        """List all models registered in the calibration registry."""
        return list(self._calibrations.keys())

    def list_calibrated_models(self) -> list[str]:
        """List models with verified empirical calibration data."""
        return [
            m_id for m_id, calib in self._calibrations.items() if calib.is_calibrated
        ]

    def list_proxy_models(self) -> list[str]:
        """List models with research-based proxy profiles."""
        return [
            m_id for m_id, calib in self._calibrations.items() if calib.is_proxy
        ]


# Global singleton instance
CALIBRATION_MANAGER = CalibrationManager()
