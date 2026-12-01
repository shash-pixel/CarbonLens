"""CarbonLens Streamlit application entry point."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv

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
from estimation.benchmark_manager import BENCHMARK_MANAGER
from estimation.calibration_manager import CALIBRATION_MANAGER
from estimation.environmental_estimator import ENVIRONMENTAL_ESTIMATOR
from estimation.methodology import GOOGLE_GEMINI_APPS_REFERENCE
from frontend.components import (
    apply_chart_theme,
    render_empty_state,
    render_estimation_badge,
    render_kpi_card,
    render_metric_with_bounds,
    render_page_header,
    render_pathway_summary_strip,
    render_reference_notice,
    render_section_heading,
    render_top_navigation,
    render_transparency_panel,
)
from frontend.styles import apply_theme
from integrations.gemini_client import GeminiClient, ProviderError
from storage.database import Database
from storage.repository import RequestRepository
from tracking.usage_tracker import (
    TrackedInference,
    build_failed_record,
    build_success_record,
)

PROJECT_ROOT = Path(__file__).parent

load_dotenv(PROJECT_ROOT / ".env")


@st.cache_resource
def get_repository() -> RequestRepository:
    """Create the local SQLite repository once per Streamlit server."""
    database = Database(PROJECT_ROOT / "data" / "carbonlens.db")
    database.initialize()

    return RequestRepository(database)


def initialize_session_state() -> None:
    """Create session variables only during the user's first app visit."""
    st.session_state.setdefault("last_record", None)
    st.session_state.setdefault("last_error", None)


def submit_prompt(
    prompt: str,
    model: str,
    repository: RequestRepository,
) -> None:
    """Call Gemini once, track the result, and persist safe metadata and hybrid estimation."""
    client = GeminiClient(api_key=os.getenv("GEMINI_API_KEY"))

    try:
        with st.spinner("Generating response with Gemini..."):
            provider_result, latency_ms = client.generate(
                prompt=prompt,
                model=model,
            )

        record = build_success_record(
            provider_result=provider_result,
            latency_ms=latency_ms,
            estimator=ENVIRONMENTAL_ESTIMATOR,
        )

        repository.save(record)

        st.session_state.last_record = record
        st.session_state.last_error = None

    except ProviderError as error:
        failed_record = build_failed_record(
            provider="google",
            model=model,
            error_category=error.category,
            error_message=str(error),
        )

        repository.save(failed_record)

        st.session_state.last_record = None
        st.session_state.last_error = str(error)


def render_result(record: TrackedInference) -> None:
    """Display the active-session response, observable telemetry, and hybrid environmental footprint."""
    st.divider()

    # Section A: Generated response
    render_section_heading(
        "Generated response",
        "Response content is displayed for this session only.",
    )
    with st.container(border=True):
        st.write(record.response_text)

    # Section B: Request performance (Observable API Telemetry)
    st.divider()
    render_section_heading(
        "Request performance",
        "Observable provider-reported token metadata and application-measured latency.",
    )
    latency_col, in_tok_col, out_tok_col, tot_tok_col = st.columns(4)

    with latency_col:
        latency_val = f"{record.latency_ms:.0f} ms" if record.latency_ms is not None else "Not reported"
        render_kpi_card(
            "Request latency",
            latency_val,
            "Application-side measurement",
            icon="schedule",
        )

    with in_tok_col:
        input_value = str(record.input_tokens) if record.input_tokens is not None else "Not reported"
        render_kpi_card(
            "Input tokens",
            input_value,
            "Provider-reported prompt size",
            icon="input",
        )

    with out_tok_col:
        output_value = str(record.output_tokens) if record.output_tokens is not None else "Not reported"
        render_kpi_card(
            "Output tokens",
            output_value,
            "Provider-reported completion size",
            icon="output",
        )

    with tot_tok_col:
        total_value = str(record.total_tokens) if record.total_tokens is not None else "Not reported"
        render_kpi_card(
            "Total tokens",
            total_value,
            "Total billable tokens processed",
            icon="token",
        )

    # Section C: Environmental Footprint of This Request
    st.divider()
    render_section_heading(
        "Environmental footprint of this request",
        "Dynamic estimation derived from provider tokens and independent research calibration.",
    )

    # Visible methodology badge
    render_estimation_badge(
        status=record.estimation_status or "unavailable",
        pathway=record.estimation_pathway,
    )

    # Contextual guidance banner
    if record.estimation_pathway == "research_proxy" or record.estimation_status == "research_proxy":
        st.caption(
            "ℹ️ **Research-based proxy estimate — not directly measured by Google.** "
            "Actual serving accelerators, cluster routing, dynamic batching, and electricity sourcing "
            "are not observable through the Gemini API."
        )
    elif record.estimation_pathway == "empirical" or record.estimation_status == "calibrated":
        st.caption(
            "✅ **Empirical hardware estimate.** Derived from direct physical hardware benchmark measurements."
        )

    # Render metric cards if energy is calculable
    if record.estimated_energy_wh is not None:
        energy_col, carbon_col, water_col = st.columns(3)
        with energy_col:
            range_str = (
                f"{record.energy_lower_bound_wh:.4f} – {record.energy_upper_bound_wh:.4f} Wh"
                if record.energy_lower_bound_wh is not None and record.energy_upper_bound_wh is not None
                else "N/A"
            )
            detail_label = (
                "Research-based proxy estimate"
                if record.estimation_pathway == "research_proxy"
                else "Empirical hardware model"
            )
            render_metric_with_bounds(
                "Estimated energy",
                f"{record.estimated_energy_wh:.4f} Wh",
                range_str,
                detail_label,
                icon="bolt",
            )

        with carbon_col:
            if record.estimated_carbon_gco2e is not None:
                c_range = (
                    f"{record.carbon_lower_bound_gco2e:.4f} – {record.carbon_upper_bound_gco2e:.4f} g"
                    if record.carbon_lower_bound_gco2e is not None and record.carbon_upper_bound_gco2e is not None
                    else "N/A"
                )
                render_metric_with_bounds(
                    "Operational carbon",
                    f"{record.estimated_carbon_gco2e:.4f} g CO₂e",
                    c_range,
                    "Calculated using documented electricity carbon intensity (436 g/kWh)",
                    icon="cloud",
                )
            else:
                render_kpi_card(
                    "Operational carbon",
                    "Unavailable",
                    "Insufficient environmental data for this estimate.",
                    icon="cloud",
                )

        with water_col:
            if record.estimated_water_ml is not None:
                w_range = (
                    f"{record.water_lower_bound_ml:.3f} – {record.water_upper_bound_ml:.3f} mL"
                    if record.water_lower_bound_ml is not None and record.water_upper_bound_ml is not None
                    else "N/A"
                )
                render_metric_with_bounds(
                    "Consumptive water",
                    f"{record.estimated_water_ml:.3f} mL",
                    w_range,
                    "Calculated using documented water-use assumptions (1.08 L/kWh)",
                    icon="water_drop",
                )
            else:
                render_kpi_card(
                    "Consumptive water",
                    "Unavailable",
                    "Insufficient environmental data for this estimate.",
                    icon="water_drop",
                )
    else:
        st.info(
            "Individual environmental estimate currently unavailable for this model. "
            "Published research benchmarks are provided below for context.",
            icon=":material/help_outline:",
        )

    # Section D: Published research benchmarks
    st.divider()
    render_section_heading(
        "Published environmental reference",
        "Independent population-level benchmarks from Google Research (Elsworth et al., 2025).",
    )
    ref_energy_col, ref_carbon_col, ref_water_col = st.columns(3)

    with ref_energy_col:
        render_kpi_card(
            "Published energy reference",
            f"{record.reference_energy_wh or 0.24:.2f} Wh",
            "Google Gemini Apps median prompt (May 2025)",
            icon="bolt",
        )

    with ref_carbon_col:
        render_kpi_card(
            "Published emissions reference",
            f"{record.reference_carbon_gco2e or 0.03:.2f} g CO₂e",
            "Reference benchmark, not request measurement",
            icon="eco",
        )

    with ref_water_col:
        render_kpi_card(
            "Published water reference",
            f"{record.reference_water_ml or 0.26:.2f} mL",
            "Median consumptive cooling water benchmark",
            icon="water_drop",
        )

    st.caption(
        ":material/info: These values represent published population-level reference measurements "
        "(Elsworth et al., 2025, arXiv:2508.15734). They are not direct measurements of this individual Gemini API request."
    )

    # Section E: Benchmark comparison
    st.divider()
    render_section_heading(
        "Benchmark comparison",
        "Contextual comparison between estimated footprint and Google's published baseline (0.24 Wh / 0.03 g CO₂e / 0.26 mL).",
    )
    if record.estimated_energy_wh is not None:
        comp_energy = BENCHMARK_MANAGER.compare_energy(record.estimated_energy_wh)
        comp_carbon = (
            BENCHMARK_MANAGER.compare_carbon(record.estimated_carbon_gco2e)
            if record.estimated_carbon_gco2e is not None
            else None
        )
        comp_water = (
            BENCHMARK_MANAGER.compare_water(record.estimated_water_ml)
            if record.estimated_water_ml is not None
            else None
        )

        cmp1, cmp2, cmp3 = st.columns(3)
        with cmp1:
            render_kpi_card(
                "Energy vs. Reference",
                f"{comp_energy.relative_difference_pct:+.1f}%",
                f"Diff: {record.estimated_energy_wh - comp_energy.reference_value:+.4f} Wh",
                icon="compare_arrows",
            )
        with cmp2:
            if comp_carbon:
                render_kpi_card(
                    "Carbon vs. Reference",
                    f"{comp_carbon.relative_difference_pct:+.1f}%",
                    f"Diff: {record.estimated_carbon_gco2e - comp_carbon.reference_value:+.4f} g",
                    icon="compare_arrows",
                )
        with cmp3:
            if comp_water:
                render_kpi_card(
                    "Water vs. Reference",
                    f"{comp_water.relative_difference_pct:+.1f}%",
                    f"Diff: {record.estimated_water_ml - comp_water.reference_value:+.3f} mL",
                    icon="compare_arrows",
                )

        st.caption(
            "⚠️ **Boundary comparability alert:** The Google benchmark represents a full-stack Gemini Apps median "
            "prompt with custom TPUs and fleet PUE (~1.10). This request uses a research-based proxy model. "
            "System boundaries, caching, and serving architectures are not directly identical."
        )
    else:
        st.info(
            "Published Gemini environmental benchmarks are available. "
            "Individual request comparison requires a valid environmental estimate.",
            icon=":material/compare:",
        )

    # Section F: Estimation Methodology Explorer
    with st.expander("🔍 How was this footprint estimated? (Methodology & Audit Explorer)"):
        st.markdown("### Estimation Breakdown & Equations")

        calib = CALIBRATION_MANAGER.get_calibration(record.model)
        c_in_str = f"{calib.input_coeff.central:.6f}" if calib and calib.input_coeff else "N/A"
        c_out_str = f"{calib.output_coeff.central:.6f}" if calib and calib.output_coeff else "N/A"
        ov_str = f"{calib.overhead.central:.6f}" if calib and calib.overhead else "0.0"

        st.markdown(
            f"""
            - **Selected Estimation Pathway:** `{record.estimation_pathway or 'Unavailable'}`
            - **Target Model:** `{record.model}`
            - **Actual Input Tokens ($T_{{\\text{{in}}}}$):** `{record.input_tokens or 0}`
            - **Actual Output Tokens ($T_{{\\text{{out}}}}$):** `{record.output_tokens or 0}`
            - **Calibrated Input Coefficient ($C_{{\\text{{in}}}}$):** `{c_in_str} Wh/token`
            - **Calibrated Output Coefficient ($C_{{\\text{{out}}}}$):** `{c_out_str} Wh/token`
            - **Fixed Query Overhead ($E_{{\\text{{overhead}}}}$):** `{ov_str} Wh`
            """
        )

        st.markdown(
            """
            #### Mathematical Formulas
            1. **Phase-Aware Energy Formula:**  
               $$E_{\\text{request}} = (T_{\\text{in}} \\cdot C_{\\text{in}}) + (T_{\\text{out}} \\cdot C_{\\text{out}}) + E_{\\text{overhead}}$$
            2. **Operational Carbon Emissions (Scope 2):**  
               $$\\text{Emissions (g CO}_2\\text{e)} = \\frac{E_{\\text{request}}}{1000} \\times \\text{PUE} \\times I_{\\text{grid}} (436\\text{ g CO}_2\\text{e/kWh})$$
            3. **Consumptive Cooling Water:**  
               $$\\text{Water (mL)} = \\frac{E_{\\text{request}}}{1000} \\times \\text{WUE} (1.08\\text{ L/kWh}) \\times 1000$$
            """
        )

        st.markdown(
            f"""
            - **Research Source:** {record.research_source or calib.source_publication if calib else 'Documented research'}
            - **Measurement Boundary:** {calib.measurement_boundary if calib else 'Datacenter IT Equipment with facility PUE (~1.10)'}
            - **Assumptions & Limitations:** {calib.assumptions if calib else 'Proxy parameters for cloud inference.'}
            """
        )

        st.json(
            {
                "request_id": record.request_id,
                "timestamp": record.timestamp.isoformat(),
                "provider": record.provider,
                "model": record.model,
                "status": record.status,
                "latency_ms": record.latency_ms,
                "input_tokens": record.input_tokens,
                "output_tokens": record.output_tokens,
                "total_tokens": record.total_tokens,
                "estimated_energy_wh": record.estimated_energy_wh,
                "energy_lower_bound_wh": record.energy_lower_bound_wh,
                "energy_upper_bound_wh": record.energy_upper_bound_wh,
                "estimated_carbon_gco2e": record.estimated_carbon_gco2e,
                "estimated_water_ml": record.estimated_water_ml,
                "estimation_status": record.estimation_status,
                "estimation_pathway": record.estimation_pathway,
                "calibration_id": record.calibration_id,
                "research_source": record.research_source,
                "carbon_intensity_source": record.carbon_intensity_source,
                "water_source": record.water_source,
                "methodology_version": record.methodology_version,
            }
        )


def get_filtered_dashboard_data(
    records: list[TrackedInference],
    key_prefix: str,
) -> tuple[pd.DataFrame, list[TrackedInference]]:
    """Render date/model filters and return matching dataframe and records."""
    dataframe = records_to_dataframe(records)

    if dataframe.empty:
        return dataframe, []

    timestamps = pd.to_datetime(
        dataframe["timestamp"],
        errors="coerce",
        utc=True,
    ).dropna()

    if timestamps.empty:
        return dataframe.iloc[0:0].copy(), []

    minimum_date = timestamps.min().date()
    maximum_date = timestamps.max().date()

    with st.container(border=True):
        filter_column, model_column, refresh_column = st.columns(
            [2, 2, 1],
            vertical_alignment="bottom",
        )

        with filter_column:
            selected_dates = st.date_input(
                "Time range",
                value=(minimum_date, maximum_date),
                min_value=minimum_date,
                max_value=maximum_date,
                key=f"{key_prefix}_date_range",
            )

        with model_column:
            models = sorted(dataframe["model"].dropna().unique().tolist())

            selected_model = st.selectbox(
                "Model",
                options=["All models", *models],
                key=f"{key_prefix}_model",
            )

        with refresh_column:
            if st.button(
                "Refresh",
                key=f"{key_prefix}_refresh",
                use_container_width=True,
            ):
                st.rerun()

    if (
        isinstance(selected_dates, (tuple, list))
        and len(selected_dates) == 2
    ):
        start_date, end_date = selected_dates
    else:
        start_date = selected_dates
        end_date = selected_dates

    filtered_dataframe = filter_history_dataframe(
        dataframe=dataframe,
        start_date=start_date,
        end_date=end_date,
        model=selected_model,
    )

    matching_ids = set(filtered_dataframe["request_id"].tolist())

    filtered_records = [
        record
        for record in records
        if record.request_id in matching_ids
    ]

    return filtered_dataframe, filtered_records


def render_overview_page(repository: RequestRepository) -> None:
    """Render the main sustainability analytics dashboard with unified environmental theme."""
    render_page_header(
        "Overview",
        "Monitor Gemini usage, latency, and hybrid environmental footprint analytics.",
    )

    records = repository.list_recent(limit=500)

    if not records:
        render_empty_state(
            "No request history yet",
            "Go to Analyze, submit a Gemini prompt, and CarbonLens will "
            "create your first local record.",
        )

        st.divider()
        render_section_heading(
            "Methodology",
            "How CarbonLens presents environmental context.",
        )
        render_reference_notice()
        return

    dataframe, filtered_records = get_filtered_dashboard_data(
        records=records,
        key_prefix="overview",
    )

    summary = history_summary(filtered_records) if filtered_records else history_summary([])

    total_carbon_display = (
        f"{summary.total_estimated_carbon_gco2e:.4f} g CO₂e"
        if summary.total_estimated_carbon_gco2e is not None
        else (
            f"{summary.published_reference_carbon_total_gco2e:.2f} g (Ref)"
            if summary.published_reference_carbon_total_gco2e is not None
            else "Unavailable"
        )
    )

    average_latency = (
        f"{summary.average_latency_ms:.0f} ms"
        if summary.average_latency_ms is not None
        else "Unavailable"
    )

    total_tokens_str = (
        f"{summary.total_tokens_count:,}"
        if summary.total_tokens_count > 0
        else "0"
    )

    # Top summary metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        render_kpi_card(
            "Recorded requests",
            str(summary.total_requests),
            f"{summary.successful_requests} successful",
            icon="database",
        )

    with col2:
        render_kpi_card(
            "Tokens processed",
            total_tokens_str,
            f"{summary.total_input_tokens:,} in / {summary.total_output_tokens:,} out",
            icon="token",
        )

    with col3:
        render_kpi_card(
            "Average latency",
            average_latency,
            "Successful requests only",
            icon="schedule",
        )

    with col4:
        carbon_label = "Total estimated CO₂e" if summary.total_estimated_carbon_gco2e is not None else "Published-reference CO₂e"
        render_kpi_card(
            carbon_label,
            total_carbon_display,
            f"{summary.proxy_estimates_count} proxy, {summary.calibrated_estimates_count} calibrated",
            icon="eco",
        )

    st.divider()

    # Analytical charts row 1: Emissions & Activity
    emissions_column, activity_column = st.columns(2, gap="large")

    daily_est_carbon = daily_estimated_emissions(dataframe)
    daily_ref_carbon = daily_reference_emissions(dataframe)
    daily_activity = daily_request_activity(dataframe)

    with emissions_column:
        with st.container(border=True):
            render_section_heading(
                "Operational emissions trend",
                "Daily operational CO₂e footprint derived from dynamic request estimations.",
            )
            plot_carbon = daily_est_carbon if not daily_est_carbon.empty else daily_ref_carbon
            val_col = "estimated_carbon_gco2e" if not daily_est_carbon.empty else "reference_carbon_gco2e"

            if plot_carbon.empty:
                render_empty_state(
                    "No emissions trend available",
                    "No eligible request records exist in this filter range.",
                )
            else:
                emissions_chart = px.bar(
                    plot_carbon,
                    x="date",
                    y=val_col,
                    labels={
                        "date": "Date",
                        val_col: "Total Emissions (g CO₂e)",
                    },
                    color_discrete_sequence=["#36C58A"],
                )

                emissions_chart = apply_chart_theme(emissions_chart)
                emissions_chart.update_traces(
                    marker={"line": {"color": "#83DDB4", "width": 1}},
                    opacity=0.95,
                    hovertemplate="<b>%{x|%d %b %Y}</b><br>Emissions: %{y:.4f} g CO₂e<extra></extra>",
                )
                emissions_chart.update_layout(
                    height=360,
                    showlegend=False,
                    bargap=0.28,
                    margin={"t": 28, "b": 56, "l": 64, "r": 24},
                )
                emissions_chart.update_xaxes(tickformat="%d %b", tickangle=-30, nticks=7)
                emissions_chart.update_yaxes(rangemode="tozero", tickformat=".3f", title_standoff=16)

                st.plotly_chart(
                    emissions_chart,
                    use_container_width=True,
                    theme=None,
                    config={"displayModeBar": True, "displaylogo": False, "responsive": True},
                    alt="Operational emissions by day.",
                )

    with activity_column:
        with st.container(border=True):
            render_section_heading(
                "Request activity",
                "Actual CarbonLens records created over time.",
            )
            if daily_activity.empty:
                render_empty_state(
                    "No activity data available",
                    "Generate a Gemini response to begin building activity history.",
                )
            else:
                activity_chart = px.line(
                    daily_activity,
                    x="date",
                    y="request_count",
                    markers=True,
                    labels={
                        "date": "Date",
                        "request_count": "Recorded requests",
                    },
                    color_discrete_sequence=["#83DDB4"],
                )

                activity_chart = apply_chart_theme(activity_chart)
                activity_chart.update_traces(
                    line={"color": "#83DDB4", "width": 3},
                    marker={
                        "color": "#36C58A",
                        "size": 8,
                        "line": {"color": "#0A1412", "width": 2},
                    },
                    fill="tozeroy",
                    fillcolor="rgba(54, 197, 138, 0.14)",
                    hovertemplate="<b>%{x|%d %b %Y}</b><br>Recorded requests: %{y:d}<extra></extra>",
                )
                activity_chart.update_layout(
                    height=360,
                    showlegend=False,
                    margin={"t": 28, "b": 56, "l": 64, "r": 24},
                )
                activity_chart.update_xaxes(tickformat="%d %b", tickangle=-30, nticks=7)
                activity_chart.update_yaxes(rangemode="tozero", nticks=6, tickformat="d", title_standoff=16)

                st.plotly_chart(
                    activity_chart,
                    use_container_width=True,
                    theme=None,
                    config={"displayModeBar": True, "displaylogo": False, "responsive": True},
                    alt="Recorded CarbonLens request activity by day.",
                )

    # Analytical charts row 2: Tokens vs Distribution
    tokens_col, dist_col = st.columns(2, gap="large")

    tokens_data = input_vs_output_tokens_data(dataframe)
    dist_data = proxy_vs_calibrated_distribution(dataframe)

    with tokens_col:
        with st.container(border=True):
            render_section_heading(
                "Token distribution profile",
                "Input prompt tokens versus generated output tokens.",
            )
            if tokens_data.empty:
                render_empty_state(
                    "No token data available",
                    "Generate responses with Gemini to analyze token distribution.",
                )
            else:
                scatter_chart = px.scatter(
                    tokens_data,
                    x="input_tokens",
                    y="output_tokens",
                    color="model",
                    labels={
                        "input_tokens": "Input Prompt Tokens",
                        "output_tokens": "Output Completion Tokens",
                        "model": "Model",
                    },
                    color_discrete_sequence=["#36C58A", "#38BDF8", "#F59E0B"],
                )
                scatter_chart = apply_chart_theme(scatter_chart)
                scatter_chart.update_traces(
                    marker={
                        "size": 9,
                        "opacity": 0.9,
                        "line": {"width": 1, "color": "rgba(10, 20, 18, 0.85)"},
                    },
                    hovertemplate=(
                        "<b>%{fullData.name}</b><br>"
                        "Input: %{x:,} tokens<br>"
                        "Output: %{y:,} tokens<extra></extra>"
                    ),
                )
                scatter_chart.update_layout(
                    height=372,
                    hovermode="closest",
                    margin={"t": 44, "b": 56, "l": 64, "r": 24},
                    legend={
                        "orientation": "h",
                        "yanchor": "bottom",
                        "y": 1.02,
                        "xanchor": "left",
                        "x": 0,
                        "title_text": "",
                    },
                )
                st.plotly_chart(
                    scatter_chart,
                    use_container_width=True,
                    theme=None,
                    config={"displayModeBar": True, "displaylogo": False, "responsive": True},
                    alt="Input tokens versus output tokens scatter plot.",
                )

    with dist_col:
        with st.container(border=True):
            render_section_heading(
                "Estimation pathway distribution",
                "Breakdown of recorded requests by empirical, research-proxy, or unavailable status.",
            )
            if dist_data.empty:
                render_empty_state(
                    "No distribution data available",
                    "Submit prompts to inspect estimation pathway distributions.",
                )
            else:
                pathway_colors = {
                    "Empirical / Calibrated": "#36C58A",
                    "Research-Based Proxy": "#38BDF8",
                    "Unavailable": "#64748B",
                }
                counts_lookup = dict(zip(dist_data["category"], dist_data["count"]))
                empirical_count = int(counts_lookup.get("Empirical / Calibrated", 0))
                proxy_count = int(counts_lookup.get("Research-Based Proxy", 0))
                unavailable_count = int(counts_lookup.get("Unavailable", 0))
                total_classified = empirical_count + proxy_count + unavailable_count

                pie_chart = px.pie(
                    dist_data,
                    names="category",
                    values="count",
                    color="category",
                    hole=0.64,
                    color_discrete_map=pathway_colors,
                    category_orders={
                        "category": [
                            "Empirical / Calibrated",
                            "Research-Based Proxy",
                            "Unavailable",
                        ]
                    },
                )
                pie_chart = apply_chart_theme(pie_chart)
                pie_chart.update_traces(
                    sort=False,
                    textposition="inside",
                    texttemplate="%{percent:.1%}",
                    insidetextorientation="horizontal",
                    textfont={"size": 12, "color": "#F8FAFC", "family": "Inter, sans-serif"},
                    marker={"line": {"color": "rgba(10, 20, 18, 0.92)", "width": 2.5}},
                    hovertemplate=(
                        "<b>%{label}</b><br>"
                        "Requests: %{value:,}<br>"
                        "Share: %{percent:.1%}<extra></extra>"
                    ),
                )
                pie_chart.update_layout(
                    height=278,
                    showlegend=True,
                    margin={"t": 12, "b": 46, "l": 16, "r": 16},
                    legend={
                        "orientation": "h",
                        "yanchor": "top",
                        "y": -0.04,
                        "xanchor": "center",
                        "x": 0.5,
                        "font": {"size": 12, "color": "#CBD5E1"},
                    },
                    annotations=[
                        {
                            "text": (
                                f"<b>{total_classified:,}</b><br>"
                                "<span style='font-size:11px;color:#9AAABC;'>Requests</span>"
                            ),
                            "x": 0.5,
                            "y": 0.5,
                            "font": {"size": 22, "color": "#F1F5F9", "family": "Inter, sans-serif"},
                            "showarrow": False,
                        }
                    ],
                )
                st.plotly_chart(
                    pie_chart,
                    use_container_width=True,
                    theme=None,
                    config={"displayModeBar": True, "displaylogo": False, "responsive": True},
                    alt="Estimation pathway distribution donut chart.",
                )
                render_pathway_summary_strip(
                    empirical_count=empirical_count,
                    proxy_count=proxy_count,
                    unavailable_count=unavailable_count,
                )

    st.divider()

    # Recent activity table and methodology
    recent_column, methodology_column = st.columns([3, 2])

    with recent_column:
        with st.container(border=True):
            render_section_heading(
                "Recent request activity",
                "Latest persisted metadata. Prompts and responses remain strictly local and private.",
            )
            if dataframe.empty:
                render_empty_state(
                    "No records in this range",
                    "Change the filters or generate another response.",
                )
            else:
                recent_columns = [
                    "timestamp",
                    "model",
                    "status",
                    "total_tokens",
                    "estimated_energy_wh",
                    "estimated_carbon_gco2e",
                    "estimation_pathway",
                ]
                recent_dataframe = dataframe[recent_columns].head(5).copy()
                recent_dataframe["status"] = recent_dataframe["status"].str.title()
                recent_dataframe["estimation_pathway"] = (
                    recent_dataframe["estimation_pathway"].fillna("Unavailable").str.replace("_", " ").str.title()
                )

                st.dataframe(
                    recent_dataframe,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "timestamp": st.column_config.DatetimeColumn(
                            "Timestamp",
                            format="D MMM YYYY, h:mm a",
                            width="medium",
                        ),
                        "model": st.column_config.TextColumn(
                            "Model",
                            width="medium",
                        ),
                        "status": st.column_config.TextColumn(
                            "Status",
                            width="small",
                        ),
                        "total_tokens": st.column_config.NumberColumn(
                            "Tokens",
                            format="%,d",
                            width="small",
                        ),
                        "estimated_energy_wh": st.column_config.NumberColumn(
                            "Energy (Wh)",
                            format="%.4f Wh",
                            width="small",
                        ),
                        "estimated_carbon_gco2e": st.column_config.NumberColumn(
                            "CO₂e (g)",
                            format="%.4f g",
                            width="small",
                        ),
                        "estimation_pathway": st.column_config.TextColumn(
                            "Pathway",
                            width="medium",
                        ),
                    },
                    alt="Five most recent CarbonLens request metadata records.",
                )

    with methodology_column:
        with st.container(border=True):
            render_section_heading(
                "Methodology insight",
                "Why values are labelled as published references or research proxies.",
            )
            render_reference_notice()


def render_analyze_page(repository: RequestRepository) -> None:
    """Render the Gemini prompt-to-response workflow."""
    render_page_header(
        "Analyze",
        "Run a Gemini prompt and inspect its available inference metadata and hybrid environmental footprint.",
    )

    analysis_column, reference_column = st.columns([7, 4], gap="large")

    with analysis_column:
        with st.container(border=True):
            render_section_heading(
                "Prompt workspace",
                "CarbonLens sends a request only when you select Generate response.",
            )

            model = st.selectbox(
                "Gemini model",
                options=[
                    "gemini-3.5-flash-lite",
                    "gemini-2.5-flash",
                    "gemini-1.5-flash",
                    "gemini-1.5-pro",
                ],
                help="Select the Gemini generation model.",
            )

            prompt = st.text_area(
                "Prompt",
                placeholder="Ask a question or describe a task...",
                height=220,
                max_chars=20_000,
            )

            submitted = st.button(
                "Generate response",
                type="primary",
                icon=":material/arrow_forward:",
                use_container_width=True,
            )

            if submitted:
                if not prompt.strip():
                    st.warning("Enter a prompt before generating a response.")

                elif not os.getenv("GEMINI_API_KEY"):
                    st.error(
                        "GEMINI_API_KEY is not configured. "
                        "Add it to a local .env file and restart Streamlit."
                    )

                else:
                    submit_prompt(
                        prompt=prompt.strip(),
                        model=model,
                        repository=repository,
                    )

    with reference_column:
        with st.container(border=True):
            render_section_heading(
                "Environmental context",
                "Published reference benchmarks from Google Research.",
            )

            render_kpi_card(
                "Published energy reference",
                f"{GOOGLE_GEMINI_APPS_REFERENCE.energy_wh:.2f} Wh",
                "Google Gemini Apps median prompt (May 2025)",
                icon="bolt",
            )

            render_kpi_card(
                "Published emissions reference",
                f"{GOOGLE_GEMINI_APPS_REFERENCE.carbon_gco2e:.2f} g CO₂e",
                "Reference benchmark, not request measurement",
                icon="eco",
            )

            render_kpi_card(
                "Published water reference",
                f"{GOOGLE_GEMINI_APPS_REFERENCE.water_ml:.2f} mL",
                "Median consumptive cooling water benchmark",
                icon="water_drop",
            )

            # Transparency panel
            calib = CALIBRATION_MANAGER.get_calibration(model)
            pathway_name = calib.estimation_pathway if calib else "none"
            hardware_desc = calib.hardware_config if calib else "Undisclosed"

            render_transparency_panel(
                model=model,
                pathway=pathway_name,
                hardware_repr=hardware_desc,
                is_telemetry_exposed=False,
            )
            render_reference_notice()

    if st.session_state.last_error:
        st.error(st.session_state.last_error)

    if st.session_state.last_record:
        render_result(st.session_state.last_record)


def render_local_data_controls(repository: RequestRepository) -> None:
    """Render the confirmation flow for clearing local metadata."""
    st.divider()
    render_section_heading(
        "Local data controls",
        "Clearing history permanently removes locally stored request metadata.",
    )

    confirmed = st.checkbox(
        "I understand that clearing local history cannot be undone.",
        key="clear_history_confirmation",
    )

    if st.button(
        "Clear local history",
        disabled=not confirmed,
    ):
        repository.clear_all()
        st.session_state.last_record = None
        st.success("Local history cleared.")
        st.rerun()


def render_history_page(repository: RequestRepository) -> None:
    """Render filtered request history and safe record details."""
    render_page_header(
        "History",
        "Review locally persisted request metadata, hybrid estimation status, and reference context.",
    )

    records = repository.list_recent(limit=500)

    if not records:
        render_empty_state(
            "No history available",
            "Generate a Gemini response from Analyze to create the first record.",
        )
        return

    dataframe, filtered_records = get_filtered_dashboard_data(
        records=records,
        key_prefix="history",
    )

    if dataframe.empty:
        render_empty_state(
            "No matching records",
            "Change the selected date range or model filter.",
        )
        render_local_data_controls(repository)
        return

    render_section_heading(
        "Request history",
        "Only metadata is stored. Prompts and generated responses remain private.",
    )

    history_columns = [
        "timestamp",
        "provider",
        "model",
        "status",
        "input_tokens",
        "output_tokens",
        "total_tokens",
        "latency_ms",
        "estimated_energy_wh",
        "estimated_carbon_gco2e",
        "estimation_pathway",
    ]

    history_dataframe = dataframe[history_columns].copy()
    history_dataframe["status"] = history_dataframe["status"].str.title()
    history_dataframe["estimation_pathway"] = (
        history_dataframe["estimation_pathway"].fillna("Unavailable").str.replace("_", " ").str.title()
    )

    st.dataframe(
        history_dataframe,
        use_container_width=True,
        hide_index=True,
        column_config={
            "timestamp": st.column_config.DatetimeColumn(
                "Timestamp",
                format="D MMM YYYY, h:mm a",
                width="medium",
            ),
            "provider": st.column_config.TextColumn("Provider", width="small"),
            "model": st.column_config.TextColumn("Model", width="medium"),
            "status": st.column_config.TextColumn("Status", width="small"),
            "input_tokens": st.column_config.NumberColumn(
                "Input tokens",
                format="%,d",
                width="small",
            ),
            "output_tokens": st.column_config.NumberColumn(
                "Output tokens",
                format="%,d",
                width="small",
            ),
            "total_tokens": st.column_config.NumberColumn(
                "Total tokens",
                format="%,d",
                width="small",
            ),
            "latency_ms": st.column_config.NumberColumn(
                "Latency",
                format="%.0f ms",
                width="small",
            ),
            "estimated_energy_wh": st.column_config.NumberColumn(
                "Energy (Wh)",
                format="%.4f Wh",
                width="small",
            ),
            "estimated_carbon_gco2e": st.column_config.NumberColumn(
                "CO₂e (g)",
                format="%.4f g",
                width="small",
            ),
            "estimation_pathway": st.column_config.TextColumn(
                "Estimation Pathway",
                width="medium",
            ),
        },
        alt="Filtered CarbonLens request metadata history.",
    )

    st.divider()
    render_section_heading(
        "Request details",
        "Inspect safe metadata for one stored request.",
    )

    records_by_id = {
        record.request_id: record
        for record in filtered_records
    }

    selected_request_id = st.selectbox(
        "Select a stored request",
        options=list(records_by_id.keys()),
        format_func=lambda request_id: (
            f"{records_by_id[request_id].timestamp.strftime('%Y-%m-%d %H:%M')} "
            f"— {records_by_id[request_id].model} "
            f"— {request_id[:8]}"
        ),
    )

    selected_record = records_by_id[selected_request_id]

    with st.container(border=True):
        render_section_heading(
            "Request overview",
            "Identity and serving details for the selected local record.",
        )
        st.caption("REQUEST ID")
        st.code(selected_record.request_id, language=None)

        provider_column, model_column, status_column = st.columns(3)

        with provider_column:
            render_kpi_card(
                "Provider",
                selected_record.provider,
                "Inference provider",
                icon="cloud",
            )

        with model_column:
            render_kpi_card(
                "Model",
                selected_record.model,
                "Selected generation model",
                icon="memory",
            )

        with status_column:
            render_kpi_card(
                "Status",
                selected_record.status.title(),
                "Persisted request outcome",
                icon="check_circle",
            )

        st.caption(f"Recorded {selected_record.timestamp.isoformat()}")

    st.divider()
    render_section_heading(
        "Usage analytics",
        "Provider-reported token metadata and application-side latency.",
    )
    input_column, output_column, total_column, latency_column = st.columns(4)

    with input_column:
        render_kpi_card(
            "Input tokens",
            str(selected_record.input_tokens)
            if selected_record.input_tokens is not None
            else "Not reported",
            "Provider-reported prompt tokens",
            icon="input",
        )

    with output_column:
        render_kpi_card(
            "Output tokens",
            str(selected_record.output_tokens)
            if selected_record.output_tokens is not None
            else "Not reported",
            "Provider-reported completion tokens",
            icon="output",
        )

    with total_column:
        render_kpi_card(
            "Total tokens",
            str(selected_record.total_tokens)
            if selected_record.total_tokens is not None
            else "Not reported",
            "Total tokens processed",
            icon="token",
        )

    with latency_column:
        render_kpi_card(
            "Request latency",
            f"{selected_record.latency_ms:.0f} ms"
            if selected_record.latency_ms is not None
            else "Not reported",
            "Application-side measurement",
            icon="schedule",
        )

    st.divider()
    render_section_heading(
        "Environmental information",
        "Estimated request footprint alongside published reference benchmarks.",
    )

    if selected_record.estimated_energy_wh is not None:
        est_e_col, est_c_col, est_w_col = st.columns(3)
        with est_e_col:
            render_kpi_card(
                "Estimated energy",
                f"{selected_record.estimated_energy_wh:.4f} Wh",
                f"Pathway: {selected_record.estimation_pathway or 'proxy'}",
                icon="bolt",
            )
        with est_c_col:
            render_kpi_card(
                "Estimated carbon",
                f"{selected_record.estimated_carbon_gco2e:.4f} g CO₂e"
                if selected_record.estimated_carbon_gco2e is not None
                else "Unavailable",
                selected_record.carbon_intensity_source or "Grid average factor",
                icon="eco",
            )
        with est_w_col:
            render_kpi_card(
                "Estimated water",
                f"{selected_record.estimated_water_ml:.3f} mL"
                if selected_record.estimated_water_ml is not None
                else "Unavailable",
                selected_record.water_source or "Consumptive cooling factor",
                icon="water_drop",
            )
    else:
        st.info(
            "Individual environmental footprint was not calculated for this request: "
            f"'{selected_record.model}' lacks provider-side hardware energy telemetry.",
            icon=":material/info:",
        )

    energy_column, emissions_column, water_column = st.columns(3)

    with energy_column:
        render_kpi_card(
            "Published energy reference",
            f"{selected_record.reference_energy_wh:.2f} Wh"
            if selected_record.reference_energy_wh is not None
            else "Unavailable",
            "Published benchmark, not request measurement",
            icon="bolt",
        )

    with emissions_column:
        render_kpi_card(
            "Published emissions reference",
            f"{selected_record.reference_carbon_gco2e:.2f} g CO₂e"
            if selected_record.reference_carbon_gco2e is not None
            else "Unavailable",
            "Published benchmark, not request measurement",
            icon="eco",
        )

    with water_column:
        render_kpi_card(
            "Published water reference",
            f"{selected_record.reference_water_ml or 0.26:.2f} mL",
            "Published benchmark, not request measurement",
            icon="water_drop",
        )

    st.caption(f"Method: {selected_record.estimation_method or 'Unavailable'}")
    st.caption(f"Estimation Pathway: {selected_record.estimation_pathway or 'Unavailable'}")
    st.caption(f"Estimation Status: {selected_record.estimation_status or 'Unavailable'}")

    with st.expander("Technical metadata"):
        st.json(
            {
                "request_id": selected_record.request_id,
                "timestamp": selected_record.timestamp.isoformat(),
                "provider": selected_record.provider,
                "model": selected_record.model,
                "status": selected_record.status,
                "input_tokens": selected_record.input_tokens,
                "output_tokens": selected_record.output_tokens,
                "total_tokens": selected_record.total_tokens,
                "latency_ms": selected_record.latency_ms,
                "provider_request_id": selected_record.provider_request_id,
                "reference_energy_wh": selected_record.reference_energy_wh,
                "reference_carbon_gco2e": selected_record.reference_carbon_gco2e,
                "reference_water_ml": selected_record.reference_water_ml,
                "estimated_energy_wh": selected_record.estimated_energy_wh,
                "estimated_carbon_gco2e": selected_record.estimated_carbon_gco2e,
                "estimated_water_ml": selected_record.estimated_water_ml,
                "estimation_status": selected_record.estimation_status,
                "estimation_pathway": selected_record.estimation_pathway,
                "calibration_id": selected_record.calibration_id,
                "research_source": selected_record.research_source,
                "carbon_intensity_source": selected_record.carbon_intensity_source,
                "water_source": selected_record.water_source,
                "methodology_version": selected_record.methodology_version,
                "estimation_method": selected_record.estimation_method,
                "estimation_classification": selected_record.estimation_classification,
                "estimation_note": selected_record.estimation_note,
                "error_category": selected_record.error_category,
                "error_message": selected_record.error_message,
            }
        )

    render_local_data_controls(repository)


def main() -> None:
    """Configure and render CarbonLens."""
    st.set_page_config(
        page_title="CarbonLens",
        page_icon="◌",
        layout="wide",
        initial_sidebar_state="collapsed",
    )

    apply_theme()
    initialize_session_state()

    repository = get_repository()
    page = render_top_navigation()

    if page == "Overview":
        render_overview_page(repository)

    elif page == "Analyze":
        render_analyze_page(repository)

    else:
        render_history_page(repository)


if __name__ == "__main__":
    main()
