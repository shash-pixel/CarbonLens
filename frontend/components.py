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


def render_top_navigation(default_page: str = "Overview") -> str:
    """Render the horizontal top navigation bar and return the active destination."""
    with st.container(
        border=True,
        key="carbon_navbar",
        horizontal=True,
        horizontal_alignment="distribute",
        vertical_alignment="center",
        wrap=True,
        gap="medium",
    ):
        st.markdown(
            """
            <div class="carbon-brand">
                <div class="carbon-brand-mark" aria-hidden="true">
                    <svg width="24" height="24" viewBox="0 0 24 24" fill="none"
                         xmlns="http://www.w3.org/2000/svg">
                        <path d="M19.5 4.5C13.2 4.5 7.4 7.3 5.2 12.6C4.4 14.5 4.6 16.9 6.1 18.4C7.6 19.9 10 20.1 11.9 19.3C17.2 17.1 19.5 11.3 19.5 4.5Z"
                              fill="rgba(54, 197, 138, 0.16)"
                              stroke="#83DDB4"
                              stroke-width="1.75"
                              stroke-linecap="round"
                              stroke-linejoin="round"/>
                        <path d="M5.5 19L11.2 13.3L13.1 14.9L16.5 9.5"
                              stroke="#36C58A"
                              stroke-width="1.75"
                              stroke-linecap="round"
                              stroke-linejoin="round"/>
                    </svg>
                </div>
                <div class="carbon-brand-text">
                    <div class="carbon-brand-title">CarbonLens</div>
                    <div class="carbon-brand-sub">Environmental Intelligence</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
            width="content",
        )

        selected = st.segmented_control(
            "Navigation",
            options=list(NAVIGATION_LABELS),
            format_func=lambda option: NAVIGATION_LABELS[option],
            selection_mode="single",
            default=default_page,
            required=True,
            label_visibility="collapsed",
            key="carbonlens_active_page",
            width="content",
            wrap=True,
        )

    return str(selected or default_page)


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
    """Apply the CarbonLens glassmorphic visual system to a Plotly figure."""
    is_pie = any(getattr(trace, "type", None) == "pie" for trace in figure.data)

    if is_pie:
        figure.update_layout(
            paper_bgcolor="rgba(0, 0, 0, 0)",
            plot_bgcolor="rgba(0, 0, 0, 0)",
            font={"color": "#F1F5F9", "family": "Inter, Manrope, sans-serif"},
            hoverlabel={
                "bgcolor": "rgba(10, 20, 18, 0.94)",
                "bordercolor": "rgba(131, 221, 180, 0.30)",
                "font": {"color": "#F1F5F9", "size": 13},
            },
            legend={
                "font": {"color": "#CBD5E1", "size": 12},
                "orientation": "h",
                "yanchor": "top",
                "y": -0.06,
                "xanchor": "center",
                "x": 0.5,
            },
            margin={"l": 20, "r": 20, "t": 16, "b": 52},
            hovermode="closest",
        )
        return figure

    figure.update_layout(
        paper_bgcolor="rgba(0, 0, 0, 0)",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        font={"color": "#F1F5F9", "family": "Inter, Manrope, sans-serif"},
        hoverlabel={
            "bgcolor": "rgba(10, 20, 18, 0.94)",
            "bordercolor": "rgba(131, 221, 180, 0.30)",
            "font": {"color": "#F1F5F9", "size": 13},
        },
        legend={
            "font": {"color": "#CBD5E1", "size": 12},
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0,
        },
        margin={"l": 64, "r": 28, "t": 36, "b": 56},
        hovermode="x unified",
    )

    figure.update_xaxes(
        showgrid=False,
        linecolor="rgba(255, 255, 255, 0.14)",
        automargin=True,
        tickfont={"color": "#9AAABC", "size": 12},
        title_font={"color": "#CBD5E1", "size": 13},
        title_standoff=14,
        zeroline=False,
    )

    figure.update_yaxes(
        gridcolor="rgba(255, 255, 255, 0.08)",
        griddash="dot",
        gridwidth=1,
        linecolor="rgba(255, 255, 255, 0.14)",
        tickfont={"color": "#9AAABC", "size": 12},
        title_font={"color": "#CBD5E1", "size": 13},
        title_standoff=14,
        zeroline=False,
        automargin=True,
    )

    return figure


def render_pathway_summary_strip(
    empirical_count: int,
    proxy_count: int,
    unavailable_count: int,
) -> None:
    """Render a three-column pathway count and share summary strip."""
    total = empirical_count + proxy_count + unavailable_count
    items = [
        ("Empirical", empirical_count, "#36C58A"),
        ("Research Proxy", proxy_count, "#38BDF8"),
        ("Unavailable", unavailable_count, "#64748B"),
    ]
    pills_html = []
    for label, count, color in items:
        pct = (count / total * 100.0) if total > 0 else 0.0
        pills_html.append(
            f'<div class="pathway-pill">'
            f'<div class="pathway-pill-header">'
            f'<span class="pathway-pill-dot" style="background:{color};"></span>'
            f'<span>{label}</span>'
            f'</div>'
            f'<div class="pathway-pill-value">{count:,}</div>'
            f'<div class="pathway-pill-share">{pct:.1f}% of requests</div>'
            f'</div>'
        )

    st.markdown(
        f'<div class="pathway-pill-grid">{"".join(pills_html)}</div>',
        unsafe_allow_html=True,
    )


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
