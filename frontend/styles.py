"""Shared Streamlit styling for CarbonLens."""

import base64
from pathlib import Path
from textwrap import dedent

import streamlit as st


def apply_theme() -> None:
    """Apply the premium dark CarbonLens dashboard design system."""
    st.markdown(
        dedent(
            """
            <style>
                :root {
                    --carbon-bg: #080F17;
                    --carbon-sidebar: #0D1722;
                    --carbon-surface: #111D29;
                    --carbon-surface-raised: #162433;
                    --carbon-border: #263747;
                    --carbon-text: #F1F5F9;
                    --carbon-text-secondary: #9AAABC;
                    --carbon-text-muted: #718096;
                    --carbon-accent: #36C58A;
                    --carbon-accent-soft: #83DDB4;
                }

                .stApp,
                [data-testid="stAppViewContainer"] {
                    background: var(--carbon-bg);
                    color: var(--carbon-text);
                }

                [data-testid="stMainBlockContainer"] {
                    max-width: 1540px;
                    padding: 2rem 2.35rem 2.75rem;
                }

                [data-testid="stSidebar"] {
                    background: var(--carbon-sidebar);
                    border-right: 1px solid var(--carbon-border);
                }

                [data-testid="stSidebar"] > div:first-child {
                    padding: 1.65rem 1rem;
                }

                h1, h2, h3, p, span, label, button, input, textarea {
                    font-family: Inter, Manrope, "Segoe UI", sans-serif;
                }

                h1 {
                    color: var(--carbon-text);
                    font-size: 2rem !important;
                    font-weight: 650 !important;
                    letter-spacing: -0.035em;
                    margin-bottom: 0.2rem !important;
                }

                h2, h3 {
                    color: var(--carbon-text);
                    font-weight: 600 !important;
                    letter-spacing: -0.02em;
                }

                [data-testid="stCaptionContainer"] {
                    color: var(--carbon-text-secondary);
                }

                [data-testid="stMetric"],
                [data-testid="stVerticalBlockBorderWrapper"] {
                    background: var(--carbon-surface);
                    border: 1px solid var(--carbon-border);
                    border-radius: 12px;
                }

                [data-testid="stMetric"] {
                    min-height: 120px;
                    padding: 1.1rem 1.2rem;
                }

                [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stMetric"] {
                    background: transparent;
                    border: 0;
                    min-height: auto;
                    padding: 0;
                }

                [data-testid="stMetricLabel"] {
                    color: var(--carbon-text-secondary);
                    font-size: 0.82rem;
                    font-weight: 550;
                }

                [data-testid="stMetricValue"] {
                    color: var(--carbon-text);
                    font-weight: 650;
                    letter-spacing: -0.035em;
                }

                .stButton > button {
                    min-height: 2.65rem;
                    border-radius: 8px;
                    border: 1px solid var(--carbon-border);
                    font-weight: 600;
                    transition: background-color 160ms ease, border-color 160ms ease,
                        transform 160ms ease;
                }

                .stButton > button:hover {
                    border-color: #3C5264;
                    transform: translateY(-1px);
                }

                .stButton > button[kind="primary"] {
                    background: var(--carbon-accent);
                    border-color: var(--carbon-accent);
                    color: #07120E;
                }

                .stButton > button[kind="primary"]:hover {
                    background: var(--carbon-accent-soft);
                    border-color: var(--carbon-accent-soft);
                    color: #07120E;
                }

                [data-baseweb="select"] > div,
                [data-baseweb="input"] > div,
                [data-baseweb="textarea"] > div {
                    background: var(--carbon-surface-raised) !important;
                    border-color: var(--carbon-border) !important;
                    border-radius: 8px !important;
                    color: var(--carbon-text) !important;
                }

                textarea, input {
                    color: var(--carbon-text) !important;
                }

                [data-testid="stDataFrame"] {
                    border: 1px solid var(--carbon-border);
                    border-radius: 10px;
                    overflow: hidden;
                }

                [data-testid="stDataFrame"] [role="columnheader"] {
                    background: #162433;
                    color: var(--carbon-text-secondary);
                    font-size: 0.76rem;
                    font-weight: 650;
                    letter-spacing: 0.02em;
                }

                [data-testid="stDataFrame"] [role="gridcell"] {
                    border-bottom-color: #1D2C39;
                }

                [data-testid="stExpander"] {
                    background: var(--carbon-surface);
                    border: 1px solid var(--carbon-border);
                    border-radius: 10px;
                }

                [data-testid="stAlert"] {
                    border-radius: 10px;
                    border: 1px solid var(--carbon-border);
                }

                [data-testid="stDivider"] {
                    border-color: var(--carbon-border);
                    margin: 1.75rem 0;
                }

                [data-testid="stSidebar"] [role="radiogroup"] label {
                    border-left: 2px solid transparent;
                    border-radius: 8px;
                    margin: 0.2rem 0;
                    padding: 0.48rem 0.5rem;
                }

                [data-testid="stSidebar"] [role="radiogroup"] label:hover {
                    background: #162433;
                }

                [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
                    background: #162433;
                    border-left-color: var(--carbon-accent);
                    color: var(--carbon-text);
                }

                [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {
                    color: var(--carbon-accent-soft);
                    font-weight: 650;
                }

                @media (max-width: 780px) {
                    [data-testid="stMainBlockContainer"] {
                        padding: 1.4rem 1rem 2rem;
                    }

                    h1 {
                        font-size: 1.7rem !important;
                    }

                    [data-testid="stMetric"] {
                        min-height: auto;
                    }
                }
            </style>
            """
        ),
        unsafe_allow_html=True,
    )


@st.cache_data
def _build_overview_background_css() -> str:
    """Encode the forest photograph and build the immersive background CSS.

    The image is base64-encoded once and cached for the lifetime of the
    Streamlit server so the filesystem read does not repeat on every render.
    """
    image_path = (
        Path(__file__).parent.parent
        / "assets"
        / "images"
        / "environmental_landscape.jpg"
    )

    if not image_path.exists():
        return ""

    b64 = base64.b64encode(image_path.read_bytes()).decode()
    bg_url = f"data:image/jpeg;base64,{b64}"

    return dedent(
        f"""\
        <style>
            /* ==========================================================
               IMMERSIVE FOREST BACKGROUND — OVERVIEW PAGE ONLY
               ========================================================== */

            /* Full-viewport background: vignette + colour overlay + photo */
            .stApp {{
                background:
                    radial-gradient(
                        ellipse at center,
                        transparent 35%,
                        rgba(0, 0, 0, 0.30) 100%
                    ),
                    linear-gradient(
                        160deg,
                        rgba(4, 10, 7, 0.82) 0%,
                        rgba(6, 16, 10, 0.74) 30%,
                        rgba(8, 20, 14, 0.68) 55%,
                        rgba(5, 12, 8, 0.78) 100%
                    ),
                    url('{bg_url}')
                        center center / cover no-repeat fixed !important;
            }}

            /* Strip every intermediate Streamlit container so the
               forest photograph shows through unobstructed. */
            [data-testid="stAppViewContainer"],
            [data-testid="stMain"],
            [data-testid="stMainBlockContainer"],
            [data-testid="stVerticalBlock"],
            [data-testid="stHeader"] {{
                background: transparent !important;
            }}

            /* ---- Glassmorphism: bordered containers ---- */
            [data-testid="stVerticalBlockBorderWrapper"] {{
                background: rgba(10, 20, 18, 0.72) !important;
                border: 1px solid rgba(255, 255, 255, 0.10) !important;
                border-radius: 12px !important;
                backdrop-filter: blur(12px) saturate(1.2) !important;
                -webkit-backdrop-filter: blur(12px) saturate(1.2) !important;
                box-shadow: 0 4px 24px rgba(0, 0, 0, 0.28) !important;
            }}

            /* ---- Glassmorphism: standalone metric cards ---- */
            [data-testid="stMetric"] {{
                background: rgba(10, 20, 18, 0.72) !important;
                border: 1px solid rgba(255, 255, 255, 0.10) !important;
                border-radius: 12px !important;
                backdrop-filter: blur(12px) saturate(1.2) !important;
                -webkit-backdrop-filter: blur(12px) saturate(1.2) !important;
                box-shadow: 0 2px 16px rgba(0, 0, 0, 0.22) !important;
            }}

            /* Metric cards nested inside a glass container —
               avoid double frosted glass by going transparent. */
            [data-testid="stVerticalBlockBorderWrapper"]
                [data-testid="stMetric"] {{
                background: transparent !important;
                border: none !important;
                backdrop-filter: none !important;
                -webkit-backdrop-filter: none !important;
                box-shadow: none !important;
            }}

            /* ---- Glassmorphism: sidebar ---- */
            [data-testid="stSidebar"] {{
                background: rgba(8, 15, 12, 0.85) !important;
                border-right: 1px solid rgba(255, 255, 255, 0.08) !important;
                backdrop-filter: blur(18px) saturate(1.1) !important;
                -webkit-backdrop-filter: blur(18px) saturate(1.1) !important;
            }}

            [data-testid="stSidebar"] [role="radiogroup"] label:hover {{
                background: rgba(22, 36, 30, 0.65) !important;
            }}

            [data-testid="stSidebar"]
                [role="radiogroup"] label:has(input:checked) {{
                background: rgba(22, 36, 30, 0.72) !important;
            }}

            /* ---- Glassmorphism: expanders ---- */
            [data-testid="stExpander"] {{
                background: rgba(10, 20, 18, 0.72) !important;
                border: 1px solid rgba(255, 255, 255, 0.10) !important;
                border-radius: 10px !important;
                backdrop-filter: blur(12px) saturate(1.2) !important;
                -webkit-backdrop-filter: blur(12px) saturate(1.2) !important;
            }}

            /* ---- Glassmorphism: alerts / info boxes ---- */
            [data-testid="stAlert"] {{
                background: rgba(10, 20, 18, 0.65) !important;
                border: 1px solid rgba(255, 255, 255, 0.10) !important;
                border-radius: 10px !important;
                backdrop-filter: blur(10px) !important;
                -webkit-backdrop-filter: blur(10px) !important;
            }}

            /* ---- Glassmorphism: dataframes ---- */
            [data-testid="stDataFrame"] {{
                border: 1px solid rgba(255, 255, 255, 0.10) !important;
                border-radius: 10px !important;
                overflow: hidden !important;
                backdrop-filter: blur(12px) !important;
                -webkit-backdrop-filter: blur(12px) !important;
            }}

            [data-testid="stDataFrame"] [role="columnheader"] {{
                background: rgba(14, 26, 22, 0.80) !important;
            }}

            [data-testid="stDataFrame"] [role="gridcell"] {{
                border-bottom-color: rgba(255, 255, 255, 0.06) !important;
            }}

            /* ---- Form controls ---- */
            [data-baseweb="select"] > div,
            [data-baseweb="input"] > div,
            [data-baseweb="textarea"] > div {{
                background: rgba(10, 20, 18, 0.65) !important;
                border-color: rgba(255, 255, 255, 0.12) !important;
            }}

            /* ---- Buttons ---- */
            .stButton > button {{
                background: rgba(10, 20, 18, 0.60) !important;
                border: 1px solid rgba(255, 255, 255, 0.12) !important;
            }}

            .stButton > button:hover {{
                background: rgba(20, 35, 28, 0.75) !important;
                border-color: rgba(255, 255, 255, 0.18) !important;
            }}

            .stButton > button[kind="primary"] {{
                background: var(--carbon-accent) !important;
                border-color: var(--carbon-accent) !important;
                color: #07120E !important;
            }}

            .stButton > button[kind="primary"]:hover {{
                background: var(--carbon-accent-soft) !important;
                border-color: var(--carbon-accent-soft) !important;
            }}

            /* ---- Dividers ---- */
            [data-testid="stDivider"] {{
                border-color: rgba(255, 255, 255, 0.08) !important;
            }}

            /* ---- Date-input popover ---- */
            [data-baseweb="popover"] > div {{
                background: rgba(10, 20, 18, 0.92) !important;
                backdrop-filter: blur(16px) !important;
                -webkit-backdrop-filter: blur(16px) !important;
                border: 1px solid rgba(255, 255, 255, 0.10) !important;
                border-radius: 10px !important;
            }}
        </style>"""
    )


def apply_overview_background() -> None:
    """Inject the immersive forest background into the current page.

    Call this once at the top of ``render_overview_page`` so the CSS is
    present only while the Overview page is active.  When the user
    navigates to Analyze or History the page re-renders without it
    and the default CarbonLens dark theme applies.
    """
    css = _build_overview_background_css()
    if css:
        st.markdown(css, unsafe_allow_html=True)
