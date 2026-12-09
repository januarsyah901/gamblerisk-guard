from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pages.shared.scoring import DATA_DIR, load_reference_stats, score_accounts
from pages.shared.ui import inject_theme, svg_concentric_rings, svg_ring

st.set_page_config(page_title="Risk Monitoring | GambleRisk Guard", page_icon="🛡️", layout="wide")
inject_theme()


@st.cache_data
def _load_baseline_scored() -> pd.DataFrame:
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


# Sidebar extra sections matching clean monitoring workspace
with st.sidebar:
    st.markdown('<div class="bento-eyebrow">Data Sources</div>', unsafe_allow_html=True)
    st.caption("● 1,111 UTS Reference Profiles")
    st.caption("● K-Means + GMM + Isolation Forest")
    st.markdown('<div class="bento-eyebrow" style="margin-top:14px;">Risk Tiers</div>', unsafe_allow_html=True)
    st.caption("● Rendah (Low) · Perlu Dipantau · Tinggi · Review Manual")

baseline_df = _load_baseline_scored()
session_batch = st.session_state.get("scored_batch")

# Allow switching between Session Audit (if uploaded) and UTS Baseline
active_label = "UTS Reference (1,111)"
active_df = baseline_df
if session_batch is not None and not session_batch.empty:
    use_session = st.sidebar.toggle("Monitor Session CSV Batch", value=True)
    if use_session:
        active_df = session_batch
        active_label = f"Session Batch ({len(session_batch):,})"

# Compute monitoring metrics
if not active_df.empty and "risk_level" in active_df.columns:
    total_acc = len(active_df)
    low_cnt = int(active_df["risk_level"].eq("Rendah").sum())
    mon_cnt = int(active_df["risk_level"].eq("Perlu Dipantau").sum())
    high_cnt = int(active_df["risk_level"].eq("Tinggi").sum())
    anom_cnt = int(active_df.get("is_anomaly", active_df["risk_level"].eq("Review manual")).sum())
    border_cnt = int(active_df.get("is_borderline", pd.Series(False, index=active_df.index)).sum())
else:
    total_acc, low_cnt, mon_cnt, high_cnt, anom_cnt, border_cnt = 1111, 297, 461, 353, 56, 119

# Top Header Bar
h_left, h_search, h_btn1, h_btn2 = st.columns([2.2, 1.3, 0.9, 0.9], vertical_alignment="center")
with h_left:
    st.markdown(
        f'<h1 style="margin:0;font-size:2.1rem;font-weight:800;letter-spacing:-0.02em;">Hi, Analyst!</h1>'
        f'<div style="color:#71717A;font-size:0.9rem;">Monitoring Scope: <b>{active_label}</b> · {anom_cnt} Priority Alerts</div>',
        unsafe_allow_html=True,
    )
with h_search:
    query = st.text_input("Search account", placeholder="Search account_id...", label_visibility="collapsed")
with h_btn1:
    if st.button("+ Simulate", type="primary", use_container_width=True):
        st.switch_page("pages/1_Single_Profile_Simulator.py")
with h_btn2:
    if st.button("Audit CSV", use_container_width=True):
        st.switch_page("pages/2_Batch_CSV_Auditor.py")

if query and not active_df.empty and "account_id" in active_df.columns:
    matches = active_df[active_df["account_id"].astype(str).str.contains(query.strip(), case=False, na=False)]
    with st.expander(f"Search Results for '{query}' ({len(matches)} found)", expanded=True):
        if matches.empty:
            st.info("No matching account_id found.")
        else:
            cols = [c for c in ["account_id", "segment", "risk_level", "confidence", "total_bets", "avg_bet", "win_rate", "avg_cashout"] if c in matches.columns]
            st.dataframe(matches[cols].head(10), hide_index=True, use_container_width=True)

st.write("")

# ======================== BENTO ROW 1 (3 CARDS) ========================
r1_c1, r1_c2, r1_c3 = st.columns([1.08, 1.02, 1.0], gap="medium")

with r1_c1:
    st.markdown(
        f"""
        <div class="bento-dark" style="min-height:308px;display:flex;flex-direction:column;justify-content:space-between;">
          <div>
            <div class="bento-card-title" style="color:#FAFAFA;">
              <span>Overall Risk</span>
              <span style="font-size:0.8rem;color:#A1A1AA;font-weight:500;">Live Engine</span>
            </div>
            <div style="display:flex;gap:28px;align-items:baseline;margin-top:6px;">
              <div>
                <span style="font-size:2.55rem;font-weight:800;line-height:1;">{total_acc:,}</span>
                <span style="font-size:0.78rem;color:#A1A1AA;margin-left:6px;">Accounts<br>monitored</span>
              </div>
              <div>
                <span style="font-size:2.55rem;font-weight:800;line-height:1;color:#F6C142;">{anom_cnt}</span>
                <span style="font-size:0.78rem;color:#A1A1AA;margin-left:6px;">Anomalies<br>flagged</span>
              </div>
            </div>
          </div>
          <hr style="border:none;border-top:1px solid #2E2E34;margin:14px 0;">
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;">
            <div class="bento-subtile">
              <div style="font-size:0.75rem;color:#71717A;margin-bottom:4px;">● Low</div>
              <div style="font-size:1.55rem;font-weight:800;line-height:1.1;">{low_cnt}</div>
              <div style="font-size:0.72rem;color:#71717A;">Safe tier</div>
            </div>
            <div class="bento-subtile">
              <div style="font-size:0.75rem;color:#71717A;margin-bottom:4px;">◐ Monitor</div>
              <div style="font-size:1.55rem;font-weight:800;line-height:1.1;">{mon_cnt}</div>
              <div style="font-size:0.72rem;color:#71717A;">Exposure</div>
            </div>
            <div class="bento-subtile">
              <div style="font-size:0.75rem;color:#F47C2C;margin-bottom:4px;">◎ High</div>
              <div style="font-size:1.55rem;font-weight:800;line-height:1.1;">{high_cnt}</div>
              <div style="font-size:0.72rem;color:#71717A;">Alert tier</div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with r1_c2:
    with st.container(border=True):
        st.markdown(
            '<div style="display:flex;justify-content:space-between;align-items:center;">'
            '<span style="font-size:1.05rem;font-weight:700;">Segment Exposure Trend</span>'
            '<span style="font-size:0.78rem;color:#71717A;">● Volume &nbsp; ● Loss</span></div>',
            unsafe_allow_html=True,
        )
        segs_short = ["Low Tgt", "Hi Freq", "Hi Stake", "Med Tgt", "Hi Cash"]
        vol_share = [0.6, 6.0, 88.6, 1.0, 3.8]
        loss_pct = [40.4, 51.1, 43.4, 60.6, 60.6]
        fig_trend = go.Figure()
        fig_trend.add_trace(
            go.Scatter(
                x=segs_short, y=vol_share, name="Volume %",
                mode="lines+markers", line=dict(color="#18181B", width=2.8, shape="spline"),
                marker=dict(size=6, color="#18181B"),
            )
        )
        fig_trend.add_trace(
            go.Scatter(
                x=segs_short, y=loss_pct, name="Loss %",
                mode="lines", line=dict(color="#A1A1AA", width=2.0, shape="spline"),
            )
        )
        fig_trend.add_annotation(
            x="Hi Stake", y=88.6, text="88.6%", showarrow=False, yshift=18,
            bgcolor="#18181B", font=dict(color="#FFFFFF", size=11), borderpad=4,
        )
        fig_trend.update_layout(
            margin=dict(l=6, r=6, t=18, b=8),
            height=226,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            xaxis=dict(showgrid=False, tickfont=dict(size=10, color="#71717A")),
            yaxis=dict(showgrid=True, gridcolor="#F1F1F4", tickfont=dict(size=10, color="#A1A1AA"), range=[0, 108]),
        )
        st.plotly_chart(fig_trend, use_container_width=True, config={"displayModeBar": False})

with r1_c3:
    with st.container(border=True):
        if not active_df.empty and {"total_bets", "avg_bet", "risk_level"}.issubset(active_df.columns):
            tmp = active_df.copy()
            tmp["vol"] = tmp["total_bets"].astype(float) * tmp["avg_bet"].astype(float)
            tot_v = tmp["vol"].sum() or 1.0
            mon_v_pct = float(tmp.loc[tmp["risk_level"].eq("Perlu Dipantau"), "vol"].sum() / tot_v * 100)
            high_a_pct = float(high_cnt / max(total_acc, 1) * 100)
            anom_a_pct = float(anom_cnt / max(total_acc, 1) * 100)
        else:
            mon_v_pct, high_a_pct, anom_a_pct = 88.6, 31.8, 5.0

        ring_svg = svg_concentric_rings(mon_v_pct, high_a_pct, anom_a_pct * 4, f"{mon_v_pct:.0f}%", "Exposure")
        st.markdown(
            f"""
            <div>
              <div style="font-size:1.05rem;font-weight:700;">Exposure Progress</div>
              <div style="font-size:0.78rem;color:#71717A;margin-bottom:10px;">Concentrated in High Stake tier</div>
              <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
                <div style="font-size:0.82rem;line-height:1.9;">
                  <div><span style="color:#18181B;">●</span> Monitor Vol: <b>{mon_v_pct:.1f}%</b></div>
                  <div><span style="color:#71717A;">●</span> High Risk: <b>{high_a_pct:.1f}%</b></div>
                  <div><span style="color:#F47C2C;">●</span> Anomalies: <b>{anom_cnt}</b></div>
                </div>
                <div>{ring_svg}</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        report_csv = active_df.to_csv(index=False).encode("utf-8") if not active_df.empty else b""
        st.download_button(
            "Download Report ↓",
            report_csv,
            file_name="gamblerisk_monitoring_report.csv",
            mime="text/csv",
            use_container_width=True,
        )

st.write("")

# ======================== BENTO ROW 2 (CHECKLIST + QUEUE) ========================
r2_left, r2_right = st.columns([1.05, 1.95], gap="medium")

with r2_left:
    with st.container(border=True):
        c_title, c_ring = st.columns([0.78, 0.22], vertical_alignment="center")
        # Read current checklist states
        checks = [
            ("chk_anom", f"Review {anom_cnt} Isolation Forest anomalies"),
            ("chk_border", f"Inspect {border_cnt} borderline accounts (< 60%)"),
            ("chk_whale", "Verify High Stake turnover caps (88.6%)"),
            ("chk_export", "Export audit CSV & escalate High Risk"),
        ]
        done_cnt = sum(1 for k, _ in checks if st.session_state.get(k, k == "chk_anom"))
        pct_done = (done_cnt / len(checks)) * 100
        with c_title:
            st.markdown('<div style="font-size:1.05rem;font-weight:700;">Compliance goals:</div>', unsafe_allow_html=True)
        with c_ring:
            st.markdown(svg_ring(pct_done, f"{done_cnt}/{len(checks)}", size=40, stroke_color="#18181B", track_color="#E4E4E7", text_color="#18181B"), unsafe_allow_html=True)
        for key, label in checks:
            st.checkbox(label, value=(key == "chk_anom"), key=key)

with r2_right:
    q_head_l, q_head_r = st.columns([0.7, 0.3], vertical_alignment="center")
    with q_head_l:
        st.markdown(f'<div style="font-size:1.12rem;font-weight:700;padding-top:4px;">Accounts in Review ({min(anom_cnt, 2)} shown)</div>', unsafe_allow_html=True)
    with q_head_r:
        st.page_link("pages/3_Analytics_Dashboard.py", label="Open dashboard ›", use_container_width=True)

    q1, q2, q3 = st.columns(3, gap="small")
    # Pick top 2 priority accounts from active_df
    if not active_df.empty and {"account_id", "avg_cashout", "avg_bet"}.issubset(active_df.columns):
        top_cash = active_df.sort_values("avg_cashout", ascending=False).iloc[0]
        top_bet = active_df.sort_values("avg_bet", ascending=False).iloc[0]
        card1_id, card1_seg, card1_meta = str(top_cash["account_id"]), str(top_cash.get("segment", "Target Cashout Tinggi")), f"Cashout {float(top_cash['avg_cashout']):.1f}x · Win {float(top_cash['win_rate'])*100:.0f}%"
        card2_id, card2_seg, card2_meta = str(top_bet["account_id"]), str(top_bet.get("segment", "Taruhan Nominal Tinggi")), f"Avg Bet {float(top_bet['avg_bet']):,.0f} bits"
    else:
        card1_id, card1_seg, card1_meta = "Outlier #1", "Target Cashout Tinggi", "Cashout 50.0x · Win 2%"
        card2_id, card2_seg, card2_meta = "Whale #1", "Taruhan Nominal Tinggi", "Avg Bet 259,926 bits"

    with q1:
        st.markdown(
            f"""
            <div class="bento-queue-card">
              <div style="display:flex;justify-content:space-between;color:#71717A;font-size:0.82rem;margin-bottom:10px;">
                <span>🛡️ Priority #1</span><span>•••</span>
              </div>
              <div style="font-size:1.02rem;font-weight:700;line-height:1.25;">{card1_id}</div>
              <div style="font-size:0.78rem;color:#52525B;margin-top:4px;">{card1_seg}</div>
              <div style="font-size:0.75rem;color:#A1A1AA;margin-top:16px;">{card1_meta}</div>
              <div class="bento-bell">🔔</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with q2:
        st.markdown(
            f"""
            <div class="bento-queue-card">
              <div style="display:flex;justify-content:space-between;color:#71717A;font-size:0.82rem;margin-bottom:10px;">
                <span>⚡ Priority #2</span><span>•••</span>
              </div>
              <div style="font-size:1.02rem;font-weight:700;line-height:1.25;">{card2_id}</div>
              <div style="font-size:0.78rem;color:#52525B;margin-top:4px;">{card2_seg}</div>
              <div style="font-size:0.75rem;color:#A1A1AA;margin-top:16px;">{card2_meta}</div>
              <div class="bento-bell bento-bell-light">🔔</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with q3:
        st.markdown(
            """
            <div class="bento-dashed" style="min-height:158px;display:flex;flex-direction:column;justify-content:center;align-items:center;">
              <div style="font-size:1.2rem;font-weight:700;color:#52525B;">+ Simulate</div>
              <div style="font-size:0.78rem;color:#71717A;margin-top:4px;">Test custom account</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link("pages/1_Single_Profile_Simulator.py", label="Open Simulator", icon="🎯", use_container_width=True)

st.write("")

# ======================== BENTO ROW 3 (DARK SEGMENT CARDS) ========================
s_head_l, s_head_r = st.columns([0.75, 0.25], vertical_alignment="center")
with s_head_l:
    st.markdown('<div style="font-size:1.12rem;font-weight:700;">Priority Behavioral Segments</div>', unsafe_allow_html=True)
with s_head_r:
    st.page_link("pages/2_Batch_CSV_Auditor.py", label="Batch CSV Audit ›", use_container_width=True)

seg_cards = [
    ("Target Cashout Tinggi", "● High Risk (61% rugi)", "14%", 14.0, "n=109 · Median cashout 9.05x · ROI -23.3%"),
    ("Taruhan Nominal Tinggi", "● Monitor (88.6% vol)", "60%", 60.0, "n=226 · Median avg bet 2,225 bits · ROI +7.1%"),
    ("Target Menengah", "● High Risk (61% rugi)", "33%", 33.0, "n=244 · Median cashout 2.30x · ROI -24.6%"),
]
sc1, sc2, sc3 = st.columns(3, gap="medium")
for col, (title, status, ring_txt, ring_val, desc) in zip((sc1, sc2, sc3), seg_cards):
    with col:
        ring = svg_ring(ring_val, ring_txt, size=44, stroke_color="#FAFAFA", track_color="#3F3F46", text_color="#FAFAFA")
        st.markdown(
            f"""
            <div class="bento-dark" style="padding:18px 20px;">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                  <div style="font-size:1.05rem;font-weight:700;color:#FAFAFA;">{title}</div>
                  <div style="font-size:0.78rem;color:#A1A1AA;margin-top:4px;">{status}</div>
                </div>
                <div>{ring}</div>
              </div>
              <div style="font-size:0.78rem;color:#71717A;margin-top:12px;">{desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.write("")
st.info("Results are behavioral indications for analyst review, not a diagnosis of any individual.", icon="ℹ️")
