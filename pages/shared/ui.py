"""Shared monochrome-editorial bento theme and visual components for GambleRisk Guard."""

from pathlib import Path

import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"


def inject_theme():
    """Apply clean iDraft-inspired monochrome bento styling across all pages."""
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #F2F2F4;
        }
        .block-container {
            padding-top: 1.75rem;
            padding-bottom: 2.5rem;
            max-width: 1280px;
        }
        [data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E4E4E7;
        }
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E4E4E7;
            border-radius: 20px;
            padding: 16px 20px;
            box-shadow: 0 2px 10px rgba(24, 24, 27, 0.04);
        }
        [data-testid="stForm"] {
            background-color: #FFFFFF;
            border: 1px solid #E4E4E7;
            border-radius: 22px;
            padding: 22px;
            box-shadow: 0 2px 10px rgba(24, 24, 27, 0.04);
        }
        .stButton > button, .stDownloadButton > button {
            border-radius: 999px;
            font-weight: 600;
            padding: 0.45rem 1.2rem;
            border: 1px solid #E4E4E7;
        }
        .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
            background-color: #18181B;
            color: #FFFFFF;
            border-color: #18181B;
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            background-color: #E8E8EC;
            padding: 5px;
            border-radius: 999px;
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 999px;
            padding: 6px 18px;
            font-weight: 600;
            color: #52525B;
        }
        .stTabs [aria-selected="true"] {
            background-color: #18181B !important;
            color: #FFFFFF !important;
        }
        /* Bento cards */
        .bento-dark {
            background: #1B1B1E;
            color: #FAFAFA;
            border-radius: 24px;
            padding: 24px;
            box-shadow: 0 8px 24px rgba(24, 24, 27, 0.10);
        }
        .bento-white {
            background: #FFFFFF;
            color: #18181B;
            border: 1px solid #E6E6EA;
            border-radius: 24px;
            padding: 22px 24px;
            box-shadow: 0 2px 12px rgba(24, 24, 27, 0.04);
        }
        .bento-subtile {
            background: #F4F4F6;
            color: #18181B;
            border-radius: 16px;
            padding: 14px 10px;
            text-align: center;
        }
        .bento-dashed {
            background: transparent;
            border: 2px dashed #D4D4D8;
            border-radius: 22px;
            padding: 28px 18px;
            text-align: center;
            color: #52525B;
        }
        .bento-eyebrow {
            font-size: 0.74rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #71717A;
            margin-bottom: 4px;
        }
        .bento-card-title {
            font-size: 1.08rem;
            font-weight: 700;
            margin-bottom: 12px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .bento-queue-card {
            background: #FFFFFF;
            border: 1px solid #E6E6EA;
            border-radius: 22px;
            padding: 18px 20px;
            position: relative;
            min-height: 158px;
            box-shadow: 0 2px 10px rgba(24, 24, 27, 0.04);
        }
        .bento-bell {
            position: absolute;
            right: 14px;
            bottom: 14px;
            width: 34px;
            height: 34px;
            border-radius: 10px;
            background: #18181B;
            color: #FFFFFF;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.9rem;
        }
        .bento-bell-light {
            background: #F4F4F6;
            color: #18181B;
            border: 1px solid #E4E4E7;
        }
        .gr-risk-pill {
            display: inline-block;
            padding: 6px 14px;
            border-radius: 999px;
            font-weight: 700;
            font-size: 0.9rem;
            margin-bottom: 6px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    logo_path = ASSETS_DIR / "logo.png"
    with st.sidebar:
        col_logo, col_title = st.columns([0.28, 0.72], vertical_alignment="center")
        with col_logo:
            if logo_path.exists():
                st.image(str(logo_path), width=42)
        with col_title:
            st.markdown("**GambleRisk**<br><span style='font-size:0.78rem;color:#71717A;'>Risk Monitor</span>", unsafe_allow_html=True)
        st.divider()


def svg_ring(pct: float, label: str, size: int = 44, stroke_color: str = "#FAFAFA", track_color: str = "#3F3F46", text_color: str = "#FAFAFA") -> str:
    """Return an inline circular progress SVG ring matching iDraft segment cards."""
    r = 16
    c = 2 * 3.14159 * r
    clamped = max(0.0, min(100.0, pct))
    offset = c * (1 - clamped / 100.0)
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 40 40">'
        f'<circle cx="20" cy="20" r="{r}" fill="none" stroke="{track_color}" stroke-width="3.2"/>'
        f'<circle cx="20" cy="20" r="{r}" fill="none" stroke="{stroke_color}" stroke-width="3.2" '
        f'stroke-dasharray="{c:.1f}" stroke-dashoffset="{offset:.1f}" stroke-linecap="round" '
        f'transform="rotate(-90 20 20)"/>'
        f'<text x="20" y="23" text-anchor="middle" font-size="9.5" font-weight="700" fill="{text_color}">{label}</text>'
        f"</svg>"
    )


def svg_concentric_rings(outer_pct: float, mid_pct: float, inner_pct: float, center_text: str, sub_text: str) -> str:
    """Return a clean 3-ring radial progress gauge matching the Month Progress card."""
    specs = [
        (54, outer_pct, "#18181B", 8),
        (42, mid_pct, "#71717A", 7),
        (31, inner_pct, "#F47C2C", 6),
    ]
    circles = []
    for r, pct, color, sw in specs:
        c = 2 * 3.14159 * r
        offset = c * (1 - max(0.0, min(100.0, pct)) / 100.0)
        circles.append(
            f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="#E4E4E7" stroke-width="{sw}"/>'
            f'<circle cx="70" cy="70" r="{r}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-dasharray="{c:.1f}" stroke-dashoffset="{offset:.1f}" stroke-linecap="round" '
            f'transform="rotate(-90 70 70)"/>'
        )
    return (
        '<svg width="144" height="144" viewBox="0 0 140 140">'
        + "".join(circles)
        + f'<text x="70" y="68" text-anchor="middle" font-size="20" font-weight="800" fill="#18181B">{center_text}</text>'
        + f'<text x="70" y="84" text-anchor="middle" font-size="9.5" font-weight="600" fill="#71717A">{sub_text}</text>'
        + "</svg>"
    )
