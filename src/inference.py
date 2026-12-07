"""Model loading, prediction, risk level mapping, and recommendations.

Cluster IDs in kmeans.pkl are arbitrary; always map them through models/segment_map.json.
K-Means is the primary label. GMM provides a confidence score only (borderline if max prob < 0.6).
Isolation Forest flags anomalies for manual review; flagged accounts are never dropped.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional, Union

import joblib
import numpy as np
import pandas as pd

from src.preprocessing import (
    FEATURE_COLS,
    INSUFFICIENT_DATA_STATUS,
    LOG_COLS,
    MIN_BETS,
    check_extrapolation,
    transform_features,
    validate_aggregated,
)

BORDERLINE_THRESHOLD: float = 0.6
DEFAULT_MODELS_DIR: Path = Path(__file__).resolve().parent.parent / "models"

ANOMALY_RISK_LEVEL: str = "Review manual"
ANOMALY_RECOMMENDATION: str = (
    "Akun terdeteksi sebagai anomali perilaku ekstrem oleh Isolation Forest. "
    "Disarankan eskalasi ke analis risiko untuk peninjauan manual "
    "(segmen terdekat ditampilkan sebagai informasi referensi)."
)
INSUFFICIENT_DATA_RECOMMENDATION: str = (
    f"Jumlah taruhan kurang dari {MIN_BETS}. Data belum cukup untuk profiling perilaku; "
    "lakukan evaluasi ulang setelah aktivitas taruhan mencukupi."
)
DISCLAIMER_TEXT: str = (
    "Hasil ini merupakan indikasi berbasis pola perilaku untuk ditinjau analis risiko, "
    "bukan diagnosis atau vonis terhadap individu."
)

SEGMENT_METADATA: Dict[str, Dict[str, str]] = {
    "Target Rendah, Win Rate Tinggi": {
        "risk_level": "Rendah",
        "risk_emoji": "🟢",
        "basis": "ROI positif, win rate tertinggi, proporsi pemain rugi terendah (40%).",
        "recommendation": (
            "Tidak diperlukan tindakan khusus saat ini. Pertahankan pemantauan rutin "
            "sesuai kebijakan standar."
        ),
    },
    "Frekuensi Tinggi, Target Rendah": {
        "risk_level": "Perlu Dipantau",
        "risk_emoji": "🟡",
        "basis": "Intensitas bermain tinggi (median 69 taruhan); risiko dari sisi frekuensi, bukan kerugian.",
        "recommendation": (
            "Disarankan pemantauan berkala terhadap frekuensi sesi bermain serta "
            "pertimbangkan pengingat durasi bermain (reality check)."
        ),
    },
    "Taruhan Nominal Tinggi": {
        "risk_level": "Perlu Dipantau",
        "risk_emoji": "🟡",
        "basis": "Menguasai ~88,6% perputaran dana; risiko dari sisi eksposur nominal, bukan kerugian.",
        "recommendation": (
            "Disarankan pemantauan eksposur nominal dan verifikasi batas transaksi "
            "secara berkala oleh tim kepatuhan."
        ),
    },
    "Target Menengah": {
        "risk_level": "Tinggi",
        "risk_emoji": "🔴",
        "basis": "ROI negatif (−24,6%) dengan 61% pemain mengalami kerugian.",
        "recommendation": (
            "Disarankan pengiriman pesan edukasi responsible gambling, penawaran opsi "
            "batas setor mandiri, dan peninjauan oleh analis."
        ),
    },
    "Target Cashout Tinggi": {
        "risk_level": "Tinggi",
        "risk_emoji": "🔴",
        "basis": "ROI negatif (−23,3%), win rate sangat rendah (0,14), dan 61% pemain rugi.",
        "recommendation": (
            "Disarankan prioritas peninjauan analis, pesan responsible gambling proaktif, "
            "serta penawaran fitur batas setor atau jeda bermain (cooling-off)."
        ),
    },
}

OUTPUT_COLS = [
    "cluster_id",
    "segment",
    "risk_level",
    "confidence",
    "is_borderline",
    "is_anomaly",
    "is_extrapolated",
    "extrapolation_warning",
    "recommendation",
]


def build_segment_map(kmeans: Any, scaler: Any) -> Dict[str, Dict[str, Any]]:
    """Derive deterministic cluster_id -> segment mapping from K-Means centroids.

    Rules match the UTS training notebook exactly:
    1. Highest ``avg_bet`` -> ``Taruhan Nominal Tinggi``
    2. Among remaining, highest ``avg_cashout`` -> ``Target Cashout Tinggi``
    3. Among remaining, highest ``total_bets`` -> ``Frekuensi Tinggi, Target Rendah``
    4. Remaining two sorted by ``avg_cashout``:
       - lower -> ``Target Rendah, Win Rate Tinggi``
       - higher -> ``Target Menengah``
    """
    centers_log = scaler.inverse_transform(kmeans.cluster_centers_)
    centroids_df = pd.DataFrame(centers_log, columns=FEATURE_COLS)
    for col in LOG_COLS:
        centroids_df[col] = np.expm1(centroids_df[col])

    remaining = set(range(len(centroids_df)))
    assigned: Dict[int, str] = {}

    cid_high_stake = int(centroids_df.loc[list(remaining), "avg_bet"].idxmax())
    assigned[cid_high_stake] = "Taruhan Nominal Tinggi"
    remaining.remove(cid_high_stake)

    cid_high_cashout = int(centroids_df.loc[list(remaining), "avg_cashout"].idxmax())
    assigned[cid_high_cashout] = "Target Cashout Tinggi"
    remaining.remove(cid_high_cashout)

    cid_high_freq = int(centroids_df.loc[list(remaining), "total_bets"].idxmax())
    assigned[cid_high_freq] = "Frekuensi Tinggi, Target Rendah"
    remaining.remove(cid_high_freq)

    rem_sorted = sorted(remaining, key=lambda idx: float(centroids_df.loc[idx, "avg_cashout"]))
    assigned[rem_sorted[0]] = "Target Rendah, Win Rate Tinggi"
    assigned[rem_sorted[1]] = "Target Menengah"

    segment_map: Dict[str, Dict[str, Any]] = {}
    for cid in sorted(assigned.keys()):
        seg_name = assigned[cid]
        meta = SEGMENT_METADATA[seg_name]
        row = centroids_df.loc[cid]
        segment_map[str(cid)] = {
            "cluster_id": cid,
            "segment": seg_name,
            "risk_level": meta["risk_level"],
            "risk_emoji": meta["risk_emoji"],
            "basis": meta["basis"],
            "recommendation": meta["recommendation"],
            "centroid": {
                "total_bets": round(float(row["total_bets"]), 2),
                "avg_bet": round(float(row["avg_bet"]), 2),
                "win_rate": round(float(row["win_rate"]), 4),
                "avg_cashout": round(float(row["avg_cashout"]), 2),
            },
        }
    return segment_map


def load_artifacts(models_dir: Optional[Union[str, Path]] = None) -> Dict[str, Any]:
    """Load trained model artifacts and metadata from ``models_dir``.

    Required files: ``scaler.pkl``, ``kmeans.pkl``, ``segment_map.json``, ``reference_stats.json``.
    Optional files (Role B): ``gmm.pkl``, ``isolation_forest.pkl``.
    """
    base_dir = Path(models_dir) if models_dir is not None else DEFAULT_MODELS_DIR

    required_files = {
        "scaler": base_dir / "scaler.pkl",
        "kmeans": base_dir / "kmeans.pkl",
        "segment_map": base_dir / "segment_map.json",
        "reference_stats": base_dir / "reference_stats.json",
    }

    missing = [str(p) for p in required_files.values() if not p.exists()]
    if missing:
        raise FileNotFoundError(
            f"Artefak model wajib tidak ditemukan: {missing}. "
            "Pastikan artefak telah diekspor ke folder models/."
        )

    artifacts: Dict[str, Any] = {
        "scaler": joblib.load(required_files["scaler"]),
        "kmeans": joblib.load(required_files["kmeans"]),
        "segment_map": json.loads(required_files["segment_map"].read_text(encoding="utf-8")),
        "reference_stats": json.loads(
            required_files["reference_stats"].read_text(encoding="utf-8")
        ),
        "gmm": None,
        "isolation_forest": None,
    }

    gmm_path = base_dir / "gmm.pkl"
    if gmm_path.exists():
        artifacts["gmm"] = joblib.load(gmm_path)

    iforest_path = base_dir / "isolation_forest.pkl"
    if iforest_path.exists():
        artifacts["isolation_forest"] = joblib.load(iforest_path)

    return artifacts


def predict(
    df: pd.DataFrame,
    artifacts: Optional[Dict[str, Any]] = None,
    models_dir: Optional[Union[str, Path]] = None,
) -> pd.DataFrame:
    """Run the full behavioral risk profiling pipeline on a DataFrame of accounts.

    - Accounts with ``total_bets < MIN_BETS`` receive ``Data belum cukup`` and are not scored.
    - Inputs outside training P1-P99 receive an extrapolation warning without blocking prediction.
    - K-Means assigns the primary behavioral segment via ``segment_map.json``.
    - GMM (when available) supplies ``confidence`` and ``is_borderline`` (< 0.6).
    - Isolation Forest (when available) flags anomalies as ``Review manual`` while keeping
      the nearest K-Means segment as reference info (never dropping the row).
    """
    if artifacts is None:
        artifacts = load_artifacts(models_dir=models_dir)

    result = df.copy()
    if result.empty:
        for col in OUTPUT_COLS:
            result[col] = pd.Series(dtype=object)
        return result

    missing_feats = [c for c in FEATURE_COLS if c not in result.columns]
    if missing_feats:
        raise ValueError(f"Kolom fitur wajib tidak ditemukan untuk inferensi: {missing_feats}")

    # Initialize output columns with defaults (for insufficient data rows)
    result["cluster_id"] = pd.Series([None] * len(result), index=result.index, dtype=object)
    result["segment"] = INSUFFICIENT_DATA_STATUS
    result["risk_level"] = INSUFFICIENT_DATA_STATUS
    result["confidence"] = np.nan
    result["is_borderline"] = False
    result["is_anomaly"] = False
    result["is_extrapolated"] = False
    result["extrapolation_warning"] = ""
    result["recommendation"] = INSUFFICIENT_DATA_RECOMMENDATION

    eligible_mask = result["total_bets"].astype(float) >= MIN_BETS
    if not eligible_mask.any():
        return result

    eligible_df = result.loc[eligible_mask]
    scaler = artifacts["scaler"]
    kmeans = artifacts["kmeans"]
    segment_map = artifacts["segment_map"]
    reference_stats = artifacts["reference_stats"]
    gmm = artifacts.get("gmm")
    isolation_forest = artifacts.get("isolation_forest")

    # 1. Extrapolation check (P1-P99, non-blocking)
    extrap_flags, extrap_warnings = check_extrapolation(eligible_df, reference_stats)
    result.loc[eligible_mask, "is_extrapolated"] = extrap_flags
    result.loc[eligible_mask, "extrapolation_warning"] = extrap_warnings

    # 2. Feature transformation (log1p + StandardScaler)
    X_scaled = transform_features(eligible_df, scaler)

    # 3. K-Means prediction & centroid-locked segment mapping
    cluster_ids = kmeans.predict(X_scaled)
    segments = []
    risk_levels = []
    recommendations = []
    for cid in cluster_ids:
        entry = segment_map[str(int(cid))]
        segments.append(entry["segment"])
        risk_levels.append(entry["risk_level"])
        recommendations.append(entry["recommendation"])

    result.loc[eligible_mask, "cluster_id"] = [int(c) for c in cluster_ids]
    result.loc[eligible_mask, "segment"] = segments
    result.loc[eligible_mask, "risk_level"] = risk_levels
    result.loc[eligible_mask, "recommendation"] = recommendations

    # 4. GMM confidence & borderline flag (optional until Role B exports gmm.pkl)
    if gmm is not None:
        probas = gmm.predict_proba(X_scaled)
        confidences = np.max(probas, axis=1)
        borderline_flags = confidences < BORDERLINE_THRESHOLD
        result.loc[eligible_mask, "confidence"] = np.round(confidences, 4)
        result.loc[eligible_mask, "is_borderline"] = borderline_flags

    # 5. Isolation Forest anomaly flag (optional until Role B exports isolation_forest.pkl)
    if isolation_forest is not None:
        iso_preds = isolation_forest.predict(X_scaled)
        anomaly_flags = iso_preds == -1
        result.loc[eligible_mask, "is_anomaly"] = anomaly_flags

        eligible_indices = result.index[eligible_mask]
        anomaly_indices = eligible_indices[anomaly_flags]
        if len(anomaly_indices) > 0:
            # Keep nearest K-Means segment as reference; escalate risk_level to "Review manual"
            result.loc[anomaly_indices, "risk_level"] = ANOMALY_RISK_LEVEL
            result.loc[anomaly_indices, "recommendation"] = ANOMALY_RECOMMENDATION

    return result


def predict_single(
    total_bets: int,
    avg_bet: float,
    win_rate: float,
    avg_cashout: float,
    account_id: str = "SIM_ACCOUNT",
    artifacts: Optional[Dict[str, Any]] = None,
    models_dir: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Validate and predict a single account profile for Module 1 (Single Profile Simulator)."""
    single_df = pd.DataFrame(
        [
            {
                "account_id": account_id,
                "total_bets": total_bets,
                "avg_bet": avg_bet,
                "win_rate": win_rate,
                "avg_cashout": avg_cashout,
            }
        ]
    )
    valid_df, invalid_df = validate_aggregated(single_df)
    if not invalid_df.empty:
        raise ValueError(f"Input profil tidak valid: {invalid_df.loc[0, 'error_reason']}")

    scored = predict(valid_df, artifacts=artifacts, models_dir=models_dir)
    record = scored.iloc[0].to_dict()
    record["disclaimer"] = DISCLAIMER_TEXT
    return record
