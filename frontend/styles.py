"""Shared Streamlit styling for CarbonLens."""

import base64
from pathlib import Path
from textwrap import dedent

import streamlit as st


@st.cache_data
def _load_environmental_background_uri() -> str:
    """Base64-encode the environmental landscape photograph once per server."""
    image_path = (
        Path(__file__).parent.parent
        / "assets"
        / "images"
        / "environmental_landscape.jpg"
    )
    if not image_path.exists():
        return ""

    b64 = base64.b64encode(image_path.read_bytes()).decode()
    return f"data:image/jpeg;base64,{b64}"


def _build_environmental_background_css() -> str:
    """Build cohesive environmental background and glassmorphism CSS for all pages."""
    bg_url = _load_environmental_background_uri()

    background_rule = (
        f"""
        .stApp {{
            background:
                radial-gradient(
                    ellipse at center,
                    transparent 35%,
                    rgba(0, 0, 0, 0.34) 100%
                ),
                linear-gradient(
                    160deg,
                    rgba(4, 10, 7, 0.84) 0%,
                    rgba(6, 16, 11, 0.76) 35%,
                    rgba(8, 20, 14, 0.72) 60%,
                    rgba(4, 11, 8, 0.82) 100%
                ),
                url('{bg_url}')
                    center center / cover no-repeat fixed !important;
        }}
        """
        if bg_url
        else """
        .stApp {
            background: linear-gradient(160deg, #07110D 0%, #0A1813 55%, #07100D 100%) !important;
        }
        """
    )

    return dedent(
        f"""\
        <style>
            /* ==========================================================
               CARBONLENS UNIFIED ENVIRONMENTAL GLASSMORPHISM THEME
               ========================================================== */
            {background_rule}

            /* Keep intermediate Streamlit wrappers transparent so the
               environmental landscape flows seamlessly across all sections. */
            [data-testid="stAppViewContainer"],
            [data-testid="stMain"],
            [data-testid="stMainBlockContainer"],
            [data-testid="stVerticalBlock"],
            [data-testid="stHeader"] {{
                background: transparent !important;
            }}

            /* Eliminate left sidebar and collapsed toggle controls completely */
            [data-testid="stSidebar"],
            [data-testid="collapsedControl"],
            [data-testid="stSidebarCollapsedControl"] {{
                display: none !important;
            }}

            /* Compact Streamlit header strip so top navbar sits cleanly near top */
            [data-testid="stHeader"] {{
                height: 0.75rem !important;
                min-height: 0 !important;
            }}

            /* ---- Glassmorphism: horizontal top navigation bar ---- */
            .st-key-carbon_navbar {{
                background: rgba(7, 15, 12, 0.84) !important;
                border: 1px solid rgba(131, 221, 180, 0.20) !important;
                border-radius: 14px !important;
                padding: 0.9rem 1.45rem !important;
                margin-bottom: 1.25rem !important;
                backdrop-filter: blur(16px) saturate(1.25) !important;
                -webkit-backdrop-filter: blur(16px) saturate(1.25) !important;
                box-shadow: 0 8px 28px rgba(0, 0, 0, 0.34) !important;
            }}

            .carbon-brand {{
                display: flex;
                align-items: center;
                gap: 0.9rem;
                min-height: 2.9rem;
            }}

            .carbon-brand-mark {{
                display: inline-flex;
                align-items: center;
                justify-content: center;
                width: 2.85rem;
                height: 2.85rem;
                border-radius: 12px;
                background: linear-gradient(
                    145deg,
                    rgba(18, 52, 39, 0.92) 0%,
                    rgba(9, 24, 19, 0.96) 100%
                );
                border: 1px solid rgba(54, 197, 138, 0.45);
                box-shadow:
                    0 0 18px rgba(54, 197, 138, 0.18),
                    inset 0 1px 0 rgba(131, 221, 180, 0.22);
                flex-shrink: 0;
            }}

            .carbon-brand-text {{
                display: flex;
                flex-direction: column;
                justify-content: center;
                gap: 0.2rem;
            }}

            .carbon-brand-title {{
                color: #F8FAFC;
                font-family: Inter, Manrope, "Segoe UI", sans-serif;
                font-size: 1.68rem;
                font-weight: 800;
                letter-spacing: -0.032em;
                line-height: 1.05;
            }}

            .carbon-brand-sub {{
                color: #83DDB4;
                font-family: Inter, Manrope, "Segoe UI", sans-serif;
                font-size: 0.70rem;
                font-weight: 600;
                letter-spacing: 0.12em;
                text-transform: uppercase;
                line-height: 1.1;
                opacity: 0.92;
            }}

            /* Topbar flex alignment & segmented control styling */
            .st-key-carbon_navbar [data-testid="stElementContainer"],
            .st-key-carbon_navbar [data-testid="stMarkdownContainer"],
            .st-key-carbon_navbar [data-testid="stMarkdownContainer"] > * {{
                margin-bottom: 0 !important;
            }}

            .st-key-carbon_navbar [data-testid="stButtonGroup"] {{
                display: flex;
                align-items: center;
            }}

            .st-key-carbon_navbar [data-testid="stButtonGroup"] > div {{
                background: rgba(12, 24, 20, 0.78) !important;
                border: 1px solid rgba(255, 255, 255, 0.12) !important;
                border-radius: 10px !important;
                padding: 0.26rem !important;
                gap: 0.28rem !important;
            }}

            .st-key-carbon_navbar [data-testid="stButtonGroup"] button {{
                border-radius: 8px !important;
                padding: 0.46rem 1.08rem !important;
                font-size: 0.90rem !important;
                font-weight: 550 !important;
                color: #CBD5E1 !important;
                background: transparent !important;
                border: 1px solid transparent !important;
                transition: all 150ms ease !important;
                min-height: 2.35rem !important;
            }}

            .st-key-carbon_navbar [data-testid="stButtonGroup"] button:hover {{
                background: rgba(54, 197, 138, 0.12) !important;
                color: #F1F5F9 !important;
                border-color: rgba(54, 197, 138, 0.25) !important;
            }}

            .st-key-carbon_navbar [data-testid="stButtonGroup"] button[aria-checked="true"],
            .st-key-carbon_navbar [data-testid="stButtonGroup"] button[kind="segmented_controlActive"] {{
                background: rgba(54, 197, 138, 0.22) !important;
                border: 1px solid rgba(54, 197, 138, 0.65) !important;
                color: #83DDB4 !important;
                font-weight: 650 !important;
                box-shadow: 0 2px 10px rgba(54, 197, 138, 0.18) !important;
            }}

            /* ---- Glassmorphism: bordered containers ---- */
            [data-testid="stVerticalBlockBorderWrapper"] {{
                background: rgba(10, 20, 18, 0.74) !important;
                border: 1px solid rgba(255, 255, 255, 0.11) !important;
                border-radius: 12px !important;
                backdrop-filter: blur(12px) saturate(1.2) !important;
                -webkit-backdrop-filter: blur(12px) saturate(1.2) !important;
                box-shadow: 0 4px 24px rgba(0, 0, 0, 0.28) !important;
            }}

            /* Nested containers inside glass wrappers stay subtle */
            [data-testid="stVerticalBlockBorderWrapper"]
                [data-testid="stVerticalBlockBorderWrapper"] {{
                background: rgba(8, 17, 14, 0.56) !important;
                border: 1px solid rgba(255, 255, 255, 0.08) !important;
                box-shadow: none !important;
                backdrop-filter: none !important;
                -webkit-backdrop-filter: none !important;
            }}

            /* ---- Glassmorphism: standalone metric cards ---- */
            [data-testid="stMetric"] {{
                background: rgba(10, 20, 18, 0.74) !important;
                border: 1px solid rgba(255, 255, 255, 0.11) !important;
                border-radius: 12px !important;
                backdrop-filter: blur(12px) saturate(1.2) !important;
                -webkit-backdrop-filter: blur(12px) saturate(1.2) !important;
                box-shadow: 0 2px 16px rgba(0, 0, 0, 0.22) !important;
            }}

            /* Metric cards nested inside a glass container — avoid double frosted glass */
            [data-testid="stVerticalBlockBorderWrapper"]
                [data-testid="stMetric"] {{
                background: transparent !important;
                border: none !important;
                backdrop-filter: none !important;
                -webkit-backdrop-filter: none !important;
                box-shadow: none !important;
            }}

            /* ---- Glassmorphism: expanders ---- */
            [data-testid="stExpander"] {{
                background: rgba(10, 20, 18, 0.76) !important;
                border: 1px solid rgba(255, 255, 255, 0.11) !important;
                border-radius: 10px !important;
                backdrop-filter: blur(12px) saturate(1.2) !important;
                -webkit-backdrop-filter: blur(12px) saturate(1.2) !important;
            }}

            /* ---- Glassmorphism: alerts / info boxes ---- */
            [data-testid="stAlert"] {{
                background: rgba(10, 20, 18, 0.76) !important;
                border: 1px solid rgba(255, 255, 255, 0.12) !important;
                border-radius: 10px !important;
                backdrop-filter: blur(10px) !important;
                -webkit-backdrop-filter: blur(10px) !important;
            }}

            /* ---- Glassmorphism: dataframes ---- */
            [data-testid="stDataFrame"] {{
                background: rgba(10, 20, 18, 0.76) !important;
                border: 1px solid rgba(255, 255, 255, 0.11) !important;
                border-radius: 10px !important;
                overflow: hidden !important;
                backdrop-filter: blur(12px) !important;
                -webkit-backdrop-filter: blur(12px) !important;
            }}

            [data-testid="stDataFrame"] [role="columnheader"] {{
                background: rgba(14, 28, 23, 0.88) !important;
            }}

            [data-testid="stDataFrame"] [role="gridcell"] {{
                border-bottom-color: rgba(255, 255, 255, 0.06) !important;
            }}

            /* ---- Form controls & Analyze workspace readability ---- */
            [data-baseweb="select"] > div,
            [data-baseweb="input"] > div,
            [data-baseweb="textarea"] > div {{
                background: rgba(8, 17, 14, 0.78) !important;
                border-color: rgba(255, 255, 255, 0.14) !important;
            }}

            [data-baseweb="textarea"] > div:focus-within,
            [data-baseweb="select"] > div:focus-within,
            [data-baseweb="input"] > div:focus-within {{
                border-color: rgba(54, 197, 138, 0.65) !important;
                box-shadow: 0 0 0 1px rgba(54, 197, 138, 0.25) !important;
            }}

            /* ---- Buttons ---- */
            .stButton > button {{
                background: rgba(10, 20, 18, 0.72) !important;
                border: 1px solid rgba(255, 255, 255, 0.14) !important;
            }}

            .stButton > button:hover {{
                background: rgba(20, 36, 29, 0.84) !important;
                border-color: rgba(131, 221, 180, 0.35) !important;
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

            /* ---- Dividers & Code blocks ---- */
            [data-testid="stDivider"] {{
                border-color: rgba(255, 255, 255, 0.10) !important;
            }}

            [data-testid="stCode"] pre {{
                background: rgba(8, 17, 14, 0.80) !important;
                border: 1px solid rgba(255, 255, 255, 0.10) !important;
            }}

            /* ---- Popovers & Dropdown menus ---- */
            [data-baseweb="popover"] > div,
            [role="listbox"] {{
                background: rgba(10, 20, 18, 0.95) !important;
                backdrop-filter: blur(16px) !important;
                -webkit-backdrop-filter: blur(16px) !important;
                border: 1px solid rgba(255, 255, 255, 0.12) !important;
                border-radius: 10px !important;
            }}

            /* ---- Pathway summary pills inside distribution card ---- */
            .pathway-pill-grid {{
                display: grid;
                grid-template-columns: repeat(3, minmax(0, 1fr));
                gap: 0.55rem;
                margin-top: 0.35rem;
            }}

            .pathway-pill {{
                background: rgba(8, 17, 14, 0.65);
                border: 1px solid rgba(255, 255, 255, 0.09);
                border-radius: 10px;
                padding: 0.55rem 0.7rem;
                display: flex;
                flex-direction: column;
                gap: 0.18rem;
            }}

            .pathway-pill-header {{
                display: flex;
                align-items: center;
                gap: 0.4rem;
                font-size: 0.74rem;
                font-weight: 600;
                color: #CBD5E1;
                white-space: nowrap;
                overflow: hidden;
                text-overflow: ellipsis;
            }}

            .pathway-pill-dot {{
                width: 8px;
                height: 8px;
                border-radius: 999px;
                flex-shrink: 0;
            }}

            .pathway-pill-value {{
                font-size: 1.02rem;
                font-weight: 700;
                color: #F1F5F9;
                letter-spacing: -0.02em;
            }}

            .pathway-pill-share {{
                font-size: 0.73rem;
                color: #9AAABC;
            }}

            /* ---- Responsive adjustments ---- */
            @media (max-width: 780px) {{
                [data-testid="stMainBlockContainer"] {{
                    padding: 0.9rem 0.9rem 2rem !important;
                }}

                .st-key-carbon_navbar {{
                    padding: 0.85rem 1rem !important;
                    gap: 0.85rem !important;
                }}

                .carbon-brand {{
                    min-height: 2.45rem;
                    gap: 0.72rem;
                }}

                .carbon-brand-mark {{
                    width: 2.35rem;
                    height: 2.35rem;
                }}

                .carbon-brand-title {{
                    font-size: 1.38rem;
                }}

                .carbon-brand-sub {{
                    font-size: 0.64rem;
                    letter-spacing: 0.10em;
                }}

                .st-key-carbon_navbar [data-testid="stButtonGroup"] button {{
                    padding: 0.38rem 0.72rem !important;
                    font-size: 0.82rem !important;
                    min-height: 2.05rem !important;
                }}

                .pathway-pill-grid {{
                    grid-template-columns: 1fr;
                }}
            }}
        </style>"""
    )


def apply_environmental_background() -> None:
    """Inject the unified environmental landscape background and glassmorphism CSS."""
    css = _build_environmental_background_css()
    if css:
        st.markdown(css, unsafe_allow_html=True)


def apply_overview_background() -> None:
    """Backwards-compatible alias that applies the unified environmental background."""
    apply_environmental_background()


def apply_theme() -> None:
    """Apply the unified CarbonLens environmental dashboard design system across all pages."""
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
                    max-width: 1520px;
                    padding: 1.25rem 2.25rem 2.75rem;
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
                    margin: 1.5rem 0;
                }

                @media (max-width: 780px) {
                    [data-testid="stMainBlockContainer"] {
                        padding: 1rem 0.9rem 2rem;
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
    apply_environmental_background()
