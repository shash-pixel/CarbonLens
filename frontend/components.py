"""Reusable Streamlit components for CarbonLens."""

from __future__ import annotations

from typing import Any

import streamlit as st

from estimation.methodology import GOOGLE_GEMINI_APPS_REFERENCE

NAVIGATION_LABELS = {
    "Overview": ":material/dashboard: Overview",
    "Analyze": ":material/insights: Analyze",
    "History": ":material/history: History",
}


def render_brand() -> None:
    """Render CarbonLens branding inside the sidebar."""
    st.sidebar.title("CarbonLens")
    st.sidebar.caption(":material/eco: Environmental intelligence")
    st.sidebar.caption("Hybrid LLM environmental estimation")


def render_sidebar_navigation() -> str:
    """Render sidebar navigation and return the selected destination."""
    render_brand()
    st.sidebar.divider()
    st.sidebar.caption("WORKSPACE")

    page = st.sidebar.radio(
        "Navigation",
        options=list(NAVIGATION_LABELS),
        format_func=lambda option: NAVIGATION_LABELS[option],
        label_visibility="collapsed",
    )

    st.sidebar.divider()
    st.sidebar.caption("CARBONLENS PHILOSOPHY")
    st.sidebar.caption(
        "Measure what is observable. "
        "Estimate what is defensible. "
        "Disclose what is unknown."
    )

    return page


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent page title, product label, and subtitle."""
    st.caption(":material/eco: CARBONLENS WORKSPACE")
    st.title(title)
    st.caption(subtitle)


def render_estimation_badge(status: str, pathway: str | None = None) -> None:
    """Render a prominent, clean status pill badge identifying the estimation methodology."""
    p_norm = (pathway or "").lower()
    s_norm = (status or "").lower()

    if p_norm == "empirical" or s_norm == "calibrated":
        st.markdown(
            """
            <div style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px;
                        border-radius: 9999px; background: rgba(54, 197, 138, 0.16);
                        border: 1px solid rgba(54, 197, 138, 0.40); color: #83DDB4;
                        font-size: 0.82rem; font-weight: 600; letter-spacing: 0.04em;">
                <span>●</span> EMPIRICAL / CALIBRATED ESTIMATE
            </div>
            """,
            unsafe_allow_html=True,
        )
    elif p_norm == "research_proxy" or s_norm == "research_proxy":
        st.markdown(
            """
            <div style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px;
                        border-radius: 9999px; background: rgba(56, 189, 248, 0.16);
                        border: 1px solid rgba(56, 189, 248, 0.40); color: #7DD3FC;
                        font-size: 0.82rem; font-weight: 600; letter-spacing: 0.04em;">
                <span>●</span> RESEARCH-BASED PROXY ESTIMATE
            </div>
            """,
            unsafe_allow_html=True,
        )
    elif s_norm == "partial":
        st.markdown(
            """
            <div style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px;
                        border-radius: 9999px; background: rgba(251, 191, 36, 0.16);
                        border: 1px solid rgba(251, 191, 36, 0.40); color: #FDE68A;
                        font-size: 0.82rem; font-weight: 600; letter-spacing: 0.04em;">
                <span>●</span> PARTIAL ESTIMATE
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            """
            <div style="display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px;
                        border-radius: 9999px; background: rgba(148, 163, 184, 0.16);
                        border: 1px solid rgba(148, 163, 184, 0.40); color: #CBD5E1;
                        font-size: 0.82rem; font-weight: 600; letter-spacing: 0.04em;">
                <span>○</span> ESTIMATE UNAVAILABLE
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_transparency_panel(
    model: str,
    pathway: str,
    hardware_repr: str,
    is_telemetry_exposed: bool = False,
) -> None:
    """Render a compact calibration and observability transparency summary."""
    with st.container(border=True):
        st.markdown(f"**Model:** `{model}`")
        if pathway == "empirical":
            st.caption("🔬 **Estimation Pathway:** Empirical / Calibrated")
            st.caption(f"⚙️ **Hardware Basis:** {hardware_repr}")
            st.caption("📡 **Direct Telemetry:** Verified hardware benchmark")
        elif pathway == "research_proxy":
            st.caption("📊 **Estimation Pathway:** Research-Based Proxy")
            st.caption(f"⚙️ **Hardware Basis:** {hardware_repr}")
            st.caption("📡 **Direct Telemetry:** Unobservable through Gemini API")
        else:
            st.caption("⚠️ **Estimation Pathway:** Unavailable")
            st.caption("⚙️ **Hardware Basis:** Undisclosed by provider")
            st.caption("📡 **Direct Telemetry:** Not exposed by API")


def render_kpi_card(
    label: str,
    value: str,
    detail: str,
    *,
    icon: str | None = None,
    accent_color: str | None = None,
) -> None:
    """Render a consistent dashboard KPI using native Streamlit elements."""
    del accent_color

    metric_label = (
        f":material/{icon}: {label}"
        if icon is not None
        else label
    )

    with st.container(border=True):
        st.metric(
            metric_label,
            value,
            border=False,
        )
        st.caption(detail)


def render_metric_with_bounds(
    label: str,
    value: str,
    range_str: str,
    detail: str,
    *,
    icon: str | None = None,
) -> None:
    """Render an environmental metric with its low-central-high uncertainty range."""
    metric_label = f":material/{icon}: {label}" if icon else label

    with st.container(border=True):
        st.metric(metric_label, value, border=False)
        st.caption(f"**Uncertainty range:** `{range_str}`")
        st.caption(detail)


def render_section_heading(title: str, subtitle: str) -> None:
    """Render a consistent hierarchy for a dashboard section."""
    st.subheader(title)
    st.caption(subtitle)


def render_empty_state(title: str, message: str) -> None:
    """Render a clear empty state with appropriate environmental context."""
    st.info(message, icon=":material/eco:", title=title)


def apply_chart_theme(figure: Any) -> Any:
    """Apply the CarbonLens visual system to a Plotly figure."""
    figure.update_layout(
        paper_bgcolor="#111D29",
        plot_bgcolor="#111D29",
        font={"color": "#F1F5F9", "family": "Inter, Manrope, sans-serif"},
        hoverlabel={
            "bgcolor": "#162433",
            "bordercolor": "#263747",
            "font": {"color": "#F1F5F9", "size": 13},
        },
        legend={
            "font": {"color": "#9AAABC", "size": 12},
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0,
        },
        margin={"l": 72, "r": 36, "t": 32, "b": 68},
        hovermode="x unified",
    )

    figure.update_xaxes(
        showgrid=False,
        linecolor="#263747",
        automargin=True,
        tickfont={"color": "#9AAABC", "size": 12},
        title_font={"color": "#9AAABC", "size": 13},
        title_standoff=14,
        zeroline=False,
    )

    figure.update_yaxes(
        gridcolor="rgba(38, 55, 71, 0.55)",
        griddash="dot",
        gridwidth=1,
        linecolor="#263747",
        tickfont={"color": "#9AAABC", "size": 12},
        title_font={"color": "#9AAABC", "size": 13},
        title_standoff=14,
        zeroline=False,
        automargin=True,
    )

    return figure


def render_reference_notice() -> None:
    """Display the benchmark methodology explanation without overclaiming."""
    st.info(
        (
            "Based on Google's published median Gemini Apps text-prompt "
            "benchmark from May 2025 (Energy: 0.24 Wh, Emissions: 0.03 g CO₂e, "
            "Water: 0.26 mL). Actual impact differs because the serving "
            "accelerators, cluster routing, dynamic batching, and electricity "
            "sources behind the Gemini API are not directly observable."
        ),
        icon=":material/info:",
        title="Reference, not measurement",
    )
    st.caption(f"Method: {GOOGLE_GEMINI_APPS_REFERENCE.method_name}")
    st.caption("Citation: Elsworth et al. (2025), arXiv:2508.15734")
