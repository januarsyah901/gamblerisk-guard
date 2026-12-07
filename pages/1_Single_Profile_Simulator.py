import pandas as pd
import streamlit as st

from pages.shared.scoring import (
    DISCLAIMER,
    FEATURES,
    INSUFFICIENT,
    load_reference_stats,
    load_synthetic_reference,
    score_accounts,
    synthetic_radar,
    warn_outside_training_range,
)

BADGES = {"Rendah": "🟢", "Perlu Dipantau": "🟡", "Tinggi": "🔴", "Review manual": "⚪"}

st.title("Single Profile Simulator")
st.caption(DISCLAIMER)

try:
    stats = load_reference_stats()
except (ValueError, FileNotFoundError) as exc:
    stats = None
    st.warning(f"Statistik rentang data latih belum tersedia. Nilai awal formulir adalah 0. {exc}")

with st.form("profile"):
    values = {}
    for feature, (label, step) in FEATURES.items():
        if stats is None:
            default, help_text = 0.0, None
        else:
            default = float(stats["median"][feature])
            low, high = stats["p1"][feature], stats["p99"][feature]
            help_text = f"Rentang data latih P1–P99: {low:.2f}–{high:.2f}"

        values[feature] = st.number_input(
            label,
            min_value=0.0,
            max_value=1.0 if feature == "win_rate" else None,
            value=default,
            step=step,
            format="%.4f",
            help=help_text,
        )
    submitted = st.form_submit_button("Analisis")

if submitted:
    st.session_state.pop("scored_account", None)
    account = pd.DataFrame([values])
    if stats is not None:
        warn_outside_training_range(account, stats)

    try:
        result = score_accounts(account).iloc[0]
    except (ValueError, FileNotFoundError) as exc:
        st.error(f"Prediksi belum dapat dijalankan. {exc}")
        st.stop()

    if result["risk_level"] == INSUFFICIENT:
        st.info("Data belum cukup. Diperlukan minimal 10 taruhan.")
        st.stop()

    st.session_state["scored_account"] = {**result.to_dict(), "account_id": "Simulasi"}

if "scored_account" in st.session_state:
    result = st.session_state["scored_account"]
    if not submitted and stats is not None:
        warn_outside_training_range(pd.DataFrame([result]), stats)
    level = result["risk_level"]
    st.subheader(f"{BADGES.get(level, '')} {level}")
    st.write(f"Segmen: **{result['segment']}**")
    st.metric("Skor keyakinan", f"{result['confidence']:.0%}")
    if result["is_borderline"]:
        st.warning("Zona perbatasan antar segmen.")
    if result["is_anomaly"]:
        st.warning("Anomali. Akun perlu ditinjau secara manual.")
    st.write(result["recommendation"])

    try:
        reference = load_synthetic_reference()
        st.caption("Pembanding radar menggunakan profil referensi sintetis.")
        st.plotly_chart(synthetic_radar(result, reference, result["segment"]))
    except (ValueError, FileNotFoundError) as exc:
        st.info(f"Radar pembanding belum tersedia. {exc}")
