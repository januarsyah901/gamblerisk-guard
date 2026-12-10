import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pages.shared.scoring import DATA_DIR, score_accounts
from pages.shared.ui import ICONS, bs_page_header, setup_shell

st.set_page_config(
    page_title="Dashboard | GambleRisk Guard",
    page_icon=":material/shield:",
    layout="wide",
    initial_sidebar_state="expanded",
)
setup_shell("monitoring")


@st.cache_data(show_spinner=False)
def _load_baseline() -> pd.DataFrame:
    ref_path = DATA_DIR / "reference_profiles.csv"
    if not ref_path.exists():
        return pd.DataFrame()
    df = pd.read_csv(ref_path)
    try:
        scored = score_accounts(df[["account_id", "total_bets", "avg_bet", "win_rate", "avg_cashout"]])
        scored["total_profit"] = df.get("total_profit", 0.0)
        return scored
    except Exception:
        return df


@st.cache_data(show_spinner=False)
def _to_csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8") if not df.empty else b""


@st.cache_data(show_spinner=False)
def _exposure_trend_fig() -> go.Figure:
    segs = ["Low Target", "High Freq", "High Stake", "Mid Target", "High Cashout"]
    vol_y = [0.6, 6.0, 88.6, 1.0, 3.8]
    loss_y = [40.4, 51.1, 43.4, 60.6, 60.6]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=segs,
            y=vol_y,
            name="Volume Share (%)",
            marker_color="#0d6efd",
            opacity=0.88,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=segs,
            y=loss_y,
            name="Loss Rate (%)",
            mode="lines+markers",
            line=dict(color="#dc3545", width=2.5),
            marker=dict(size=7, color="#dc3545"),
        )
    )
    fig.update_layout(
        margin=dict(l=12, r=12, t=20, b=32),
        height=260,
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(showgrid=False, linecolor="#dee2e6", tickfont=dict(size=11, color="#495057")),
        yaxis=dict(gridcolor="#e9ecef", range=[0, 108], ticksuffix="%", tickfont=dict(size=11, color="#6c757d")),
    )
    return fig


@st.fragment
def _render_compliance_checklist(anom_cnt: int, border_cnt: int) -> None:
    with st.container(border=True):
        checks = [
            ("g_anom", f"Review {anom_cnt} flagged anomalies"),
            ("g_border", f"Check {border_cnt} borderline (< 60%)"),
            ("g_stake", "Audit High Stake caps (88.6%)"),
            ("g_report", "Export CSV compliance log"),
        ]
        done = sum(1 for k, _ in checks if st.session_state.get(k, k == "g_anom"))
        pct_done = int((done / len(checks)) * 100)
        st.markdown(
            f'<div class="bs-inline-header"><span>{ICONS["list"]} &nbsp;Compliance Checklist</span>'
            f'<span class="bs-badge bs-badge-primary">{done}/{len(checks)}</span></div>'
            f'<div class="bs-progress"><div class="bs-progress-bar" style="width:{pct_done}%;background:#0d6efd;"></div></div>',
            unsafe_allow_html=True,
        )
        for key, label in checks:
            st.checkbox(label, value=(key == "g_anom"), key=key)


baseline_df = _load_baseline()
session_batch = st.session_state.get("scored_batch")
active_df = baseline_df
dataset_label = "Reference Baseline"
if session_batch is not None and not session_batch.empty:
    if st.sidebar.toggle("Use Session Batch", value=True):
        active_df = session_batch
        dataset_label = "Active Session Batch"

if not active_df.empty and "risk_level" in active_df.columns:
    total_acc = len(active_df)
    low_cnt = int(active_df["risk_level"].eq("Rendah").sum())
    mon_cnt = int(active_df["risk_level"].eq("Perlu Dipantau").sum())
    high_cnt = int(active_df["risk_level"].eq("Tinggi").sum())
    anom_cnt = int(active_df.get("is_anomaly", active_df["risk_level"].eq("Review manual")).sum())
    border_cnt = int(active_df.get("is_borderline", pd.Series(False, index=active_df.index)).sum())
else:
    total_acc, low_cnt, mon_cnt, high_cnt, anom_cnt, border_cnt = 1111, 297, 461, 353, 56, 119

if not active_df.empty and {"total_bets", "avg_bet", "risk_level"}.issubset(active_df.columns):
    tmp = active_df.copy()
    tmp["vol"] = tmp["total_bets"].astype(float) * tmp["avg_bet"].astype(float)
    tot_v = tmp["vol"].sum() or 1.0
    mon_v_pct = float(tmp.loc[tmp["risk_level"].eq("Perlu Dipantau"), "vol"].sum() / tot_v * 100)
    high_p = float(high_cnt / max(total_acc, 1) * 100)
    anom_p = float(anom_cnt / max(total_acc, 1) * 100)
else:
    mon_v_pct, high_p, anom_p = 88.6, 31.8, 5.0

# ======================== TOP NAVBAR / HEADER ========================
h_left, h_search, h_btn = st.columns([2.1, 1.3, 0.7], vertical_alignment="center")
with h_left:
    bs_page_header("Dashboard", "Risk Monitoring Overview", f"Source: {dataset_label} | {total_acc:,} accounts tracked")
with h_search:
    query = st.text_input("Search", placeholder="Search account_id...", label_visibility="collapsed")
with h_btn:
    if st.button("+ Simulate", type="primary", use_container_width=True):
        st.switch_page("pages/1_Single_Profile_Simulator.py")

if query and not active_df.empty and "account_id" in active_df.columns:
    hits = active_df[active_df["account_id"].astype(str).str.contains(query.strip(), case=False, na=False)]
    with st.container(border=True):
        st.markdown(
            f'<div class="bs-inline-header"><span>Search Results: <code>{query}</code></span>'
            f'<span class="bs-badge bs-badge-primary">{len(hits)} matched</span></div>',
            unsafe_allow_html=True,
        )
        if hits.empty:
            st.caption("No account_id matched.")
        else:
            cols = [c for c in ["account_id", "segment", "risk_level", "confidence", "total_bets", "avg_bet", "win_rate", "avg_cashout"] if c in hits.columns]
            st.dataframe(hits[cols].head(8), hide_index=True, use_container_width=True)

# ======================== ROW 1: 4 BOOTSTRAP KPI CARDS ========================
k1, k2, k3, k4 = st.columns(4, gap="medium")
with k1:
    st.markdown(
        f'<div class="bs-kpi bs-kpi-primary">'
        f'<div class="bs-kpi-label">Total Accounts</div>'
        f'<div class="bs-kpi-val">{total_acc:,}</div>'
        f'<div class="bs-kpi-sub"><span class="bs-badge bs-badge-danger">{anom_cnt} anomalies</span> flagged</div>'
        f"</div>",
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f'<div class="bs-kpi bs-kpi-danger">'
        f'<div class="bs-kpi-label">High Risk Tier</div>'
        f'<div class="bs-kpi-val">{high_cnt:,}</div>'
        f'<div class="bs-kpi-sub">{high_p:.1f}% of monitored accounts</div>'
        f"</div>",
        unsafe_allow_html=True,
    )
with k3:
    mon_p = float(mon_cnt / max(total_acc, 1) * 100)
    st.markdown(
        f'<div class="bs-kpi bs-kpi-warning">'
        f'<div class="bs-kpi-label">Monitor Tier</div>'
        f'<div class="bs-kpi-val">{mon_cnt:,}</div>'
        f'<div class="bs-kpi-sub">{mon_p:.1f}% share | {mon_v_pct:.1f}% volume</div>'
        f"</div>",
        unsafe_allow_html=True,
    )
with k4:
    low_p = float(low_cnt / max(total_acc, 1) * 100)
    st.markdown(
        f'<div class="bs-kpi bs-kpi-success">'
        f'<div class="bs-kpi-label">Low Risk Tier</div>'
        f'<div class="bs-kpi-val">{low_cnt:,}</div>'
        f'<div class="bs-kpi-sub">{low_p:.1f}% share | {border_cnt} borderline</div>'
        f"</div>",
        unsafe_allow_html=True,
    )

# ======================== ROW 2: SHUFFLED 5 / 7 SPLIT ========================
r2_left, r2_right = st.columns([5, 7], gap="medium")

with r2_left:
    _render_compliance_checklist(anom_cnt, border_cnt)

    with st.container(border=True):
        st.markdown(
            f'<div class="bs-inline-header"><span>{ICONS["shield"]} &nbsp;Risk Concentration</span>'
            f'<span class="bs-badge bs-badge-secondary">Breakdown</span></div>'
            f'<div style="font-size:0.8rem;display:flex;justify-content:space-between;"><span>Monitor Volume</span><b>{mon_v_pct:.1f}%</b></div>'
            f'<div class="bs-progress"><div class="bs-progress-bar" style="width:{min(mon_v_pct, 100):.1f}%;background:#ffc107;"></div></div>'
            f'<div style="font-size:0.8rem;display:flex;justify-content:space-between;"><span>High Risk Accounts</span><b>{high_p:.1f}%</b></div>'
            f'<div class="bs-progress"><div class="bs-progress-bar" style="width:{min(high_p, 100):.1f}%;background:#dc3545;"></div></div>'
            f'<div style="font-size:0.8rem;display:flex;justify-content:space-between;"><span>Flagged Anomalies</span><b>{anom_p:.1f}%</b></div>'
            f'<div class="bs-progress"><div class="bs-progress-bar" style="width:{min(anom_p * 5, 100):.1f}%;background:#0d6efd;"></div></div>',
            unsafe_allow_html=True,
        )
        csv_bytes = _to_csv_bytes(active_df)
        st.download_button(
            "Download Report (CSV)",
            csv_bytes,
            file_name="gamblerisk_report.csv",
            mime="text/csv",
            use_container_width=True,
        )

with r2_right:
    st.markdown(
        f"""
        <div class="bs-card" style="margin-bottom:0.75rem;">
          <div class="bs-card-header">
            <span>{ICONS["grid"]} &nbsp;Priority Segments Summary</span>
            <span class="bs-badge bs-badge-light">Top 3 Tiers</span>
          </div>
          <div class="bs-card-body" style="padding:0;">
            <table class="bs-table">
              <thead>
                <tr>
                  <th>Segment</th>
                  <th>Risk Level</th>
                  <th>Accounts</th>
                  <th>Key Indicator</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td><b>Target Cashout Tinggi</b></td>
                  <td><span class="bs-badge bs-badge-danger">High Risk</span></td>
                  <td>109</td>
                  <td>Median cashout 9.05x | 61% losing players</td>
                </tr>
                <tr>
                  <td><b>Taruhan Nominal Tinggi</b></td>
                  <td><span class="bs-badge bs-badge-warning">Monitor</span></td>
                  <td>226</td>
                  <td>88.6% turnover share | Avg bet 2,225 bits</td>
                </tr>
                <tr>
                  <td><b>Target Menengah</b></td>
                  <td><span class="bs-badge bs-badge-danger">High Risk</span></td>
                  <td>244</td>
                  <td>Median cashout 2.30x | ROI -24.6%</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not active_df.empty and {"account_id", "avg_cashout", "avg_bet"}.issubset(active_df.columns):
        top_cash = active_df.sort_values("avg_cashout", ascending=False).iloc[0]
        top_bet = active_df.sort_values("avg_bet", ascending=False).iloc[0]
        q1_id, q1_seg, q1_meta = (
            str(top_cash["account_id"]),
            str(top_cash.get("segment", "Target Cashout Tinggi")),
            f"{float(top_cash['avg_cashout']):.1f}x | Win {float(top_cash['win_rate'])*100:.0f}%",
        )
        q2_id, q2_seg, q2_meta = (
            str(top_bet["account_id"]),
            str(top_bet.get("segment", "Taruhan Nominal Tinggi")),
            f"{float(top_bet['avg_bet']):,.0f} bits avg",
        )
    else:
        q1_id, q1_seg, q1_meta = "Outlier #1", "Target Cashout Tinggi", "50.0x | Win 2%"
        q2_id, q2_seg, q2_meta = "Whale #1", "Taruhan Nominal Tinggi", "259,926 bits avg"

    with st.container(border=True):
        st.markdown(
            f'<div class="bs-inline-header"><span>{ICONS["alert"]} &nbsp;Accounts in Review Queue</span>'
            f'<span class="bs-badge bs-badge-danger">{anom_cnt} flagged</span></div>'
            f'<div class="bs-list-item">'
            f'<div><div style="font-weight:700;font-size:0.9rem;">{q1_id} <span class="bs-badge bs-badge-danger">Outlier</span></div>'
            f'<div style="font-size:0.78rem;color:#6c757d;">{q1_seg}</div></div>'
            f'<div style="font-size:0.8rem;font-weight:600;color:#495057;">{q1_meta}</div></div>'
            f'<div class="bs-list-item">'
            f'<div><div style="font-weight:700;font-size:0.9rem;">{q2_id} <span class="bs-badge bs-badge-warning">Whale</span></div>'
            f'<div style="font-size:0.78rem;color:#6c757d;">{q2_seg}</div></div>'
            f'<div style="font-size:0.8rem;font-weight:600;color:#495057;">{q2_meta}</div></div>',
            unsafe_allow_html=True,
        )
        st.page_link("pages/2_Batch_CSV_Auditor.py", label="Open Batch Audit Archive", use_container_width=True)

# ======================== ROW 3: BOTTOM 8 / 4 SPLIT ========================
r3_left, r3_right = st.columns([8, 4], gap="medium")

with r3_left:
    with st.container(border=True):
        st.markdown(
            f'<div class="bs-inline-header"><span>{ICONS["chart"]} &nbsp;Exposure Trend by Segment</span>'
            f'<span class="bs-badge bs-badge-primary">Volume vs Loss Rate</span></div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(_exposure_trend_fig(), use_container_width=True, config={"displayModeBar": False})

with r3_right:
    with st.container(border=True):
        st.markdown(
            f'<div class="bs-inline-header"><span>{ICONS["activity"]} &nbsp;Quick Actions</span>'
            f'<span class="bs-badge bs-badge-success">Online</span></div>',
            unsafe_allow_html=True,
        )
        st.caption("Jump directly to scoring tools or full cluster diagnostics.")
        st.page_link("pages/1_Single_Profile_Simulator.py", label="Run Single Profile Simulator", use_container_width=True)
        st.page_link("pages/2_Batch_CSV_Auditor.py", label="Upload Batch CSV for Audit", use_container_width=True)
        st.page_link("pages/3_Analytics_Dashboard.py", label="Open PCA & Segment Statistics", use_container_width=True)
