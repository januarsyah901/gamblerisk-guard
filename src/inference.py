"""Inference from the evaluated notebook exports in the repository's models directory."""

import json
from pathlib import Path
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.exceptions import InconsistentVersionWarning
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler
from sklearn.utils.validation import check_is_fitted

from .preprocessing import FEATURE_COLS, MIN_BETS, PREDICTION_COLS, transform

MODELS_DIR = Path(__file__).resolve().parents[1] / "models"
_ARTIFACT_FILES = ("segment_map.json", "scaler.pkl", "kmeans.pkl", "gmm.pkl", "isolation_forest.pkl")
_ARTIFACTS_CACHE: dict[tuple, tuple] = {}
_STATS_CACHE: dict[tuple[str, str], dict] = {}
BORDERLINE_THRESHOLD = 0.6
SEGMENT_RISK = {
    "Target Rendah, Win Rate Tinggi": "Rendah",
    "Frekuensi Tinggi, Target Rendah": "Perlu Dipantau",
    "Taruhan Nominal Tinggi": "Perlu Dipantau",
    "Target Menengah": "Tinggi",
    "Target Cashout Tinggi": "Tinggi",
}
INSUFFICIENT = "Data belum cukup"
REVIEW = "Review manual"
RECOMMENDATIONS = {
    "Rendah": "Pertimbangkan pemantauan rutin sesuai jadwal yang berlaku.",
    "Perlu Dipantau": "Pertimbangkan peninjauan berkala atas frekuensi dan nominal taruhan.",
    "Tinggi": "Pertimbangkan pesan bermain bertanggung jawab dan opsi batas setoran mandiri.",
    REVIEW: "Analis disarankan meninjau riwayat akun sebelum mengambil tindakan.",
    INSUFFICIENT: "Tinjau kembali setelah tersedia setidaknya 10 taruhan.",
}


class ArtifactError(ValueError):
    """A required notebook export is missing, incompatible or malformed."""


def _read_json(filename):
    path = MODELS_DIR / filename
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ArtifactError(f"Gagal membaca {path}. Sediakan ekspor JSON notebook yang valid: {exc}") from exc


def load_reference_stats() -> dict[str, dict[str, float] | dict[str, dict[str, float]]]:
    """Read models/reference_stats.json, independent of the prediction pickles.

    Required JSON keys are p1, median, p99. Each maps total_bets, avg_bet,
    win_rate and avg_cashout to finite JSON numbers in original feature units.
    For each feature 0 <= p1 <= median <= p99, with win_rate bounded by 1.
    Optional segment_medians maps each of the five SEGMENT_RISK names to the
    same four nonnegative features, with win_rate in [0, 1]. Segment medians
    may fall outside population P1–P99. Older exports omit segment_medians.
    Additional metadata in the export is ignored.
    """
    filename = "reference_stats.json"
    path = MODELS_DIR / filename
    try:
        raw_text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ArtifactError(f"Gagal membaca {path}. Sediakan ekspor JSON notebook yang valid: {exc}") from exc

    cache_key = (str(path), raw_text)
    if cache_key in _STATS_CACHE:
        return _STATS_CACHE[cache_key]

    try:
        source = json.loads(raw_text)
    except ValueError as exc:
        raise ArtifactError(f"Gagal membaca {path}. Sediakan ekspor JSON notebook yang valid: {exc}") from exc

    def feature_values(group, key):
        result = {}
        for feature in FEATURE_COLS:
            value = group.get(feature) if isinstance(group, dict) else None
            if type(value) not in (int, float) or not 0 <= value <= float(np.finfo(float).max):
                raise ArtifactError(f"{filename}: {key}.{feature} harus berupa angka hingga dan non-negatif.")
            if feature == "win_rate" and value > 1:
                raise ArtifactError(f"{filename}: {key}.win_rate harus antara 0 dan 1.")
            result[feature] = float(value)
        return result

    if not isinstance(source, dict):
        raise ArtifactError(f"{filename} harus berupa objek JSON.")
    stats = {key: feature_values(source.get(key), key) for key in ("p1", "median", "p99")}
    for feature in FEATURE_COLS:
        if not stats["p1"][feature] <= stats["median"][feature] <= stats["p99"][feature]:
            raise ArtifactError(f"{filename}: {feature} harus memenuhi p1 <= median <= p99.")
    if "segment_medians" in source:
        medians = source["segment_medians"]
        if not isinstance(medians, dict) or set(medians) != set(SEGMENT_RISK):
            raise ArtifactError(f"{filename}: segment_medians harus mencakup lima nama segmen PRD.")
        stats["segment_medians"] = {
            name: feature_values(group, f"segment_medians.{name}") for name, group in medians.items()
        }
    _STATS_CACHE.clear()
    _STATS_CACHE[cache_key] = stats
    return stats


def _load_model(filename, expected_type):
    path = MODELS_DIR / filename
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", InconsistentVersionWarning)
            model = joblib.load(path)
        if not isinstance(model, expected_type):
            raise ValueError(f"tipe yang diperlukan: {expected_type.__name__}")
        check_is_fitted(model)
        if model.n_features_in_ != len(FEATURE_COLS):
            raise ValueError(f"diperlukan {len(FEATURE_COLS)} fitur")
        if list(getattr(model, "feature_names_in_", FEATURE_COLS)) != FEATURE_COLS:
            raise ValueError(f"urutan fitur yang diperlukan: {FEATURE_COLS}")
    except Exception as exc:
        # joblib and sklearn raise different exceptions for broken or incompatible pickles.
        raise ArtifactError(
            f"Gagal memuat {path}. Sediakan artefak notebook dan versi scikit-learn yang sesuai: {exc}"
        ) from exc
    return model


def load_artifacts():
    """Load trusted joblib/sklearn exports from models/, created with the runtime sklearn version.

    scaler.pkl contains a fitted StandardScaler for log1p(total_bets), log1p(avg_bet),
    win_rate, log1p(avg_cashout), in that order. kmeans.pkl (KMeans, k=5), gmm.pkl
    (GaussianMixture, 5 components) and isolation_forest.pkl (IsolationForest) are
    fitted on that scaled matrix. Named inputs use the four original feature names.
    segment_map.json is a flat object keyed by the five decimal strings "0" to "4".
    Values are the five distinct PRD segment names listed in SEGMENT_RISK.
    """
    cache_key = None
    try:
        cache_key = (
            str(MODELS_DIR),
            tuple((f, (MODELS_DIR / f).stat().st_mtime_ns, (MODELS_DIR / f).stat().st_size) for f in _ARTIFACT_FILES),
        )
        if cache_key in _ARTIFACTS_CACHE:
            return _ARTIFACTS_CACHE[cache_key]
    except OSError:
        pass

    mapping = _read_json("segment_map.json")
    if (not isinstance(mapping, dict) or set(mapping) != {str(i) for i in range(5)}
            or not all(isinstance(name, str) for name in mapping.values())
            or set(mapping.values()) != set(SEGMENT_RISK)):
        raise ArtifactError("segment_map.json harus memetakan ID 0–4 ke lima nama segmen PRD yang berbeda.")
    scaler = _load_model("scaler.pkl", StandardScaler)
    kmeans = _load_model("kmeans.pkl", KMeans)
    gmm = _load_model("gmm.pkl", GaussianMixture)
    forest = _load_model("isolation_forest.pkl", IsolationForest)
    if kmeans.n_clusters != 5 or gmm.n_components != 5:
        raise ArtifactError("kmeans.pkl dan gmm.pkl harus memiliki lima klaster dan lima komponen.")
    bundle = (scaler, kmeans, gmm, forest, mapping)
    if cache_key is not None:
        _ARTIFACTS_CACHE.clear()
        _ARTIFACTS_CACHE[cache_key] = bundle
    return bundle


def predict(df: pd.DataFrame) -> pd.DataFrame:
    """Append decisions to validated aggregate rows (the first result of prepare).

    Input rows, index, and columns retain their order. Accounts with <10 bets have
    a missing segment and confidence and both flags false. They need no artifacts.
    All other rows retain their nearest K-Means segment, including anomalies.
    """
    collisions = df.columns.intersection(PREDICTION_COLS)
    if len(collisions):
        raise ValueError(f"Nama kolom dicadangkan untuk hasil: {', '.join(collisions)}.")
    result = df.assign(
        segment=pd.Series(pd.NA, index=df.index, dtype="string"),
        risk_level=INSUFFICIENT,
        confidence=np.nan,
        is_borderline=False,
        is_anomaly=False,
    )
    eligible = df["total_bets"].ge(MIN_BETS)
    if eligible.any():
        scaler, kmeans, gmm, forest, mapping = load_artifacts()
        scaled = transform(df.loc[eligible], scaler)
        # Estimators exported from a DataFrame expect named scaled features.
        def inputs(model):
            if hasattr(model, "feature_names_in_"):
                return pd.DataFrame(scaled, columns=FEATURE_COLS)
            return np.asarray(scaled)

        labels = kmeans.predict(inputs(kmeans))
        confidence = gmm.predict_proba(inputs(gmm)).max(axis=1)
        anomaly = forest.predict(inputs(forest)) == -1
        segments = [mapping[str(label)] for label in labels]
        result.loc[eligible, "segment"] = segments
        result.loc[eligible, "risk_level"] = np.where(anomaly, REVIEW, [SEGMENT_RISK[s] for s in segments])
        result.loc[eligible, "confidence"] = confidence
        result.loc[eligible, "is_borderline"] = confidence < BORDERLINE_THRESHOLD
        result.loc[eligible, "is_anomaly"] = anomaly
    result["recommendation"] = result["risk_level"].map(RECOMMENDATIONS)
    return result
