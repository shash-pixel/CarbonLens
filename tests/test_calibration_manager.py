"""Unit tests for the calibration manager and registry schema validation."""

from estimation.calibration_manager import CalibrationManager


def test_calibration_manager_loads_defaults() -> None:
    cm = CalibrationManager()
    assert cm.default_carbon_intensity > 0
    assert cm.default_pue >= 1.0
    assert cm.default_wue > 0


def test_llama3_is_calibrated_with_valid_bounds() -> None:
    cm = CalibrationManager()
    calib = cm.get_calibration("meta-llama/Llama-3-8B-Instruct")

    assert calib is not None
    assert calib.is_calibrated is True
    assert calib.input_coeff is not None
    assert calib.output_coeff is not None
    assert calib.input_coeff.low <= calib.input_coeff.central <= calib.input_coeff.high
    assert calib.output_coeff.low <= calib.output_coeff.central <= calib.output_coeff.high
    assert "H100" in calib.hardware_config


def test_gemini_models_are_configured_as_research_proxies() -> None:
    cm = CalibrationManager()

    for model_id in [
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash",
        "gemini-1.5-flash",
        "gemini-1.5-pro",
    ]:
        calib = cm.get_calibration(model_id)
        assert calib is not None
        assert calib.is_calibrated is False
        assert calib.is_proxy is True
        assert calib.is_supported is True
        assert calib.calibration_status == "research_proxy"
        assert calib.estimation_pathway == "research_proxy"
        assert cm.is_model_calibrated(model_id) is False
        assert cm.is_model_proxy(model_id) is True
        assert cm.is_model_supported(model_id) is True
        assert cm.get_pathway(model_id) == "research_proxy"


def test_list_calibrated_models_contains_only_empirical() -> None:
    cm = CalibrationManager()
    calibrated = cm.list_calibrated_models()

    assert "meta-llama/Llama-3-8B-Instruct" in calibrated
    for model_id in calibrated:
        assert cm.is_model_calibrated(model_id) is True
        assert cm.get_pathway(model_id) == "empirical"


def test_list_proxy_models_contains_gemini_models() -> None:
    cm = CalibrationManager()
    proxies = cm.list_proxy_models()

    for model_id in [
        "gemini-3.5-flash-lite",
        "gemini-2.5-flash",
        "gemini-1.5-flash",
        "gemini-1.5-pro",
    ]:
        assert model_id in proxies
        assert cm.is_model_proxy(model_id) is True


def test_unregistered_model_reports_none_pathway() -> None:
    cm = CalibrationManager()
    assert cm.is_model_calibrated("unknown-model-xyz") is False
    assert cm.is_model_proxy("unknown-model-xyz") is False
    assert cm.is_model_supported("unknown-model-xyz") is False
    assert cm.get_pathway("unknown-model-xyz") == "none"

