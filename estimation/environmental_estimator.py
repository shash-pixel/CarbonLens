"""Hybrid research-backed LLM environmental footprint estimation engine."""

from __future__ import annotations

from estimation.calibration_manager import CALIBRATION_MANAGER, CalibrationManager
from estimation.carbon_calculator import calculate_carbon_estimate
from estimation.models import (
    EnergyEstimate,
    EnvironmentalEstimationResult,
    EstimationPathway,
    EstimationStatus,
    UncertaintyRange,
)
from estimation.water_calculator import calculate_water_estimate


class EnvironmentalEstimator:
    """Estimates phase-aware inference energy, operational carbon, and consumptive water.

    Supports two primary pathways:
    - Path A: Empirical / Calibrated Estimation (verified hardware measurements)
    - Path B: Research-Based Proxy Estimation (analytical transformer inference models)
    - Path C: Unavailable (uncalibrated or missing telemetry)
    """

    def __init__(self, calibration_manager: CalibrationManager | None = None) -> None:
        self.calibrations = calibration_manager or CALIBRATION_MANAGER

    def estimate(
        self,
        model_id: str,
        input_tokens: int | None,
        output_tokens: int | None,
        total_tokens: int | None = None,
        latency_ms: float | None = None,
        carbon_intensity_override: float | None = None,
        intensity_source_override: str | None = None,
        pue_override: float | None = None,
        wue_override: float | None = None,
        wue_source_override: str | None = None,
    ) -> EnvironmentalEstimationResult:
        """Perform hybrid environmental estimation for an inference request."""
        # 1. Validate token count integrity
        if input_tokens is not None and input_tokens < 0:
            raise ValueError(f"Input tokens cannot be negative (got {input_tokens}).")
        if output_tokens is not None and output_tokens < 0:
            raise ValueError(f"Output tokens cannot be negative (got {output_tokens}).")

        # 2. Decision Engine: Resolve Calibration Profile
        calibration = self.calibrations.get_calibration(model_id)

        if not calibration or not calibration.is_supported:
            reason = (
                f"Individual environmental footprint unavailable. No empirical or proxy "
                f"calibration exists for model '{model_id}'."
            )
            limitations = (
                "Serving hardware telemetry is undisclosed by the provider, and no defensible "
                "proxy calibration has been configured."
            )
            return EnvironmentalEstimationResult(
                status=EstimationStatus.UNAVAILABLE,
                pathway=EstimationPathway.NONE,
                model_id=model_id,
                explanation=reason,
                limitations=limitations,
            )

        # 3. Missing token metadata check
        if input_tokens is None or output_tokens is None:
            return EnvironmentalEstimationResult(
                status=EstimationStatus.UNAVAILABLE,
                pathway=EstimationPathway.NONE,
                model_id=model_id,
                calibration_id=calibration.model_id,
                hardware_config=calibration.hardware_config,
                research_source=calibration.source_publication,
                explanation="Inference token metadata was not reported by the provider.",
                limitations="Token-phase estimation requires discrete input and output token counts.",
            )

        # Determine Pathway
        if calibration.is_calibrated:
            pathway = EstimationPathway.EMPIRICAL
            status = EstimationStatus.CALIBRATED
            explanation = (
                f"Empirical estimate derived from physical {calibration.hardware_config} measurement."
            )
        else:
            pathway = EstimationPathway.RESEARCH_PROXY
            status = EstimationStatus.RESEARCH_PROXY
            explanation = "Research-based proxy estimate — not directly measured by Google."

        # 4. Phase-aware bounded energy calculation
        t_in = float(input_tokens)
        t_out = float(output_tokens)
        tot_tok = total_tokens if total_tokens is not None else int(t_in + t_out)

        in_coeff = calibration.input_coeff
        out_coeff = calibration.output_coeff
        overhead = calibration.overhead or UncertaintyRange(low=0.0, central=0.0, high=0.0)

        assert in_coeff is not None and out_coeff is not None

        low_energy = (t_in * in_coeff.low) + (t_out * out_coeff.low) + overhead.low
        central_energy = (
            (t_in * in_coeff.central) + (t_out * out_coeff.central) + overhead.central
        )
        high_energy = (t_in * in_coeff.high) + (t_out * out_coeff.high) + overhead.high

        in_energy_central = t_in * in_coeff.central
        out_energy_central = t_out * out_coeff.central

        methodology_label = (
            f"Empirical hardware model ({calibration.source_publication})"
            if pathway == EstimationPathway.EMPIRICAL
            else f"Research-based proxy model ({calibration.source_publication})"
        )

        energy_estimate = EnergyEstimate(
            range_wh=UncertaintyRange(
                low=low_energy, central=central_energy, high=high_energy
            ),
            input_energy_wh=in_energy_central,
            output_energy_wh=out_energy_central,
            overhead_wh=overhead.central,
            measurement_boundary=calibration.measurement_boundary,
            methodology=methodology_label,
        )

        # 5. Carbon emissions calculation
        carbon_intensity = (
            carbon_intensity_override
            if carbon_intensity_override is not None
            else self.calibrations.default_carbon_intensity
        )
        intensity_source = (
            intensity_source_override
            if intensity_source_override is not None
            else self.calibrations.default_carbon_intensity_source
        )
        pue = pue_override if pue_override is not None else self.calibrations.default_pue

        carbon_estimate = None
        if carbon_intensity > 0:
            carbon_estimate = calculate_carbon_estimate(
                energy_estimate=energy_estimate,
                carbon_intensity_gco2e_per_kwh=carbon_intensity,
                pue=pue,
                intensity_source=intensity_source,
            )

        # 6. Consumptive water calculation
        wue = (
            wue_override
            if wue_override is not None
            else self.calibrations.default_wue
        )
        wue_source = (
            wue_source_override
            if wue_source_override is not None
            else self.calibrations.default_wue_source
        )

        water_estimate = None
        if wue is not None and wue > 0:
            water_estimate = calculate_water_estimate(
                energy_estimate=energy_estimate,
                wue_l_per_kwh=wue,
                wue_source=wue_source,
            )

        # 7. Evaluate Partial Status
        if carbon_estimate is None or water_estimate is None:
            status = EstimationStatus.PARTIAL
            explanation += " (Partial estimate: one or more environmental conversion factors are unavailable)."

        return EnvironmentalEstimationResult(
            status=status,
            pathway=pathway,
            model_id=model_id,
            energy=energy_estimate,
            carbon=carbon_estimate,
            water=water_estimate,
            calibration_id=calibration.model_id,
            hardware_config=calibration.hardware_config,
            research_source=calibration.source_publication,
            explanation=explanation,
            limitations=calibration.assumptions,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=tot_tok,
            input_coeff_wh=in_coeff.central,
            output_coeff_wh=out_coeff.central,
            fixed_overhead_wh=overhead.central,
            carbon_intensity_used=carbon_intensity if carbon_estimate else None,
            wue_used=wue if water_estimate else None,
        )


# Global singleton instance
ENVIRONMENTAL_ESTIMATOR = EnvironmentalEstimator()
