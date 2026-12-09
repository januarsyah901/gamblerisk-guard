"""Clean monochrome editorial bento design system & SVG icon library for GambleRisk Guard."""

import streamlit as st

# Crisp 1.75px stroke monochrome SVG icons (Lucide/Feather style matching iDraft reference)
ICONS = {
    "brand": '<svg width="24" height="24" viewBox="0 0 24 24" fill="none"><path d="M12 2L4 5.5V11.5C4 16.8 7.4 21.6 12 23C16.6 21.6 20 16.8 20 11.5V5.5L12 2Z" fill="#1C1C1F"/><path d="M8 14.5L10.8 11.7L12.6 13.5L16.5 9.2" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M14 9.2H16.5V11.7" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "grid": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>',
    "target": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5" fill="currentColor"/></svg>',
    "loader": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/></svg>',
    "shield": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
    "share": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>',
    "more": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="5" r="1.2" fill="currentColor"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/><circle cx="12" cy="19" r="1.2" fill="currentColor"/></svg>',
    "more_h": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="5" cy="12" r="1.2" fill="currentColor"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/><circle cx="19" cy="12" r="1.2" fill="currentColor"/></svg>',
    "pie": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.21 15.89A10 10 0 1 1 8 2.83"/><path d="M22 12A10 10 0 0 0 12 2v10z"/></svg>',
    "trend": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>',
    "bell": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>',
    "search": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>',
    "edit": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>',
    "alert": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    "activity": '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>',
    "sliders": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/></svg>',
    "list": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>',
    "cpu": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/></svg>',
    "layers": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
}

NAV_ITEMS = [
    ("monitoring", "app.py", "Dashboard", ":material/grid_view:"),
    ("simulator", "pages/1_Single_Profile_Simulator.py", "Simulator", ":material/tune:"),
    ("auditor", "pages/2_Batch_CSV_Auditor.py", "Batch Audit", ":material/fact_check:"),
    ("analytics", "pages/3_Analytics_Dashboard.py", "Statistics", ":material/monitoring:"),
]


def setup_shell(active_key: str):
    """Inject tight monochrome bento CSS and render the floating modern sidebar."""
    active_idx = next((i + 1 for i, (k, _, _, _) in enumerate(NAV_ITEMS) if k == active_key), 1)
    st.markdown(
        f"""
        <style>
        /* Canvas & tight balanced layout */
        .stApp {{
            background-color: #ECECEF;
            color: #1C1C1F;
        }}
        header[data-testid="stHeader"] {{
            background: transparent;
            height: 1.5rem;
        }}
        [data-testid="stSidebarNav"] {{
            display: none !important;
        }}
        .block-container {{
            padding-top: 1.1rem !important;
            padding-bottom: 1.5rem !important;
            padding-left: 1.8rem !important;
            padding-right: 1.8rem !important;
            max-width: 1320px;
        }}
        /* Tighten vertical element spacing to eliminate dead whitespace */
        [data-testid="stVerticalBlock"] {{
            gap: 0.72rem;
        }}

        /* Modern floating white sidebar matching iDraft */
        section[data-testid="stSidebar"] {{
            background: transparent !important;
            border-right: none !important;
            padding: 14px 0 14px 14px !important;
            width: 248px !important;
            min-width: 248px !important;
        }}
        section[data-testid="stSidebar"] > div:first-child {{
            background: #FFFFFF !important;
            border-radius: 26px !important;
            box-shadow: 0 10px 32px rgba(24, 24, 27, 0.06) !important;
            padding: 20px 14px 18px 14px !important;
            height: calc(100vh - 28px) !important;
            border: 1px solid #E5E5EA !important;
        }}
        /* Sidebar page_link pill styling */
        section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {{
            border-radius: 999px !important;
            padding: 8px 14px !important;
            margin: 1px 0 !important;
            font-size: 0.88rem !important;
            font-weight: 600 !important;
            color: #52525B !important;
            transition: background 0.15s ease, color 0.15s ease;
        }}
        section[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {{
            background: #F4F4F6 !important;
            color: #1C1C1F !important;
        }}
        /* Active nav item solid dark pill */
        section[data-testid="stSidebar"] .stElementContainer:has([data-testid="stPageLink-NavLink"]):nth-of-type({active_idx + 1}) [data-testid="stPageLink-NavLink"] {{
            background: #1C1C1F !important;
            color: #FFFFFF !important;
            box-shadow: 0 4px 12px rgba(28, 28, 31, 0.18);
        }}
        section[data-testid="stSidebar"] .stElementContainer:has([data-testid="stPageLink-NavLink"]):nth-of-type({active_idx + 1}) [data-testid="stPageLink-NavLink"] p,
        section[data-testid="stSidebar"] .stElementContainer:has([data-testid="stPageLink-NavLink"]):nth-of-type({active_idx + 1}) [data-testid="stPageLink-NavLink"] span {{
            color: #FFFFFF !important;
        }}

        /* White containers, forms, metrics, tabs, buttons */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background: #FFFFFF !important;
            border: 1px solid #E5E5EA !important;
            border-radius: 22px !important;
            padding: 16px 18px !important;
            box-shadow: 0 2px 12px rgba(24, 24, 27, 0.035) !important;
        }}
        [data-testid="stForm"] {{
            background: #FFFFFF !important;
            border: 1px solid #E5E5EA !important;
            border-radius: 22px !important;
            padding: 20px !important;
            box-shadow: 0 2px 12px rgba(24, 24, 27, 0.035) !important;
        }}
        [data-testid="stMetric"] {{
            background: #FFFFFF !important;
            border: 1px solid #E5E5EA !important;
            border-radius: 18px !important;
            padding: 14px 18px !important;
            box-shadow: 0 2px 10px rgba(24, 24, 27, 0.03) !important;
        }}
        .stButton > button, .stDownloadButton > button {{
            border-radius: 999px !important;
            font-weight: 600 !important;
            font-size: 0.85rem !important;
            padding: 0.42rem 1.05rem !important;
            border: 1px solid #D4D4D8 !important;
            background: #FFFFFF !important;
            color: #1C1C1F !important;
        }}
        .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {{
            background: #1C1C1F !important;
            color: #FFFFFF !important;
            border-color: #1C1C1F !important;
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 6px;
            background: #E2E2E7;
            padding: 4px;
            border-radius: 999px;
        }}
        .stTabs [data-baseweb="tab"] {{
            border-radius: 999px;
            padding: 5px 16px;
            font-weight: 600;
            font-size: 0.85rem;
            color: #52525B;
        }}
        .stTabs [aria-selected="true"] {{
            background: #1C1C1F !important;
            color: #FFFFFF !important;
        }}
        [data-testid="stCheckbox"] {{
            margin-bottom: -6px !important;
        }}
        [data-testid="stCheckbox"] label p {{
            font-size: 0.86rem !important;
            color: #27272A !important;
        }}

        /* Custom Bento Components */
        .sb-brand {{
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 2px 8px 14px 8px;
        }}
        .sb-brand-name {{
            font-size: 1.2rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            color: #1C1C1F;
        }}
        .sb-sec-label {{
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.09em;
            text-transform: uppercase;
            color: #A1A1AA;
            margin: 14px 0 6px 10px;
        }}
        .sb-item {{
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 6px 10px;
            font-size: 0.83rem;
            color: #3F3F46;
            font-weight: 500;
        }}
        .sb-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
        }}
        .bento-dark {{
            background: #1C1C1F;
            color: #FAFAFA;
            border-radius: 22px;
            padding: 20px 22px;
            box-shadow: 0 10px 26px rgba(24, 24, 27, 0.12);
        }}
        .bento-subtile {{
            background: #EAEAEF;
            color: #1C1C1F;
            border-radius: 15px;
            padding: 12px 8px;
            text-align: center;
        }}
        .bento-qcard {{
            background: #FFFFFF;
            border: 1px solid #E5E5EA;
            border-radius: 20px;
            padding: 16px 18px;
            position: relative;
            height: 174px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: 0 2px 10px rgba(24, 24, 27, 0.035);
        }}
        .bento-bell-dark {{
            position: absolute;
            right: 12px;
            bottom: 12px;
            width: 34px;
            height: 34px;
            border-radius: 11px;
            background: #1C1C1F;
            color: #FFFFFF;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        .bento-bell-lite {{
            position: absolute;
            right: 12px;
            bottom: 12px;
            width: 34px;
            height: 34px;
            border-radius: 11px;
            background: #F4F4F6;
            color: #1C1C1F;
            border: 1px solid #E4E4E7;
            display: flex;
            align-items: center;
            justify-content: center;
        }}
        .bento-dashed {{
            border: 2px dashed #CFCFD6;
            border-radius: 20px;
            height: 174px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            color: #52525B;
            background: rgba(255, 255, 255, 0.35);
        }}
        .top-icon-btn {{
            width: 38px;
            height: 38px;
            border-radius: 50%;
            background: #FFFFFF;
            border: 1px solid #E5E5EA;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            color: #1C1C1F;
            box-shadow: 0 2px 6px rgba(24, 24, 27, 0.04);
        }}
        .gr-risk-pill {{
            display: inline-block;
            padding: 5px 13px;
            border-radius: 999px;
            font-weight: 700;
            font-size: 0.85rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.markdown(
            f'<div class="sb-brand">{ICONS["brand"]}<span class="sb-brand-name">GambleRisk</span></div>',
            unsafe_allow_html=True,
        )
        for key, path, label, icon in NAV_ITEMS:
            try:
                st.page_link(path, label=label, icon=icon, use_container_width=True)
            except Exception:
                pass

        st.markdown('<div class="sb-sec-label">Models</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="sb-item">{ICONS["cpu"]}<span>K-Means (k=5)</span></div>'
            f'<div class="sb-item">{ICONS["layers"]}<span>GMM Full + IForest</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="sb-sec-label">Risk Tiers</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="sb-item"><span class="sb-dot" style="background:#1C1C1F;"></span><span>High Risk (353)</span></div>'
            '<div class="sb-item"><span class="sb-dot" style="background:#A1A1AA;"></span><span>Monitor (461)</span></div>'
            '<div class="sb-item"><span class="sb-dot" style="background:#D4D4D8;"></span><span>Low Risk (297)</span></div>',
            unsafe_allow_html=True,
        )


def svg_ring(pct: float, label: str, size: int = 42, stroke: str = "#FAFAFA", track: str = "#3F3F46", text: str = "#FAFAFA") -> str:
    r = 16
    c = 2 * 3.14159 * r
    offset = c * (1 - max(0.0, min(100.0, pct)) / 100.0)
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 40 40">'
        f'<circle cx="20" cy="20" r="{r}" fill="none" stroke="{track}" stroke-width="3"/>'
        f'<circle cx="20" cy="20" r="{r}" fill="none" stroke="{stroke}" stroke-width="3" '
        f'stroke-dasharray="{c:.1f}" stroke-dashoffset="{offset:.1f}" stroke-linecap="round" '
        f'transform="rotate(-90 20 20)"/>'
        f'<text x="20" y="23" text-anchor="middle" font-size="9.5" font-weight="700" fill="{text}">{label}</text>'
        f"</svg>"
    )


def svg_concentric_rings(outer_pct: float, mid_pct: float, inner_pct: float, center_text: str, sub_text: str) -> str:
    specs = [
        (52, outer_pct, "#1C1C1F", 7.5),
        (41, mid_pct, "#71717A", 6.5),
        (31, inner_pct, "#A1A1AA", 5.5),
    ]
    circles = []
    for r, pct, color, sw in specs:
        c = 2 * 3.14159 * r
        offset = c * (1 - max(0.0, min(100.0, pct)) / 100.0)
        circles.append(
            f'<circle cx="66" cy="66" r="{r}" fill="none" stroke="#E4E4E7" stroke-width="{sw}"/>'
            f'<circle cx="66" cy="66" r="{r}" fill="none" stroke="{color}" stroke-width="{sw}" '
            f'stroke-dasharray="{c:.1f}" stroke-dashoffset="{offset:.1f}" stroke-linecap="round" '
            f'transform="rotate(-90 66 66)"/>'
        )
    return (
        '<svg width="132" height="132" viewBox="0 0 132 132">'
        + "".join(circles)
        + f'<text x="66" y="64" text-anchor="middle" font-size="19" font-weight="800" fill="#1C1C1F">{center_text}</text>'
        + f'<text x="66" y="79" text-anchor="middle" font-size="9" font-weight="600" fill="#71717A">{sub_text}</text>'
        + "</svg>"
    )
