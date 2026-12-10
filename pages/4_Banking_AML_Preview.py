import pandas as pd
import streamlit as st

from pages.shared.ui import ICONS, setup_shell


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

st.set_page_config(page_title="Bank AML Sim | GambleRisk Guard", page_icon=":material/account_balance:", layout="wide")
setup_shell("bank_aml")

st.markdown(
    '<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">'
    '<div><div style="font-size:1.75rem;font-weight:800;letter-spacing:-0.02em;">Banking AML Monitoring (POV Perbankan)</div>'
    '<div style="font-size:0.84rem;color:#71717A;">Simulasi antarmuka integrasi lanjutan untuk tim Compliance & Anti-Money Laundering</div></div>'
    '<span class="gr-risk-pill" style="background:#1C1C1F;color:#F6C142;">SIMULASI KONSEP · DATA SINTETIS</span>'
    "</div>",
    unsafe_allow_html=True,
)

st.info(
    "Halaman ini adalah **simulasi konseptual** POV perbankan/e-wallet memakai data mutasi Rupiah sintetis. "
    "Implementasi produksi di perbankan tetap mewajibkan **pelatihan ulang (retraining)** model pada data mutasi berlabel.",
    icon=":material/info:",
)

# Synthetic banking compliance queue (illustrative mapping from development-plan.md Section 4)
BANK_QUEUE = pd.DataFrame([
    {"No. Rekening": "REK-8821-0194", "Segmen Mutasi": "Intensitas Transfer Tinggi", "Freq/Bulan": 74, "Avg Transfer (Rp)": 450_000, "Rasio Masuk/Keluar": 0.18, "Status": "Tinggi", "Rekomendasi Compliance": "Eskalasi AML & verifikasi KYC"},
    {"No. Rekening": "REK-4410-9921", "Segmen Mutasi": "Eksposur Nominal Besar", "Freq/Bulan": 26, "Avg Transfer (Rp)": 12_500_000, "Rasio Masuk/Keluar": 0.62, "Status": "Review manual", "Rekomendasi Compliance": "Review manual transaksi ekstrem"},
    {"No. Rekening": "REK-7731-3042", "Segmen Mutasi": "Target Pengali Tinggi (Rasio Rendah)", "Freq/Bulan": 41, "Avg Transfer (Rp)": 850_000, "Rasio Masuk/Keluar": 0.11, "Status": "Tinggi", "Rekomendasi Compliance": "Peringatan nasabah & pantau 14 hari"},
    {"No. Rekening": "REK-5102-6618", "Segmen Mutasi": "Frekuensi Rutin Nominal Kecil", "Freq/Bulan": 58, "Avg Transfer (Rp)": 220_000, "Rasio Masuk/Keluar": 0.45, "Status": "Perlu Dipantau", "Rekomendasi Compliance": "Pemantauan berkala otomatis"},
    {"No. Rekening": "REK-1920-4405", "Segmen Mutasi": "Transaksi Normal / Stabil", "Freq/Bulan": 12, "Avg Transfer (Rp)": 310_000, "Rasio Masuk/Keluar": 0.84, "Status": "Rendah", "Rekomendasi Compliance": "Tanpa tindakan khusus"},
])

# Row 1: Bento KPI Bank
k1, k2 = st.columns([1.25, 1.75], gap="small")
with k1:
    st.markdown(
        f"""
        <div class="bento-dark" style="min-height:220px;display:flex;flex-direction:column;justify-content:space-between;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <span style="font-size:1.0rem;font-weight:700;">Ringkasan Kepatuhan Bank</span>
            <span style="color:#A1A1AA;">{ICONS["shield"]}</span>
          </div>
          <div style="display:flex;gap:26px;align-items:baseline;margin:8px 0;">
            <div>
              <span style="font-size:2.2rem;font-weight:800;">250</span>
              <span style="font-size:0.74rem;color:#A1A1AA;margin-left:6px;">Rekening<br>dipantau</span>
            </div>
            <div>
              <span style="font-size:2.2rem;font-weight:800;color:#F6C142;">14</span>
              <span style="font-size:0.74rem;color:#A1A1AA;margin-left:6px;">Alert AML<br>prioritas</span>
            </div>
          </div>
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;">
            <div class="bento-subtile">
              <div style="font-size:1.2rem;font-weight:800;">Rp 1,84M</div>
              <div style="font-size:0.68rem;color:#71717A;">Arus Terindikasi</div>
            </div>
            <div class="bento-subtile">
              <div style="font-size:1.2rem;font-weight:800;">9</div>
              <div style="font-size:0.68rem;color:#71717A;">Risiko Tinggi</div>
            </div>
            <div class="bento-subtile">
              <div style="font-size:1.2rem;font-weight:800;">5</div>
              <div style="font-size:0.68rem;color:#71717A;">Review Manual</div>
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
        if avg_rp >= 10_000_000 or freq >= 120:
            sim_status, sim_action = "Review manual", "Eskalasi ke analis AML untuk verifikasi sumber dana & tujuan transfer."
            sim_ring_pct = 92.0
        elif ratio <= 0.25 and freq >= 20:
            sim_status, sim_action = "Tinggi", "Kirim notifikasi edukasi & masukkan ke daftar pemantauan ketat 14 hari."
            sim_ring_pct = 78.0
        elif freq >= 40 or est_vol >= 25_000_000:
            sim_status, sim_action = "Perlu Dipantau", "Pantau batas eksposur nominal dan pola transfer berkala."
            sim_ring_pct = 55.0
        else:
            sim_status, sim_action = "Rendah", "Pola mutasi stabil. Tidak memerlukan eskalasi khusus."
            sim_ring_pct = 20.0

        r_l, r_r = st.columns([0.82, 0.18], vertical_alignment="center")
        with r_l:
            st.markdown(
                f"Status Simulasi: **{sim_status}** · Estimasi Arus Dana: **Rp {est_vol:,.0f}/bln**  \n"
                f"<span style='font-size:0.84rem;color:#52525B;'>{sim_action}</span>",
                unsafe_allow_html=True,
            )
        with r_r:
            st.markdown(
                _sim_ring(sim_ring_pct, f"{int(sim_ring_pct)}%"),
                unsafe_allow_html=True,
            )

# Row 2: Compliance Queue Table
with st.container(border=True):
    st.markdown("**Antrean Alert Rekening Nasabah (Contoh Pemetaan Fitur Perbankan)**")
    statuses = sorted(BANK_QUEUE["Status"].unique())
    picked = st.multiselect("Filter status compliance", statuses, default=statuses)
    st.dataframe(BANK_QUEUE[BANK_QUEUE["Status"].isin(picked)], hide_index=True, use_container_width=True)

# Row 3: Architecture strip
a1, a2, a3 = st.columns(3, gap="small")
steps = [
    ("01 · Core Banking Stream", "Log mutasi transfer keluar-masuk ke merchant terindikasi."),
    ("02 · FastAPI Scoring (Retrained)", "Model K-Means + GMM + IForest dilatih ulang pada data Rupiah."),
    ("03 · Compliance & Audit Trail", "Antrean review manual berbasis RBAC & log keputusan permanen."),
]
for col, (title, desc) in zip((a1, a2, a3), steps):
    with col:
        st.markdown(
            f'<div class="bento-dark" style="padding:14px 18px;">'
            f'<div style="font-size:0.9rem;font-weight:700;">{title}</div>'
            f'<div style="font-size:0.76rem;color:#A1A1AA;margin-top:4px;">{desc}</div>'
            f"</div>",
            unsafe_allow_html=True,
        )
