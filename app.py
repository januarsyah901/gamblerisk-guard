import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from pages.shared.scoring import DATA_DIR, score_accounts
from pages.shared.ui import ICONS, setup_shell, svg_concentric_rings, svg_ring

st.set_page_config(page_title="Dashboard | GambleRisk Guard", page_icon=":material/shield:", layout="wide")
setup_shell("monitoring")


@st.cache_data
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


baseline_df = _load_baseline()
session_batch = st.session_state.get("scored_batch")
active_df = baseline_df
if session_batch is not None and not session_batch.empty:
    if st.sidebar.toggle("Use Session Batch", value=True):
        active_df = session_batch

if not active_df.empty and "risk_level" in active_df.columns:
    total_acc = len(active_df)
    low_cnt = int(active_df["risk_level"].eq("Rendah").sum())
    mon_cnt = int(active_df["risk_level"].eq("Perlu Dipantau").sum())
    high_cnt = int(active_df["risk_level"].eq("Tinggi").sum())
    anom_cnt = int(active_df.get("is_anomaly", active_df["risk_level"].eq("Review manual")).sum())
    border_cnt = int(active_df.get("is_borderline", pd.Series(False, index=active_df.index)).sum())
else:
    total_acc, low_cnt, mon_cnt, high_cnt, anom_cnt, border_cnt = 1111, 297, 461, 353, 56, 119

# ======================== TOP BAR ========================
t_greet, t_search, t_cta, t_icons = st.columns([1.9, 1.35, 0.72, 0.58], vertical_alignment="center")
with t_greet:
    st.markdown(
        '<div style="font-size:1.85rem;font-weight:800;letter-spacing:-0.025em;color:#1C1C1F;">Hi, Analyst!</div>',
        unsafe_allow_html=True,
    )
with t_search:
    query = st.text_input("Search", placeholder="Search account_id...", label_visibility="collapsed")
with t_cta:
    if st.button("+ Simulate", type="primary", use_container_width=True):
        st.switch_page("pages/1_Single_Profile_Simulator.py")
with t_icons:
    st.markdown(
        f'<div style="display:flex;gap:8px;justify-content:flex-end;align-items:center;">'
        f'<span class="top-icon-btn" title="{anom_cnt} Anomalies">{ICONS["bell"]}</span>'
        f'<span class="top-icon-btn" style="background:#1C1C1F;color:#FFF;font-size:0.75rem;font-weight:700;">JA</span>'
        f"</div>",
        unsafe_allow_html=True,
    )

if query and not active_df.empty and "account_id" in active_df.columns:
    hits = active_df[active_df["account_id"].astype(str).str.contains(query.strip(), case=False, na=False)]
    with st.container(border=True):
        st.markdown(f"**Search results for `{query}`** ({len(hits)} matched)")
        if hits.empty:
            st.caption("No account_id matched.")
        else:
            cols = [c for c in ["account_id", "segment", "risk_level", "confidence", "total_bets", "avg_bet", "win_rate", "avg_cashout"] if c in hits.columns]
            st.dataframe(hits[cols].head(8), hide_index=True, use_container_width=True)

# ======================== ROW 1: 3 BALANCED BENTO CARDS ========================
c1, c2, c3 = st.columns([1.08, 1.02, 1.0], gap="small")

with c1:
    st.markdown(
        f"""
        <div class="bento-dark" style="height:294px;display:flex;flex-direction:column;justify-content:space-between;">
          <div>
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
              <span style="font-size:1.02rem;font-weight:700;">Overall Information</span>
              <span style="display:flex;gap:10px;color:#A1A1AA;">{ICONS["share"]}{ICONS["more"]}</span>
            </div>
            <div style="display:flex;gap:26px;align-items:center;">
              <div style="display:flex;align-items:center;gap:8px;">
                <span style="font-size:2.35rem;font-weight:800;line-height:1;">{total_acc:,}</span>
                <span style="font-size:0.74rem;color:#A1A1AA;line-height:1.25;">Accounts<br>monitored</span>
              </div>
              <div style="display:flex;align-items:center;gap:8px;">
                <span style="font-size:2.35rem;font-weight:800;line-height:1;">{anom_cnt}</span>
                <span style="font-size:0.74rem;color:#A1A1AA;line-height:1.25;">Anomalies<br>flagged</span>
              </div>
            </div>
          </div>
          <hr style="border:none;border-top:1px solid #2E2E34;margin:8px 0;">
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;">
            <div class="bento-subtile">
              <div style="color:#1C1C1F;margin-bottom:6px;">{ICONS["target"]}</div>
              <div style="font-size:1.45rem;font-weight:800;line-height:1.1;">{low_cnt}</div>
              <div style="font-size:0.7rem;color:#71717A;margin-top:2px;">Low Risk</div>
            </div>
            <div class="bento-subtile">
              <div style="color:#1C1C1F;margin-bottom:6px;">{ICONS["loader"]}</div>
              <div style="font-size:1.45rem;font-weight:800;line-height:1.1;">{mon_cnt}</div>
              <div style="font-size:0.7rem;color:#71717A;margin-top:2px;">Monitor</div>
            </div>
            <div class="bento-subtile">
              <div style="color:#1C1C1F;margin-bottom:6px;">{ICONS["shield"]}</div>
              <div style="font-size:1.45rem;font-weight:800;line-height:1.1;">{high_cnt}</div>
              <div style="font-size:0.7rem;color:#71717A;margin-top:2px;">High Risk</div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with c2:
    with st.container(border=True, height=294):
        st.markdown(
            f'<div style="display:flex;justify-content:space-between;align-items:center;">'
            f'<span style="font-size:1.02rem;font-weight:700;">Exposure trend</span>'
            f'<span style="color:#52525B;">{ICONS["pie"]}</span></div>'
            f'<div style="font-size:0.74rem;color:#71717A;margin-top:2px;">'
            f'<span style="color:#1C1C1F;">●</span> Volume &nbsp;&nbsp;<span style="color:#A1A1AA;">●</span> Loss rate</div>',
            unsafe_allow_html=True,
        )
        segs = ["LT", "HF", "HS", "MT", "HC"]
        vol_y = [0.6, 6.0, 88.6, 1.0, 3.8]
        loss_y = [40.4, 51.1, 43.4, 60.6, 60.6]
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=segs, y=vol_y, mode="lines",
                line=dict(color="#1C1C1F", width=2.4, shape="spline"),
                fill="tozeroy", fillcolor="rgba(28,28,31,0.04)",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=segs, y=loss_y, mode="lines",
                line=dict(color="#A1A1AA", width=1.8, shape="spline"),
            )
        )
        fig.add_annotation(
            x="HS", y=88.6, text="+88.6%", showarrow=False, yshift=16,
            bgcolor="#1C1C1F", font=dict(color="#FFFFFF", size=10), borderpad=4,
        )
        fig.update_layout(
            margin=dict(l=4, r=4, t=12, b=4),
            height=196,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            xaxis=dict(showgrid=False, tickfont=dict(size=10, color="#52525B")),
            yaxis=dict(showgrid=False, showticklabels=False, range=[0, 112]),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

with c3:
    with st.container(border=True, height=294):
        if not active_df.empty and {"total_bets", "avg_bet", "risk_level"}.issubset(active_df.columns):
            tmp = active_df.copy()
            tmp["vol"] = tmp["total_bets"].astype(float) * tmp["avg_bet"].astype(float)
            tot_v = tmp["vol"].sum() or 1.0
            mon_v_pct = float(tmp.loc[tmp["risk_level"].eq("Perlu Dipantau"), "vol"].sum() / tot_v * 100)
            high_p = float(high_cnt / max(total_acc, 1) * 100)
            anom_p = float(anom_cnt / max(total_acc, 1) * 100)
        else:
            mon_v_pct, high_p, anom_p = 88.6, 31.8, 5.0

        ring = svg_concentric_rings(mon_v_pct, high_p, min(anom_p * 5, 100), f"{mon_v_pct:.0f}%", "Exposure")
        st.markdown(
            f"""
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span style="font-size:1.02rem;font-weight:700;">Risk concentration</span>
              <span style="color:#52525B;">{ICONS["trend"]}</span>
            </div>
            <div style="font-size:0.74rem;color:#71717A;margin-bottom:4px;"><b>+{mon_v_pct:.1f}%</b> concentrated in Monitor tier</div>
            <div style="display:flex;align-items:center;justify-content:space-between;margin:4px 0 8px 0;">
              <div style="font-size:0.78rem;line-height:1.9;color:#3F3F46;">
                <div><span style="color:#1C1C1F;">●</span> Monitor Vol</div>
                <div><span style="color:#71717A;">●</span> High Risk</div>
                <div><span style="color:#A1A1AA;">●</span> Anomalies</div>
              </div>
              <div>{ring}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        csv_bytes = active_df.to_csv(index=False).encode("utf-8") if not active_df.empty else b""
        st.download_button(
            "Download Report  ↓",
            csv_bytes,
            file_name="gamblerisk_report.csv",
            mime="text/csv",
            use_container_width=True,
        )

# ======================== ROW 2: CHECKLIST + PRIORITY QUEUE ========================
r2_l, r2_r = st.columns([1.05, 2.05], gap="small")

with r2_l:
    with st.container(border=True, height=224):
        checks = [
            ("g_anom", f"Review {anom_cnt} flagged anomalies"),
            ("g_border", f"Check {border_cnt} borderline (< 60%)"),
            ("g_stake", "Audit High Stake caps (88.6%)"),
            ("g_report", "Export CSV compliance log"),
        ]
        done = sum(1 for k, _ in checks if st.session_state.get(k, k == "g_anom"))
        ring_sm = svg_ring((done / len(checks)) * 100, f"{done}/{len(checks)}", size=34, stroke="#1C1C1F", track="#E4E4E7", text="#1C1C1F")
        st.markdown(
            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">'
            f'<span style="font-size:1.0rem;font-weight:700;">Compliance goals:</span>'
            f'<span style="display:flex;align-items:center;gap:8px;color:#52525B;">{ring_sm}{ICONS["edit"]}</span></div>',
            unsafe_allow_html=True,
        )
        for key, label in checks:
            st.checkbox(label, value=(key == "g_anom"), key=key)

with r2_r:
    qh_l, qh_r = st.columns([0.72, 0.28], vertical_alignment="center")
    with qh_l:
        st.markdown(
            f'<div style="font-size:1.05rem;font-weight:700;padding:2px 0 4px 2px;">Accounts in review ({anom_cnt})</div>',
            unsafe_allow_html=True,
        )
    with qh_r:
        st.page_link("pages/2_Batch_CSV_Auditor.py", label="Open archive ›", use_container_width=True)

    if not active_df.empty and {"account_id", "avg_cashout", "avg_bet"}.issubset(active_df.columns):
        top_cash = active_df.sort_values("avg_cashout", ascending=False).iloc[0]
        top_bet = active_df.sort_values("avg_bet", ascending=False).iloc[0]
        q1_id, q1_seg, q1_meta = str(top_cash["account_id"]), str(top_cash.get("segment", "Target Cashout Tinggi")), f"{float(top_cash['avg_cashout']):.1f}x · Win {float(top_cash['win_rate'])*100:.0f}%"
        q2_id, q2_seg, q2_meta = str(top_bet["account_id"]), str(top_bet.get("segment", "Taruhan Nominal Tinggi")), f"{float(top_bet['avg_bet']):,.0f} bits avg"
    else:
        q1_id, q1_seg, q1_meta = "Outlier #1", "Target Cashout Tinggi", "50.0x · Win 2%"
        q2_id, q2_seg, q2_meta = "Whale #1", "Taruhan Nominal Tinggi", "259,926 bits avg"

    qc1, qc2, qc3 = st.columns(3, gap="small")
    with qc1:
        st.markdown(
            f"""
            <div class="bento-qcard">
              <div style="display:flex;justify-content:space-between;color:#1C1C1F;">
                {ICONS["alert"]}<span style="color:#71717A;">{ICONS["more_h"]}</span>
              </div>
              <div>
                <div style="font-size:0.98rem;font-weight:700;line-height:1.25;">{q1_id}</div>
                <div style="font-size:0.75rem;color:#71717A;margin-top:3px;">{q1_seg}</div>
              </div>
              <div style="font-size:0.74rem;color:#A1A1AA;">{q1_meta}</div>
              <div class="bento-bell-dark">{ICONS["bell"]}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with qc2:
        st.markdown(
            f"""
            <div class="bento-qcard">
              <div style="display:flex;justify-content:space-between;color:#1C1C1F;">
                {ICONS["activity"]}<span style="color:#71717A;">{ICONS["more_h"]}</span>
              </div>
              <div>
                <div style="font-size:0.98rem;font-weight:700;line-height:1.25;">{q2_id}</div>
                <div style="font-size:0.75rem;color:#71717A;margin-top:3px;">{q2_seg}</div>
              </div>
              <div style="font-size:0.74rem;color:#A1A1AA;">{q2_meta}</div>
              <div class="bento-bell-lite">{ICONS["bell"]}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with qc3:
        st.markdown(
            """
            <div class="bento-dashed">
              <div style="font-size:0.95rem;font-weight:700;color:#3F3F46;">+ Add simulation</div>
              <div style="font-size:0.74rem;color:#71717A;margin-top:3px;">Score new account</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# ======================== ROW 3: LAST / PRIORITY SEGMENTS ========================
sh_l, sh_r = st.columns([0.82, 0.18], vertical_alignment="center")
with sh_l:
    st.markdown('<div style="font-size:1.05rem;font-weight:700;padding-top:2px;">Priority Segments</div>', unsafe_allow_html=True)
with sh_r:
    st.markdown(
        f'<div style="display:flex;justify-content:flex-end;gap:10px;align-items:center;color:#52525B;font-size:0.8rem;">'
        f'<span>Sort by ▾</span>{ICONS["grid"]}{ICONS["list"]}</div>',
        unsafe_allow_html=True,
    )

seg_cards = [
    ("Target Cashout Tinggi", "● High Risk", 14.0, "14%", "n=109 · Median cashout 9.05x · 61% losing players"),
    ("Taruhan Nominal Tinggi", "● Monitor", 60.0, "60%", "n=226 · 88.6% turnover share · Avg bet 2,225 bits"),
    ("Target Menengah", "● High Risk", 33.0, "33%", "n=244 · Median cashout 2.30x · ROI -24.6%"),
]
sc1, sc2, sc3 = st.columns(3, gap="small")
for col, (title, badge, pct, ring_txt, desc) in zip((sc1, sc2, sc3), seg_cards):
    with col:
        ring_s = svg_ring(pct, ring_txt, size=40, stroke="#FAFAFA", track="#3F3F46", text="#FAFAFA")
        st.markdown(
            f"""
            <div class="bento-dark" style="padding:16px 18px;min-height:118px;">
              <div style="display:flex;justify-content:space-between;align-items:center;">
                <div>
                  <div style="font-size:0.96rem;font-weight:700;">{title}</div>
                  <div style="font-size:0.74rem;color:#A1A1AA;margin-top:3px;">{badge}</div>
                </div>
                <div>{ring_s}</div>
              </div>
              <div style="font-size:0.74rem;color:#71717A;margin-top:10px;">{desc}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
