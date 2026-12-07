from pathlib import Path

import pandas as pd
import streamlit as st

FEATURES = {
    "total_bets": ("Total taruhan", 1.0),
    "avg_bet": ("Rata-rata taruhan (bits)", 1.0),
    "win_rate": ("Win rate (0–1)", 0.01),
    "avg_cashout": ("Rata-rata cashout (x)", 0.01),
}
INSUFFICIENT = "Data belum cukup"
DISCLAIMER = "Hasil ini adalah indikasi untuk ditinjau analis. Diagnosis individu memerlukan penilaian tersendiri."
DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_reference_stats():
    try:
        from src.inference import load_reference_stats as load_stats
    except ImportError as exc:
        raise ValueError("Pipeline statistik model belum tersedia.") from exc
    return load_stats()


def prepare_accounts(df):
    try:
        from src.preprocessing import prepare
    except ImportError as exc:
        raise ValueError("Pipeline validasi CSV belum tersedia.") from exc
    return prepare(df)


def score_accounts(df):
    try:
        from src.inference import predict
    except ImportError as exc:
        raise ValueError("Pipeline prediksi belum tersedia.") from exc
    return predict(df)


def warn_outside_training_range(accounts, stats):
    for feature, (label, _) in FEATURES.items():
        low, high = stats["p1"][feature], stats["p99"][feature]
        outside = (~accounts[feature].between(low, high)).sum()
        if outside:
            st.warning(
                f"{label} di luar rentang data latih ({low:.2f}–{high:.2f}) "
                f"pada {outside} akun. Hasil merupakan ekstrapolasi."
            )


def predicted_accounts(accounts):
    return accounts.loc[accounts["risk_level"].ne(INSUFFICIENT)]


@st.cache_data
def load_synthetic_reference():
    reference = pd.read_csv(DATA_DIR / "reference_profiles.csv")
    required = {"account_id", "segment", "risk_level", *FEATURES}
    if reference.empty or not required <= set(reference):
        raise ValueError("Profil referensi sintetis kosong atau kolomnya tidak lengkap.")
    return reference


def synthetic_radar(values, reference, segment):
    from src.visualization import plot_radar_comparison

    fig = plot_radar_comparison(values, reference, target_segment=segment)
    fig.data[0].name = "Median Populasi Sintetis"
    if segment in reference["segment"].values:
        fig.data[1].name = f"Median Segmen Sintetis ({segment})"
    else:
        fig.data = tuple(trace for index, trace in enumerate(fig.data) if index != 1)
    return fig
