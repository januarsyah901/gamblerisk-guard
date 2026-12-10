"""Classic Bootstrap 5 admin design system & fixed-desktop sidebar shell for GambleRisk Guard."""

import streamlit as st

# Crisp monochrome/Bootstrap-style SVG icons
ICONS = {
    "brand": '<svg width="22" height="22" viewBox="0 0 24 24" fill="none"><rect width="24" height="24" rx="4" fill="#0d6efd"/><path d="M12 4.5L6 7v5c0 4 2.6 7.5 6 8.5 3.4-1 6-4.5 6-8.5V7l-6-2.5z" stroke="#ffffff" stroke-width="1.8" stroke-linejoin="round"/><path d="M9.5 12.5l1.8 1.8 3.5-3.8" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "grid": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/></svg>',
    "target": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.5" fill="currentColor"/></svg>',
    "loader": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v4M12 18v4M4.93 4.93l2.83 2.83M16.24 16.24l2.83 2.83M2 12h4M18 12h4M4.93 19.07l2.83-2.83M16.24 7.76l2.83-2.83"/></svg>',
    "shield": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>',
    "bell": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>',
    "alert": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    "activity": '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>',
    "cpu": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/></svg>',
    "layers": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>',
    "chart": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>',
    "list": '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>',
}

NAV_ITEMS = [
    ("monitoring", "app.py", "Dashboard", ":material/grid_view:"),
    ("simulator", "pages/1_Single_Profile_Simulator.py", "Simulator", ":material/tune:"),
    ("auditor", "pages/2_Batch_CSV_Auditor.py", "Batch Audit", ":material/fact_check:"),
    ("analytics", "pages/3_Analytics_Dashboard.py", "Statistics", ":material/monitoring:"),
    ("bank_aml", "pages/4_Banking_AML_Preview.py", "Bank AML Sim", ":material/account_balance:"),
]


def setup_shell(active_key: str):
    """Inject classic Bootstrap 5 CSS and render a dark sidebar locked open on desktop."""
    active_idx = next((i + 1 for i, (k, _, _, _) in enumerate(NAV_ITEMS) if k == active_key), 1)
    st.markdown(
        f"""
        <style>
        /* Bootstrap 5 base canvas & typography */
        html, body, .stApp {{
            font-family: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif !important;
            background-color: #f8f9fa;
            color: #212529;
        }}
        header[data-testid="stHeader"] {{
            background-color: #ffffff;
            border-bottom: 1px solid #dee2e6;
            height: 2.75rem;
        }}
        [data-testid="stSidebarNav"] {{
            display: none !important;
        }}
        .block-container {{
            padding-top: 3.5rem !important;
            padding-bottom: 2.5rem !important;
            padding-left: 1.75rem !important;
            padding-right: 1.75rem !important;
            max-width: 1360px;
        }}
        [data-testid="stVerticalBlock"] {{
            gap: 1.15rem;
        }}
        [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"] {{
            gap: 0.75rem;
        }}

        /* Classic Bootstrap 5 Dark Sidebar */
        section[data-testid="stSidebar"] {{
            background-color: #212529 !important;
            border-right: 1px solid #343a40 !important;
            padding: 0 !important;
        }}
        section[data-testid="stSidebar"] > div:first-child {{
            background-color: #212529 !important;
            border-radius: 0 !important;
            box-shadow: none !important;
            padding: 0.9rem 0.75rem 1.25rem 0.75rem !important;
            color: #f8f9fa !important;
        }}
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] p {{
            color: #dee2e6 !important;
        }}

        /* Desktop: sidebar permanently visible, hide collapse/toggle controls */
        @media (min-width: 769px) {{
            section[data-testid="stSidebar"] {{
                width: 250px !important;
                min-width: 250px !important;
                max-width: 250px !important;
                transform: translateX(0) !important;
                visibility: visible !important;
            }}
            [data-testid="stSidebarCollapseButton"],
            [data-testid="collapsedControl"],
            [data-testid="stExpandSidebarButton"],
            section[data-testid="stSidebar"] [data-testid="stSidebarHeader"] button,
            section[data-testid="stSidebar"] button[kind="header"],
            section[data-testid="stSidebar"] button[aria-label*="Collapse"],
            section[data-testid="stSidebar"] button[aria-label*="Close"] {{
                display: none !important;
                visibility: hidden !important;
                pointer-events: none !important;
            }}
        }}

        /* Mobile: keep Streamlit sidebar toggle visible and usable */
        @media (max-width: 768px) {{
            [data-testid="stSidebarCollapseButton"] button,
            [data-testid="collapsedControl"] button,
            [data-testid="stExpandSidebarButton"] button {{
                color: #212529 !important;
            }}
            section[data-testid="stSidebar"] [data-testid="stSidebarCollapseButton"] button {{
                color: #f8f9fa !important;
            }}
        }}

        /* Sidebar nav-pills (Bootstrap 5 .nav-link via instant st.radio + st.switch_page) */
        section[data-testid="stSidebar"] [data-testid="stRadio"] > div {{
            gap: 3px !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadio"] [role="radiogroup"] {{
            gap: 4px !important;
            width: 100% !important;
            display: flex !important;
            flex-direction: column !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadio"] label {{
            width: 100% !important;
            box-sizing: border-box !important;
            border-radius: 0.375rem !important;
            padding: 0.5rem 0.8rem !important;
            margin: 0 !important;
            cursor: pointer !important;
            background: transparent !important;
            transition: background-color 0.15s ease, color 0.15s ease;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadio"] label > div:not(:has([data-testid="stMarkdownContainer"])),
        section[data-testid="stSidebar"] [data-testid="stRadio"] label > div > div:not(:has([data-testid="stMarkdownContainer"])) {{
            display: none !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadio"] label > div:has([data-testid="stMarkdownContainer"]) {{
            width: 100% !important;
            margin-left: 0 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadio"] label p {{
            font-size: 0.88rem !important;
            font-weight: 500 !important;
            color: #adb5bd !important;
            margin: 0 !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {{
            background-color: rgba(255, 255, 255, 0.08) !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadio"] label:hover p {{
            color: #ffffff !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {{
            background-color: #0d6efd !important;
        }}
        section[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {{
            color: #ffffff !important;
            font-weight: 600 !important;
        }}

        /* Classic Bootstrap 5 Cards, Forms, Metrics, Buttons, Tabs */
        [data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: #ffffff !important;
            border: 1px solid #dee2e6 !important;
            border-radius: 0.375rem !important;
            padding: 1.15rem 1.25rem !important;
            box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.05) !important;
            margin-bottom: 0.25rem;
        }}
        [data-testid="stForm"] {{
            background-color: #ffffff !important;
            border: 1px solid #dee2e6 !important;
            border-radius: 0.375rem !important;
            padding: 1.25rem !important;
            box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.05) !important;
        }}
        [data-testid="stMetric"] {{
            background-color: #ffffff !important;
            border: 1px solid #dee2e6 !important;
            border-left: 4px solid #0d6efd !important;
            border-radius: 0.375rem !important;
            padding: 0.85rem 1rem !important;
            box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.05) !important;
        }}
        [data-testid="stMetricLabel"] p {{
            font-size: 0.78rem !important;
            font-weight: 700 !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #6c757d !important;
        }}
        [data-testid="stMetricValue"] {{
            font-size: 1.45rem !important;
            font-weight: 700 !important;
            color: #212529 !important;
        }}
        .stButton > button, .stDownloadButton > button {{
            border-radius: 0.375rem !important;
            font-weight: 500 !important;
            font-size: 0.875rem !important;
            padding: 0.375rem 0.85rem !important;
            border: 1px solid #6c757d !important;
            background-color: #ffffff !important;
            color: #495057 !important;
            box-shadow: none !important;
        }}
        .stButton > button:hover, .stDownloadButton > button:hover {{
            background-color: #e9ecef !important;
            border-color: #5c636a !important;
            color: #212529 !important;
        }}
        .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {{
            background-color: #0d6efd !important;
            color: #ffffff !important;
            border-color: #0d6efd !important;
        }}
        .stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {{
            background-color: #0b5ed7 !important;
            border-color: #0a58ca !important;
            color: #ffffff !important;
        }}
        /* Classic Bootstrap 5 .nav-tabs */
        .stTabs [data-baseweb="tab-list"] {{
            gap: 2px;
            background: transparent;
            border-bottom: 1px solid #dee2e6;
            padding: 0;
            border-radius: 0;
        }}
        .stTabs [data-baseweb="tab"] {{
            border-radius: 0.375rem 0.375rem 0 0;
            padding: 0.5rem 1rem;
            font-weight: 500;
            font-size: 0.875rem;
            color: #495057;
            border: 1px solid transparent;
            margin-bottom: -1px;
        }}
        .stTabs [data-baseweb="tab"]:hover {{
            border-color: #e9ecef #e9ecef #dee2e6;
            color: #0d6efd;
        }}
        .stTabs [aria-selected="true"] {{
            background-color: #ffffff !important;
            color: #0d6efd !important;
            border: 1px solid #dee2e6 !important;
            border-bottom-color: #ffffff !important;
            font-weight: 600 !important;
        }}
        .stTabs [data-baseweb="tab-highlight"] {{
            display: none !important;
        }}
        [data-testid="stCheckbox"] {{
            margin-bottom: 0.15rem !important;
        }}
        [data-testid="stCheckbox"] label p {{
            font-size: 0.875rem !important;
            color: #212529 !important;
        }}

        /* Sidebar custom blocks */
        .sb-brand {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.25rem 0.5rem 0.85rem 0.5rem;
            margin-bottom: 0.5rem;
            border-bottom: 1px solid rgba(255, 255, 255, 0.12);
        }}
        .sb-brand-left {{
            display: flex;
            align-items: center;
            gap: 9px;
        }}
        .sb-brand-name {{
            font-size: 1.08rem;
            font-weight: 700;
            color: #ffffff;
            letter-spacing: -0.01em;
        }}
        .sb-ver {{
            font-size: 0.68rem;
            font-weight: 600;
            background: #343a40;
            color: #adb5bd;
            padding: 2px 6px;
            border-radius: 0.25rem;
            border: 1px solid #495057;
        }}
        .sb-sec-label {{
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #6c757d;
            margin: 1rem 0 0.35rem 0.5rem;
        }}
        .sb-item {{
            display: flex;
            align-items: center;
            gap: 9px;
            padding: 0.35rem 0.6rem;
            font-size: 0.82rem;
            color: #ced4da;
        }}
        .sb-dot {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            display: inline-block;
            flex-shrink: 0;
        }}

        /* Bootstrap 5 Helper Components */
        .bs-page-header {{
            background: #ffffff;
            border: 1px solid #dee2e6;
            border-radius: 0.375rem;
            padding: 1rem 1.25rem;
            box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.04);
            margin-bottom: 0.35rem;
        }}
        .bs-breadcrumb {{
            font-size: 0.78rem;
            color: #6c757d;
            margin-bottom: 4px;
        }}
        .bs-breadcrumb span {{
            color: #0d6efd;
        }}
        .bs-title {{
            font-size: 1.45rem;
            font-weight: 700;
            color: #212529;
            margin: 0;
            line-height: 1.25;
        }}
        .bs-kpi {{
            background: #ffffff;
            border: 1px solid #dee2e6;
            border-left: 4px solid #0d6efd;
            border-radius: 0.375rem;
            padding: 1rem 1.15rem;
            box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.05);
            margin-bottom: 0.25rem;
        }}
        .bs-kpi-primary {{ border-left-color: #0d6efd; }}
        .bs-kpi-danger {{ border-left-color: #dc3545; }}
        .bs-kpi-warning {{ border-left-color: #ffc107; }}
        .bs-kpi-success {{ border-left-color: #198754; }}
        .bs-kpi-label {{
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: #6c757d;
            margin-bottom: 6px;
        }}
        .bs-kpi-val {{
            font-size: 1.65rem;
            font-weight: 700;
            color: #212529;
            line-height: 1.2;
        }}
        .bs-kpi-sub {{
            font-size: 0.78rem;
            color: #6c757d;
            margin-top: 6px;
        }}
        .bs-card {{
            background: #ffffff;
            border: 1px solid #dee2e6;
            border-radius: 0.375rem;
            box-shadow: 0 0.125rem 0.25rem rgba(0, 0, 0, 0.05);
            overflow: hidden;
            margin-bottom: 0.5rem;
        }}
        .bs-card-header {{
            background: #f8f9fa;
            border-bottom: 1px solid #dee2e6;
            padding: 0.75rem 1.1rem;
            font-weight: 600;
            font-size: 0.92rem;
            color: #212529;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .bs-card-body {{
            padding: 1rem 1.1rem;
        }}
        .bs-inline-header {{
            background: #f8f9fa;
            border: 1px solid #e9ecef;
            border-radius: 0.375rem;
            padding: 0.6rem 0.9rem;
            margin-bottom: 0.5rem;
            font-weight: 600;
            font-size: 0.92rem;
            color: #212529;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .bs-badge {{
            display: inline-block;
            padding: 0.28em 0.6em;
            font-size: 0.74rem;
            font-weight: 600;
            line-height: 1;
            border-radius: 0.375rem;
            vertical-align: middle;
        }}
        .bs-badge-primary {{ background: #0d6efd; color: #ffffff; }}
        .bs-badge-danger {{ background: #dc3545; color: #ffffff; }}
        .bs-badge-warning {{ background: #ffc107; color: #212529; }}
        .bs-badge-success {{ background: #198754; color: #ffffff; }}
        .bs-badge-secondary {{ background: #6c757d; color: #ffffff; }}
        .bs-badge-light {{ background: #e9ecef; color: #212529; border: 1px solid #ced4da; }}
        .bs-progress {{
            height: 10px;
            background-color: #e9ecef;
            border-radius: 0.25rem;
            overflow: hidden;
            margin: 6px 0 14px 0;
        }}
        .bs-progress-bar {{
            height: 100%;
            border-radius: 0.25rem;
        }}
        .bs-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.85rem;
        }}
        .bs-table th {{
            background: #f8f9fa;
            border-bottom: 2px solid #dee2e6;
            text-align: left;
            padding: 0.65rem 0.9rem;
            font-weight: 600;
            color: #495057;
        }}
        .bs-table td {{
            border-top: 1px solid #dee2e6;
            padding: 0.7rem 0.9rem;
            color: #212529;
            vertical-align: middle;
        }}
        .bs-table tbody tr:nth-of-type(odd) {{
            background-color: rgba(0, 0, 0, 0.02);
        }}
        .bs-list-item {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.8rem 1rem;
            border: 1px solid #dee2e6;
            border-radius: 0.375rem;
            background: #f8f9fa;
            margin-bottom: 0.65rem;
        }}
        .gr-risk-pill {{
            display: inline-block;
            padding: 0.35rem 0.75rem;
            border-radius: 0.375rem;
            font-weight: 600;
            font-size: 0.85rem;
        }}
        .bento-dark {{
            background: #212529;
            color: #f8f9fa;
            border-radius: 0.5rem;
            padding: 1.15rem 1.25rem;
            border: 1px solid #343a40;
        }}
        .bento-subtile {{
            background: #ffffff;
            color: #212529;
            border-radius: 0.375rem;
            padding: 0.65rem 0.5rem;
            text-align: center;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    with st.sidebar:
        st.markdown(
            f'<div class="sb-brand">'
            f'<div class="sb-brand-left">{ICONS["brand"]}<span class="sb-brand-name">GambleRisk</span></div>'
            f'<span class="sb-ver">BS5</span></div>'
            f'<div class="sb-sec-label">Main Navigation</div>',
            unsafe_allow_html=True,
        )
        nav_keys = [k for k, _, _, _ in NAV_ITEMS]
        nav_labels = {k: f"{icon} {label}" for k, _, label, icon in NAV_ITEMS}
        nav_paths = {k: path for k, path, _, _ in NAV_ITEMS}
        cur_idx = nav_keys.index(active_key) if active_key in nav_keys else 0
        chosen_nav = st.radio(
            "Main Navigation",
            options=nav_keys,
            index=cur_idx,
            format_func=lambda k: nav_labels[k],
            label_visibility="collapsed",
            key=f"bs_nav_{active_key}",
        )
        if chosen_nav != active_key:
            st.switch_page(nav_paths[chosen_nav])

        st.markdown('<div class="sb-sec-label">Active Models</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="sb-item">{ICONS["cpu"]}<span>K-Means (k=5)</span></div>'
            f'<div class="sb-item">{ICONS["layers"]}<span>GMM Full + IForest</span></div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="sb-sec-label">Risk Tiers</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="sb-item"><span class="sb-dot" style="background:#dc3545;"></span><span>High Risk (353)</span></div>'
            '<div class="sb-item"><span class="sb-dot" style="background:#ffc107;"></span><span>Monitor (461)</span></div>'
            '<div class="sb-item"><span class="sb-dot" style="background:#198754;"></span><span>Low Risk (297)</span></div>',
            unsafe_allow_html=True,
        )


def bs_page_header(section: str, title: str, subtitle: str = ""):
    """Render a classic Bootstrap 5 breadcrumb page header card."""
    sub_html = f'<div style="font-size:0.83rem;color:#6c757d;margin-top:3px;">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f'<div class="bs-page-header">'
        f'<div class="bs-breadcrumb"><span>GambleRisk Guard</span> / {section}</div>'
        f'<div class="bs-title">{title}</div>'
        f"{sub_html}</div>",
        unsafe_allow_html=True,
    )
