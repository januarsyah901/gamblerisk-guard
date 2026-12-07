"""Input validation, raw bet aggregation, extrapolation checks, and feature transformation.

Must reproduce the training notebook exactly:
- Features: total_bets, avg_bet, win_rate, avg_cashout.
- log1p on total_bets, avg_bet, avg_cashout; win_rate stays as is.
- avg_cashout = mean cash-out multiplier over winning bets; 1.0 for accounts that never won.
- Accounts with fewer than MIN_BETS bets are out of scope ("Data belum cukup").
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

FEATURE_COLS: List[str] = ["total_bets", "avg_bet", "win_rate", "avg_cashout"]
LOG_COLS: List[str] = ["total_bets", "avg_bet", "avg_cashout"]
MIN_BETS: int = 10

AGGREGATED_REQUIRED_COLS: List[str] = ["account_id", *FEATURE_COLS]
RAW_REQUIRED_COLS: List[str] = ["account_id", "bet", "cashed_out"]

INSUFFICIENT_DATA_STATUS: str = "Data belum cukup"


def detect_csv_format(df: pd.DataFrame) -> str:
    """Detect whether an uploaded DataFrame is aggregated or raw bet logs.

    Returns:
        "aggregated" or "raw".

    Raises:
        ValueError: If the DataFrame is empty or does not match either schema.
    """
    if df is None or df.empty:
        raise ValueError("File CSV kosong. Harap unggah file yang berisi data.")

    cols = set(df.columns)
    if set(AGGREGATED_REQUIRED_COLS).issubset(cols):
        return "aggregated"
    if set(RAW_REQUIRED_COLS).issubset(cols):
        return "raw"

    missing_agg = [c for c in AGGREGATED_REQUIRED_COLS if c not in cols]
    missing_raw = [c for c in RAW_REQUIRED_COLS if c not in cols]
    raise ValueError(
        "Skema kolom CSV tidak dikenali. "
        f"Untuk format teragregasi, kolom yang kurang: {missing_agg}. "
        f"Untuk format log mentah, kolom yang kurang: {missing_raw}."
    )


def validate_aggregated(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Validate an aggregated account-level DataFrame.

    Checks required columns, numeric types, non-negative values, and win_rate in [0, 1].
    Invalid rows are separated with an ``error_reason`` column instead of being dropped silently.

    Returns:
        (valid_df, invalid_df)
    """
    if df is None or df.empty:
        raise ValueError("File CSV kosong. Harap unggah file yang berisi data.")

    missing = [c for c in AGGREGATED_REQUIRED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {missing}")

    work = df.copy()
    n_rows = len(work)
    reason_lists: List[List[str]] = [[] for _ in range(n_rows)]

    # Check account_id (vectorized mask)
    acc_str = work["account_id"].astype(str).str.strip()
    bad_acc = work["account_id"].isna() | (acc_str == "")
    for idx in np.flatnonzero(bad_acc.to_numpy()):
        reason_lists[idx].append("account_id kosong")

    # Parse numeric feature columns (vectorized masks)
    parsed: Dict[str, pd.Series] = {}
    for col in FEATURE_COLS:
        raw_col = work[col]
        is_empty = raw_col.isna() | (raw_col.astype(str).str.strip() == "")
        numeric = pd.to_numeric(raw_col, errors="coerce")
        parsed[col] = numeric

        is_invalid_num = (~is_empty) & (numeric.isna() | (~np.isfinite(numeric.fillna(0.0))))
        for idx in np.flatnonzero(is_empty.to_numpy()):
            reason_lists[idx].append(f"{col} kosong")
        for idx in np.flatnonzero(is_invalid_num.to_numpy()):
            reason_lists[idx].append(f"{col} bukan angka valid")

        valid_num_mask = (~is_empty) & (~is_invalid_num)
        if col == "win_rate":
            out_of_bounds = valid_num_mask & ((numeric < 0.0) | (numeric > 1.0))
            for idx in np.flatnonzero(out_of_bounds.to_numpy()):
                reason_lists[idx].append("win_rate harus di rentang [0, 1]")
        else:
            is_neg = valid_num_mask & (numeric < 0.0)
            for idx in np.flatnonzero(is_neg.to_numpy()):
                reason_lists[idx].append(f"{col} bernilai negatif")

    error_strings = ["; ".join(r) for r in reason_lists]
    invalid_mask = pd.Series([bool(s) for s in error_strings], index=work.index)

    invalid_df = work.loc[invalid_mask].copy()
    invalid_df["error_reason"] = [s for s in error_strings if s]

    valid_df = work.loc[~invalid_mask].copy()
    for col in FEATURE_COLS:
        valid_df[col] = parsed[col].loc[~invalid_mask].astype(float)
    valid_df["total_bets"] = valid_df["total_bets"].round().astype(int)
    valid_df["account_id"] = valid_df["account_id"].astype(str).str.strip()

    return valid_df.reset_index(drop=True), invalid_df.reset_index(drop=True)


def validate_raw_bets(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Validate a raw per-bet transaction log DataFrame.

    Required columns: ``account_id``, ``bet``, ``cashed_out`` (empty/NaN means loss).

    Returns:
        (valid_df, invalid_df) where ``invalid_df`` includes ``error_reason``.
    """
    if df is None or df.empty:
        raise ValueError("File CSV kosong. Harap unggah file yang berisi data.")

    missing = [c for c in RAW_REQUIRED_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Kolom wajib log mentah tidak ditemukan: {missing}")

    work = df.copy()
    reasons: List[List[str]] = [[] for _ in range(len(work))]

    for idx, val in enumerate(work["account_id"]):
        if pd.isna(val) or str(val).strip() == "":
            reasons[idx].append("account_id kosong")

    bet_num = pd.to_numeric(work["bet"], errors="coerce")
    for idx, (orig, num) in enumerate(zip(work["bet"], bet_num)):
        if pd.isna(orig) or str(orig).strip() == "":
            reasons[idx].append("bet kosong")
        elif pd.isna(num) or not np.isfinite(num):
            reasons[idx].append("bet bukan angka valid")
        elif num < 0.0:
            reasons[idx].append("bet bernilai negatif")

    co_num = pd.to_numeric(work["cashed_out"], errors="coerce")
    for idx, (orig, num) in enumerate(zip(work["cashed_out"], co_num)):
        is_empty = pd.isna(orig) or str(orig).strip() == ""
        if not is_empty:
            if pd.isna(num) or not np.isfinite(num):
                reasons[idx].append("cashed_out bukan angka valid")
            elif num < 0.0:
                reasons[idx].append("cashed_out bernilai negatif")

    error_strings = ["; ".join(r) for r in reasons]
    invalid_mask = pd.Series([bool(s) for s in error_strings], index=work.index)

    invalid_df = work.loc[invalid_mask].copy()
    invalid_df["error_reason"] = [s for s in error_strings if s]

    valid_df = work.loc[~invalid_mask].copy()
    valid_df["account_id"] = valid_df["account_id"].astype(str).str.strip()
    valid_df["bet"] = bet_num.loc[~invalid_mask].astype(float)
    valid_df["cashed_out"] = co_num.loc[~invalid_mask].astype(float)

    return valid_df.reset_index(drop=True), invalid_df.reset_index(drop=True)


def aggregate_raw_bets(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Aggregate raw per-bet logs into account-level behavioral profiles.

    Reproduces the UTS training notebook aggregation:
    - ``total_bets``: number of bets
    - ``avg_bet``: mean stake per bet
    - ``win_rate``: fraction of bets with non-null ``cashed_out``
    - ``avg_cashout``: mean ``cashed_out`` over winning bets, filled with 1.0 if never won
    - ``total_profit``: informative outcome column (excluded from model features)

    Returns:
        (aggregated_df, invalid_rows_df)
    """
    valid_raw, invalid_raw = validate_raw_bets(df)

    if valid_raw.empty:
        empty_agg = pd.DataFrame(columns=[*AGGREGATED_REQUIRED_COLS, "total_profit"])
        return empty_agg, invalid_raw

    work = valid_raw.copy()
    work["_is_win"] = work["cashed_out"].notna().astype(float)
    work["_bet_profit"] = np.where(
        work["cashed_out"].notna(),
        work["bet"] * (work["cashed_out"].fillna(0.0) - 1.0),
        -work["bet"],
    )

    agg = (
        work.groupby("account_id", sort=False)
        .agg(
            total_bets=("bet", "count"),
            avg_bet=("bet", "mean"),
            win_rate=("_is_win", "mean"),
            avg_cashout=("cashed_out", "mean"),
            total_profit=("_bet_profit", "sum"),
        )
        .reset_index()
    )

    # Accounts that never won get avg_cashout = 1.0 (consistent with UTS notebook)
    agg["avg_cashout"] = agg["avg_cashout"].fillna(1.0)
    agg["total_bets"] = agg["total_bets"].astype(int)

    return agg, invalid_raw


def log_transform(df: pd.DataFrame) -> pd.DataFrame:
    """Apply log1p transformation to skewed features, leaving win_rate unchanged."""
    missing = [c for c in FEATURE_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Kolom fitur tidak lengkap untuk transformasi: {missing}")

    transformed = df[FEATURE_COLS].astype(float).copy()
    for col in LOG_COLS:
        transformed[col] = np.log1p(np.maximum(transformed[col], 0.0))
    return transformed


def transform_features(df: pd.DataFrame, scaler: Any) -> np.ndarray:
    """Transform behavioral features with log1p followed by the fitted StandardScaler."""
    logged = log_transform(df)
    return scaler.transform(logged)


def check_extrapolation(
    df: pd.DataFrame,
    reference_stats: Dict[str, Any],
) -> Tuple[pd.Series, pd.Series]:
    """Flag rows whose feature values fall outside the training P1-P99 range.

    Extrapolation warnings do not block prediction (PRD FR-11).

    Returns:
        (is_extrapolated_series, warning_message_series) aligned with ``df.index``.
    """
    ranges = reference_stats.get("feature_ranges", {})
    n_rows = len(df)
    warning_lists: List[List[str]] = [[] for _ in range(n_rows)]

    for col in FEATURE_COLS:
        bounds = ranges.get(col)
        if not bounds or col not in df.columns:
            continue
        vals = df[col].astype(float).to_numpy()
        p1 = float(bounds["p1"])
        p99 = float(bounds["p99"])

        low_indices = np.flatnonzero(vals < p1)
        high_indices = np.flatnonzero(vals > p99)
        for idx in low_indices:
            warning_lists[idx].append(f"{col} ({vals[idx]:.2f}) < P1 ({p1:.2f})")
        for idx in high_indices:
            warning_lists[idx].append(f"{col} ({vals[idx]:.2f}) > P99 ({p99:.2f})")

    messages = ["; ".join(w) for w in warning_lists]
    flags = [bool(m) for m in messages]

    return (
        pd.Series(flags, index=df.index, dtype=bool),
        pd.Series(messages, index=df.index, dtype=object),
    )
