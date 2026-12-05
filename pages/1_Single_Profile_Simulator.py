import pandas as pd
import streamlit as st

from src.mock_inference import predict  # TODO: ganti ke src.inference

FEATURES = {
    "total_bets": ("Total taruhan", 1.0),
    "avg_bet": ("Rata-rata taruhan (bits)", 1.0),
    "win_rate": ("Win rate (0-1)", 0.01),
    "avg_cashout": ("Rata-rata cashout (x)", 0.01),
}
BADGE = {"Rendah": "🟢", "Perlu Dipantau": "🟡", "Tinggi": "🔴", "Review manual": "⚪"}


@st.cache_data
def load_reference():
    # Sementara: statistik dihitung dari CSV sampai models/reference_stats.json ada
    return pd.read_csv("data/reference_profiles.csv")


st.title("Single Profile Simulator")
ref = load_reference()
stats = ref[list(FEATURES)].quantile([0.01, 0.5, 0.99])

with st.form("profile"):
    values = {}
    for col, (label, step) in FEATURES.items():
        values[col] = st.number_input(
            label,
            min_value=0.0,
            max_value=1.0 if col == "win_rate" else None,
            value=float(round(stats.loc[0.5, col], 2)),
            step=step,
            help=f"Rentang referensi: {stats.loc[0.01, col]:.2f} - {stats.loc[0.99, col]:.2f}",
        )
    submitted = st.form_submit_button("Analisis")

if submitted:
    for col, (label, _) in FEATURES.items():
        if not stats.loc[0.01, col] <= values[col] <= stats.loc[0.99, col]:
            st.warning(f"{label} di luar rentang data latih, hasilnya ekstrapolasi.")

    result = predict(pd.DataFrame([values])).iloc[0]

    if result["risk_level"] == "Data belum cukup":
        st.info("Data belum cukup: minimal 10 taruhan.")
        st.session_state.pop("scored_account", None)
    else:
        level = "Review manual" if result["is_anomaly"] else result["risk_level"]
        st.subheader(f"{BADGE.get(level, '')} {level}")
        st.write(f"Segmen: **{result['segment']}**")
        st.metric("Skor keyakinan", f"{result['confidence']:.0%}")
        if result["is_borderline"]:
            st.warning("Zona perbatasan antar segmen.")
        if result["is_anomaly"]:
            st.warning("Anomali: perlu review manual.")
        st.write(result["recommendation"])
        st.caption("Hasil ini indikasi untuk ditinjau analis, bukan diagnosis.")
        st.session_state["scored_account"] = result.to_dict()  # dipakai Modul 3

        try:
            from src.visualization import plot_radar_comparison

            st.plotly_chart(plot_radar_comparison(values, ref, result["segment"]))
        except Exception as e:
            st.info(f"Radar chart belum tersedia ({type(e).__name__}).")