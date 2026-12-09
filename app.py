from pathlib import Path

import pandas as pd
import streamlit as st

from pages.shared.ui import inject_theme

st.set_page_config(page_title="GambleRisk Guard", page_icon="🛡️", layout="wide")
inject_theme()

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

hero_left, hero_right = st.columns([1.8, 1], vertical_alignment="center")
with hero_left:
    st.markdown('<div class="gr-eyebrow">Behavioral Risk Profiling Engine</div>', unsafe_allow_html=True)
    st.title("GambleRisk Guard")
    st.markdown(
        "Aplikasi web untuk **profiling risiko perilaku taruhan daring** berbasis "
        "**K-Means ($k=5$)**, **GMM Confidence**, dan **Isolation Forest**."
    )
with hero_right:
    banner_path = ASSETS_DIR / "banner.png"
    if banner_path.exists():
        st.image(str(banner_path), use_container_width=True)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Profil Referensi UTS", "1,111", ">= 10 taruhan")
m2.metric("Segmen Perilaku", "5 Klaster", "K-Means (k=5)")
m3.metric("Deteksi Anomali", "5.0%", "Isolation Forest")
m4.metric("Uji Otomatis", "44 / 44", "100% Paritas UTS")

st.divider()
st.subheader("Pilih Modul Operasional")

c1, c2, c3 = st.columns(3, gap="medium")
with c1:
    st.markdown(
        '<div class="gr-card">'
        '<div class="gr-eyebrow">Modul 01</div>'
        "<h3>Single Profile Simulator</h3>"
        "<p>Simulasi satu akun dengan slider rentang P1–P99, skor keyakinan GMM, "
        "flag anomali, dan radar pembanding terhadap median data latih.</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.page_link("pages/1_Single_Profile_Simulator.py", label="Buka Simulator", icon="🎯", use_container_width=True)

with c2:
    st.markdown(
        '<div class="gr-card">'
        '<div class="gr-eyebrow">Modul 02</div>'
        "<h3>Batch CSV Auditor</h3>"
        "<p>Audit ratusan hingga ribuan akun sekaligus dari CSV teragregasi atau log mentah, "
        "lengkap dengan pemisahan baris cacat dan ekspor CSV.</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.page_link("pages/2_Batch_CSV_Auditor.py", label="Buka Batch Auditor", icon="📋", use_container_width=True)

with c3:
    st.markdown(
        '<div class="gr-card">'
        '<div class="gr-eyebrow">Modul 03</div>'
        "<h3>Analytics Dashboard</h3>"
        "<p>Eksplorasi proyeksi PCA 2D/3D, distribusi level risiko, estimasi perputaran dana, "
        "dan perbandingan median antar segmen.</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.page_link("pages/3_Analytics_Dashboard.py", label="Buka Dashboard", icon="📊", use_container_width=True)

with st.expander("Peta 5 Segmen Perilaku & Level Risiko", expanded=False):
    st.dataframe(
        pd.DataFrame([
            {"Level Risiko": "🟢 Rendah", "Segmen": "Target Rendah, Win Rate Tinggi", "n": 297, "Win Rate": "0.80", "Avg Cashout": "1.19x", "ROI": "+4.4%"},
            {"Level Risiko": "🟡 Perlu Dipantau", "Segmen": "Frekuensi Tinggi, Target Rendah", "n": 235, "Win Rate": "0.68", "Avg Cashout": "1.37x", "ROI": "+4.4%"},
            {"Level Risiko": "🟡 Perlu Dipantau", "Segmen": "Taruhan Nominal Tinggi", "n": 226, "Win Rate": "0.60", "Avg Cashout": "1.49x", "ROI": "+7.1%"},
            {"Level Risiko": "🔴 Tinggi", "Segmen": "Target Menengah", "n": 244, "Win Rate": "0.33", "Avg Cashout": "2.30x", "ROI": "-24.6%"},
            {"Level Risiko": "🔴 Tinggi", "Segmen": "Target Cashout Tinggi", "n": 109, "Win Rate": "0.14", "Avg Cashout": "9.05x", "ROI": "-23.3%"},
            {"Level Risiko": "⚪ Review manual", "Segmen": "Anomali (Isolation Forest)", "n": 56, "Win Rate": "Ekstrem", "Avg Cashout": "Ekstrem", "ROI": "-"},
        ]),
        hide_index=True,
        use_container_width=True,
    )

st.info(
    "Results are behavioral indications for analyst review, not a diagnosis of any individual.",
    icon="ℹ️",
)
