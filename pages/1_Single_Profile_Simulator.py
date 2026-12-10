from decimal import ROUND_DOWN, Decimal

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
from pages.shared.ui import bs_page_header, setup_shell
from src.preprocessing import MIN_BETS
from src.visualization import plot_radar_from_stats

BADGES = {"Rendah": "🟢", "Perlu Dipantau": "🟡", "Tinggi": "🔴", "Review manual": "⚪"}
PILL_STYLES = {
    "Rendah": ("#198754", "#ffffff"),
    "Perlu Dipantau": ("#ffc107", "#212529"),
    "Tinggi": ("#dc3545", "#ffffff"),
    "Review manual": ("#6c757d", "#ffffff"),
}

st.set_page_config(
    page_title="Simulator | GambleRisk Guard",
    page_icon=":material/tune:",
    layout="wide",
    initial_sidebar_state="expanded",
)
setup_shell("simulator")

bs_page_header("Simulator", "Single Profile Simulator", DISCLAIMER)

try:
    stats = load_reference_stats()
except (ValueError, FileNotFoundError) as exc:
    stats = None
    st.warning(f"Statistik rentang data latih belum tersedia. {exc}")

# Shuffled layout: Result & Radar on LEFT, Input Form on RIGHT
col_result, col_form = st.columns([1.35, 1.0], gap="medium")

saved_result = st.session_state.get("scored_account")
with col_form:
    with st.form("profile"):
        st.markdown(
            '<div class="bs-inline-header"><span>Behavioral Input Metrics</span>'
            '<span class="bs-badge bs-badge-primary">4 Features</span></div>',
            unsafe_allow_html=True,
        )
        values = {}
        for feature, (label, step) in FEATURES.items():
            if stats is None:
                default, help_text = 0.0, None
            else:
                default = float(stats["median"][feature])
                low, high = stats["p1"][feature], stats["p99"][feature]
                help_text = f"Rentang data latih P1-P99: {low:.2f}-{high:.2f}"

            if saved_result is not None:
                default = float(saved_result[feature])
            elif feature == "total_bets":
                default = float(round(default))

            values[feature] = st.number_input(
                label,
                min_value=0.0,
                max_value=1.0 if feature == "win_rate" else None,
                value=default,
                step=step,
                format="%.4f",
                help=help_text,
                key=f"profile_{feature}",
            )
        submitted = st.form_submit_button("Analisis", type="primary", use_container_width=True)

if submitted:
    st.session_state.pop("scored_account", None)
    if not values["total_bets"].is_integer():
        st.error("Total taruhan harus bilangan bulat.")
        st.stop()
    values["total_bets"] = int(values["total_bets"])
    account = pd.DataFrame([values])
    if stats is not None:
        warn_outside_training_range(account, stats)

    try:
        result = score_accounts(account).iloc[0]
    except (ValueError, FileNotFoundError) as exc:
        st.error(f"Prediksi belum dapat dijalankan. {exc}")
        st.stop()

    if result["risk_level"] == INSUFFICIENT:
        st.info(f"Data belum cukup. Diperlukan minimal {MIN_BETS} taruhan.")
        st.stop()

    st.session_state["scored_account"] = {**result.to_dict(), "account_id": "Simulasi"}

with col_result:
    if "scored_account" in st.session_state:
        with st.container(border=True):
            result = st.session_state["scored_account"]
            if not submitted and stats is not None:
                warn_outside_training_range(pd.DataFrame([result]), stats)
            level = result["risk_level"]
            bg_col, fg_col = PILL_STYLES.get(level, ("#6c757d", "#ffffff"))
            st.markdown(
                f'<div class="bs-inline-header"><span>Scoring Result &amp; Radar Profile</span>'
                f'<span class="gr-risk-pill" style="background:{bg_col};color:{fg_col};">'
                f'{BADGES.get(level, "")} {level}</span></div>',
                unsafe_allow_html=True,
            )
            st.subheader(f"{BADGES.get(level, '')} {level}")
            st.caption("Hasil untuk profil terakhir yang dianalisis.")
            st.write(f"Segmen: **{result['segment']}**")
            confidence = Decimal(str(result["confidence"])).quantize(Decimal("0.0001"), rounding=ROUND_DOWN)
            st.metric("Skor keyakinan", f"{confidence:.2%}")
            if result["is_borderline"]:
                st.warning("Zona perbatasan antar segmen.")
            if result["is_anomaly"]:
                st.warning("Anomali. Akun perlu ditinjau secara manual.")
            st.info(result["recommendation"])

            if stats is not None:
                if result["segment"] in stats.get("segment_medians", {}):
                    st.caption("Pembanding radar menggunakan median segmen dan populasi data latih.")
                else:
                    st.caption("Radar menggunakan median populasi data latih. Median segmen belum tersedia.")
                st.plotly_chart(plot_radar_from_stats(result, stats, result["segment"]), use_container_width=True)
                st.stop()

            try:
                reference = load_synthetic_reference()
                st.caption("Pembanding radar menggunakan profil referensi sintetis.")
                st.plotly_chart(synthetic_radar(result, reference, result["segment"]), use_container_width=True)
            except (ValueError, FileNotFoundError) as exc:
                st.info(f"Radar pembanding belum tersedia. {exc}")
    else:
        with st.container(border=True):
            st.markdown(
                '<div class="bs-inline-header"><span>Scoring Result &amp; Radar Profile</span>'
                '<span class="bs-badge bs-badge-secondary">Idle</span></div>',
                unsafe_allow_html=True,
            )
            st.markdown("**Ready to Profile**")
            st.caption(
                "Adjust the 4 behavioral parameters on the right and click **Analisis** to compute "
                "K-Means segment, GMM confidence, Isolation Forest anomaly flag, and radar comparison."
            )
