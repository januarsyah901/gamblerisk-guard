import pandas as pd
import streamlit as st

from pages.shared.scoring import DATA_DIR
from pages.shared.ui import ICONS, setup_shell

st.set_page_config(
    page_title="Bank AML Sim | GambleRisk Guard",
    page_icon=":material/account_balance:",
    layout="wide",
    initial_sidebar_state="expanded",
)
setup_shell("bank_aml")


def _sim_ring(pct: float, label: str) -> str:
    r = 16
    c = 2 * 3.14159 * r
    offset = c * (1 - max(0.0, min(100.0, pct)) / 100.0)
    return (
        f'<svg width="44" height="44" viewBox="0 0 40 40">'
        f'<circle cx="20" cy="20" r="{r}" fill="none" stroke="#E4E4E7" stroke-width="3"/>'
        f'<circle cx="20" cy="20" r="{r}" fill="none" stroke="#1C1C1F" stroke-width="3" '
        f'stroke-dasharray="{c:.1f}" stroke-dashoffset="{offset:.1f}" stroke-linecap="round" '
        f'transform="rotate(-90 20 20)"/>'
        f'<text x="20" y="23" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1C1C1F">{label}</text>'
        f"</svg>"
    )


def _score_bank_row(freq: int, avg_rp: float, ratio: float) -> tuple[str, str, str, float]:
    est_vol = freq * avg_rp
    if avg_rp >= 10_000_000 or freq >= 120:
        return "Review manual", "Eksposur Nominal Ekstrem", "Eskalasi ke analis AML untuk verifikasi sumber dana & tujuan transfer.", 92.0
    if ratio <= 0.25 and freq >= 20:
        return "Tinggi", "Rasio Kembali Rendah + Frekuensi Aktif", "Kirim notifikasi edukasi & masukkan ke pemantauan ketat 14 hari.", 78.0
    if freq >= 40 or est_vol >= 25_000_000:
        return "Perlu Dipantau", "Intensitas Transfer Tinggi", "Pantau batas eksposur nominal dan pola transfer berkala.", 55.0
    return "Rendah", "Transaksi Normal / Stabil", "Pola mutasi stabil. Tidak memerlukan eskalasi khusus.", 20.0


def _score_bank_df(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    scored = [
        _score_bank_row(int(r["freq_transfer"]), float(r["avg_transfer_rp"]), float(r["rasio_masuk_keluar"]))
        for _, r in out.iterrows()
    ]
    out["Status"] = [s[0] for s in scored]
    out["Segmen Mutasi"] = [s[1] for s in scored]
    out["Rekomendasi Compliance"] = [s[2] for s in scored]
    out["Arus Dana (Rp)"] = out["freq_transfer"].astype(float) * out["avg_transfer_rp"].astype(float)
    return out


st.markdown(
    '<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">'
    '<div><div style="font-size:1.75rem;font-weight:800;letter-spacing:-0.02em;">Banking AML Monitoring (POV Perbankan)</div>'
    '<div style="font-size:0.84rem;color:#6c757d;">Simulasi antarmuka integrasi lanjutan untuk tim Compliance & Anti-Money Laundering</div></div>'
    '<span class="gr-risk-pill" style="background:#212529;color:#ffc107;">SIMULASI KONSEP · DATA MUTASI SINTETIS</span>'
    "</div>",
    unsafe_allow_html=True,
)

st.info(
    "Halaman ini adalah **simulasi konseptual** POV perbankan/e-wallet memakai dataset mutasi Rupiah sintetis (`data/sample_bank_aml.csv`, 250 rekening, mengacu skema **IBM AML** & **PaySim**). "
    "Implementasi produksi di bank wajib **pelatihan ulang (retraining)** model pada data mutasi berlabel.",
    icon=":material/info:",
)

# Load default 250-account dataset or uploaded CSV
default_path = DATA_DIR / "sample_bank_aml.csv"
raw_bank = pd.read_csv(default_path) if default_path.exists() else pd.DataFrame(
    columns=["account_id", "channel", "freq_transfer", "avg_transfer_rp", "rasio_masuk_keluar"]
)

up_col1, up_col2 = st.columns([2.2, 1], vertical_alignment="center")
with up_col1:
    bank_file = st.file_uploader("Unggah CSV Mutasi Rekening (opsional: `account_id, freq_transfer, avg_transfer_rp, rasio_masuk_keluar`)", type="csv")
with up_col2:
    if default_path.exists():
        st.download_button(
            "Unduh sample_bank_aml.csv (250 rek)",
            default_path.read_bytes(),
            file_name="sample_bank_aml.csv",
            mime="text/csv",
            use_container_width=True,
        )

if bank_file is not None:
    try:
        uploaded_df = pd.read_csv(bank_file)
        req = {"account_id", "freq_transfer", "avg_transfer_rp", "rasio_masuk_keluar"}
        if not req.issubset(uploaded_df.columns):
            st.error(f"Kolom wajib CSV bank: {', '.join(sorted(req))}")
        else:
            raw_bank = uploaded_df
    except Exception as exc:
        st.error(f"Gagal membaca CSV: {exc}")

scored_bank = _score_bank_df(raw_bank) if not raw_bank.empty else pd.DataFrame()
total_rek = len(scored_bank)
high_rek = int(scored_bank["Status"].eq("Tinggi").sum()) if total_rek else 0
rev_rek = int(scored_bank["Status"].eq("Review manual").sum()) if total_rek else 0
alert_rek = high_rek + rev_rek
alert_vol_m = (
    scored_bank.loc[scored_bank["Status"].isin(["Tinggi", "Review manual"]), "Arus Dana (Rp)"].sum() / 1e9
    if total_rek else 0.0
)

# Row 1: Bento KPI Bank + Single Account Sim
k1, k2 = st.columns([1.25, 1.75], gap="small")
with k1:
    st.markdown(
        f"""
        <div class="bento-dark" style="min-height:220px;display:flex;flex-direction:column;justify-content:space-between;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span style="font-size:1.0rem;font-weight:700;">Ringkasan Kepatuhan Bank</span>
            <span style="color:#adb5bd;">{ICONS["shield"]}</span>
          </div>
          <div style="display:flex;gap:26px;align-items:baseline;margin:8px 0;">
            <div>
              <span style="font-size:2.2rem;font-weight:800;">{total_rek:,}</span>
              <span style="font-size:0.74rem;color:#adb5bd;margin-left:6px;">Rekening<br>dipantau</span>
            </div>
            <div>
              <span style="font-size:2.2rem;font-weight:800;color:#ffc107;">{alert_rek}</span>
              <span style="font-size:0.74rem;color:#adb5bd;margin-left:6px;">Alert AML<br>prioritas</span>
            </div>
          </div>
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;">
            <div class="bento-subtile">
              <div style="font-size:1.15rem;font-weight:800;">Rp {alert_vol_m:.2f}M</div>
              <div style="font-size:0.68rem;color:#6c757d;">Arus Terindikasi</div>
            </div>
            <div class="bento-subtile">
              <div style="font-size:1.15rem;font-weight:800;">{high_rek}</div>
              <div style="font-size:0.68rem;color:#6c757d;">Risiko Tinggi</div>
            </div>
            <div class="bento-subtile">
              <div style="font-size:1.15rem;font-weight:800;">{rev_rek}</div>
              <div style="font-size:0.68rem;color:#6c757d;">Review Manual</div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with k2:
    with st.container(border=True):
        st.markdown("**Simulasi Cepat 1 Rekening Nasabah (Rule-Based Demo)**")
        s1, s2, s3 = st.columns(3, gap="small")
        freq = s1.number_input("Freq Transfer / Bulan", min_value=1, max_value=300, value=45, step=1)
        avg_rp = s2.number_input("Avg Transfer (Rp)", min_value=10_000, max_value=100_000_000, value=1_500_000, step=100_000)
        ratio = s3.slider("Rasio Masuk/Keluar", min_value=0.0, max_value=1.0, value=0.20, step=0.02)

        est_vol = freq * avg_rp
        sim_status, _, sim_action, sim_ring_pct = _score_bank_row(int(freq), float(avg_rp), float(ratio))

        r_l, r_r = st.columns([0.82, 0.18], vertical_alignment="center")
        with r_l:
            st.markdown(
                f"Status Simulasi: **{sim_status}** · Estimasi Arus Dana: **Rp {est_vol:,.0f}/bln**  \n"
                f"<span style='font-size:0.84rem;color:#6c757d;'>{sim_action}</span>",
                unsafe_allow_html=True,
            )
        with r_r:
            st.markdown(_sim_ring(sim_ring_pct, f"{int(sim_ring_pct)}%"), unsafe_allow_html=True)

# Row 2: Compliance Queue Table
with st.container(border=True):
    st.markdown("**Antrean Alert Rekening Nasabah (250 Rekening Simulasi)**")
    if not scored_bank.empty:
        statuses = sorted(scored_bank["Status"].unique())
        picked = st.multiselect("Filter status compliance", statuses, default=["Tinggi", "Review manual"])
        filtered = scored_bank[scored_bank["Status"].isin(picked)].sort_values("Arus Dana (Rp)", ascending=False)
        st.dataframe(filtered, hide_index=True, use_container_width=True)
        st.download_button(
            "Unduh Hasil Audit AML (CSV)",
            scored_bank.to_csv(index=False).encode("utf-8"),
            file_name="gamblerisk_bank_aml_results.csv",
            mime="text/csv",
            type="primary",
        )

# Row 3: Architecture + Public Dataset Reference
a1, a2, a3 = st.columns(3, gap="small")
steps = [
    ("01 · Core Banking Stream", "Log mutasi transfer keluar-masuk (BI-FAST, VA, QRIS, E-Wallet)."),
    ("02 · FastAPI Scoring (Retrained)", "Dilatih ulang dengan dataset publik IBM AML / PaySim berlabel."),
    ("03 · Compliance & Audit Trail", "Antrean review manual berbasis RBAC & log keputusan permanen."),
]
for col, (title, desc) in zip((a1, a2, a3), steps):
    with col:
        st.markdown(
            f'<div class="bento-dark" style="padding:14px 18px;">'
            f'<div style="font-size:0.9rem;font-weight:700;">{title}</div>'
            f'<div style="font-size:0.76rem;color:#adb5bd;margin-top:4px;">{desc}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
