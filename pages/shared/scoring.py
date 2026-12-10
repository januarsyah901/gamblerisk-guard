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


@st.cache_data(show_spinner=False)
def load_synthetic_reference():
    reference = pd.read_csv(DATA_DIR / "reference_profiles.csv")
    required = {"account_id", "segment", "risk_level", *FEATURES}
    if reference.empty or not required <= set(reference):
        raise ValueError("Profil referensi sintetis kosong atau kolomnya tidak lengkap.")
    return reference


@st.cache_data(show_spinner=False)
def _load_training_profiles_cached(path_str: str, mtime_ns: int, size: int):
    from src.inference import REVIEW, SEGMENT_RISK
    from src.preprocessing import AGGREGATED_REQUIRED_COLS, MIN_BETS, prepare

    source = pd.read_csv(path_str, dtype=str, keep_default_na=False)
    if not {*AGGREGATED_REQUIRED_COLS, "segment"}.issubset(source):
        raise ValueError("Profil UTS memerlukan ID akun, empat fitur dan label segment.")
    accounts, invalid = prepare(source[AGGREGATED_REQUIRED_COLS])
    if (not invalid.empty or len(accounts) != 1111 or accounts.account_id.nunique() != 1111
            or accounts.total_bets.lt(MIN_BETS).any()):
        raise ValueError("Diperlukan 1.111 profil akun UTS unik yang valid dengan minimal 10 taruhan.")
    accounts["segment"] = source["segment"]
    accounts["risk_level"] = accounts["segment"].map(SEGMENT_RISK)
    if accounts["risk_level"].isna().any():
        raise ValueError("Label segmen UTS tidak dikenal.")
    if "risk_level" in source:
        supplied_risks = source["risk_level"]
        risks = supplied_risks.mask(supplied_risks.eq(""), accounts["risk_level"])
        if not risks.isin([*SEGMENT_RISK.values(), REVIEW]).all():
            raise ValueError("Label risiko UTS tidak dikenal.")
        if (risks.ne(accounts["risk_level"]) & risks.ne(REVIEW)).any():
            raise ValueError("Label risiko UTS bertentangan dengan risiko segmen.")
        accounts["risk_level"] = risks
    return accounts


def load_training_profiles(path):
    p = Path(path)
    st_info = p.stat()
    return _load_training_profiles_cached(str(p), st_info.st_mtime_ns, st_info.st_size)


@st.cache_data(show_spinner=False)
def load_sample_csv_bytes() -> bytes:
    return (DATA_DIR / "sample_test.csv").read_bytes()


@st.cache_data(show_spinner=False)
def load_sample_csv_df() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "sample_test.csv")


def synthetic_radar(values, reference, segment):
    from src.visualization import plot_radar_comparison

    fig = plot_radar_comparison(values, reference, target_segment=segment)
    fig.data[0].name = "Median Populasi Sintetis"
    if segment in reference["segment"].values:
        fig.data[1].name = f"Median Segmen Sintetis ({segment})"
    else:
        fig.data = tuple(trace for index, trace in enumerate(fig.data) if index != 1)
    return fig
