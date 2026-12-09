"""Shared visual theme and branding helpers for GambleRisk Guard Streamlit pages."""

from pathlib import Path

import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"


def inject_theme():
    """Apply cohesive GambleRisk Guard styling and sidebar branding."""
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2.5rem;
        }
        [data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E3DFD7;
            border-left: 5px solid #F47C2C;
            border-radius: 12px;
            padding: 14px 18px;
            box-shadow: 0 1px 3px rgba(30, 43, 68, 0.05);
        }
        [data-testid="stForm"] {
            background-color: #FFFFFF;
            border: 1px solid #E3DFD7;
            border-radius: 14px;
            padding: 20px;
            box-shadow: 0 1px 3px rgba(30, 43, 68, 0.04);
        }
        .stButton > button, .stDownloadButton > button {
            border-radius: 10px;
            font-weight: 600;
        }
        .gr-card {
            background-color: #FFFFFF;
            border: 1px solid #E3DFD7;
            border-radius: 14px;
            padding: 20px 22px;
            box-shadow: 0 2px 6px rgba(30, 43, 68, 0.05);
            height: 100%;
        }
        .gr-eyebrow {
            color: #F47C2C;
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 4px;
        }
        .gr-risk-pill {
            display: inline-block;
            padding: 6px 14px;
            border-radius: 999px;
            font-weight: 700;
            font-size: 0.95rem;
            margin-bottom: 6px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    logo_path = ASSETS_DIR / "logo.png"
    with st.sidebar:
        if logo_path.exists():
            st.image(str(logo_path), width=56)
        st.markdown("**GambleRisk Guard**")
        st.caption("Behavioral Risk Profiling · K-Means + GMM + Isolation Forest")
