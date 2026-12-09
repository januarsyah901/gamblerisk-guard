"""Validate account profiles or aggregate raw bet logs into model features."""

from decimal import Decimal, InvalidOperation

import numpy as np
import pandas as pd

FEATURE_COLS = ["total_bets", "avg_bet", "win_rate", "avg_cashout"]
LOG_COLS = ["total_bets", "avg_bet", "avg_cashout"]
MIN_BETS = 10
MAX_TOTAL_BETS = (1 << 64) - 1

AGGREGATED_REQUIRED_COLS = ["account_id", *FEATURE_COLS]
RAW_REQUIRED_COLS = ["account_id", "bet", "cashed_out"]
PREDICTION_COLS = [
    "segment", "risk_level", "confidence", "is_borderline", "is_anomaly", "recommendation"
]


def _blank(values):
    return values.isna() | values.astype("string").str.strip().eq("").fillna(False)


def _parse_count(value):
    """Return an exact UInt64-compatible count, or None for a rejected cell."""
    if isinstance(value, (bool, np.bool_)):
        return None
    if isinstance(value, (int, np.integer)):
        integer = int(value)
        return integer if 0 <= integer <= MAX_TOTAL_BETS else None
    if isinstance(value, (float, np.floating)):
        if not value.is_integer():
            return None
        integer = int(value)
        return integer if 0 <= integer <= MAX_TOTAL_BETS else None
    if isinstance(value, str):
        if "_" in value:
            return None
        try:
            value = Decimal(value)
        except InvalidOperation:
            return None
    if not isinstance(value, Decimal) or not value.is_finite():
        return None
    if value.is_zero():
        return 0
    # Bound the value before converting to int, even for compact literals like 1e999999.
    if not 0 <= value <= MAX_TOTAL_BETS or value != value.to_integral_value():
        return None
    return int(value)


def prepare(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return valid account profiles and original rejected rows with an ``alasan``.

    A profile needs account_id, total_bets (whole count in the UInt64 range), avg_bet, win_rate and
    avg_cashout. Optional total_profit may be blank or a signed finite number.
    Extra columns and the index survive profile validation. Raw logs need
    account_id, bet and cashed_out. Each nonblank cash-out is a winning bet.
    Only valid bets enter the counts and means, in first-seen account order.
    A loss has a blank cash-out and a never-winning account has avg_cashout=1.
    Both formats retain accounts with fewer than ten bets for status reporting.

    Empty files, incomplete schemas and reserved output names raise ValueError.
    A recognized schema with only invalid rows still returns all row errors.
    """
    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("File kosong. Sertakan header dan setidaknya satu baris data.")
    if not df.columns.is_unique:
        raise ValueError("Nama kolom harus unik.")
    aggregated = set(AGGREGATED_REQUIRED_COLS).issubset(df.columns)
    if not aggregated and not set(RAW_REQUIRED_COLS).issubset(df.columns):
        raise ValueError(
            f"Kolom wajib profil: {', '.join(AGGREGATED_REQUIRED_COLS)}. "
            f"Kolom wajib log: {', '.join(RAW_REQUIRED_COLS)}."
        )
    reserved = df.columns.intersection(["alasan", *PREDICTION_COLS] if aggregated else ["alasan"])
    if len(reserved):
        raise ValueError(f"Nama kolom dicadangkan untuk hasil: {', '.join(reserved)}.")

    clean = df.copy()
    reasons = pd.Series("", index=df.index, dtype="string")

    def reject(mask, message):
        reasons.loc[mask] += message + "; "

    reject(_blank(df["account_id"]), "account_id wajib diisi")
    if aggregated:
        # Construct from objects so missing values cannot promote exact integers to float.
        counts = np.array([_parse_count(value) for value in df["total_bets"]], dtype=object)
        clean["total_bets"] = pd.array(counts, dtype="UInt64")
        reject(clean["total_bets"].isna(),
               f"total_bets harus bilangan bulat antara 0 dan {MAX_TOTAL_BETS}")
    columns = ["avg_bet", "win_rate", "avg_cashout"] if aggregated else ["bet", "cashed_out"]
    if aggregated and "total_profit" in df:
        columns.append("total_profit")
    for col in columns:
        # Parsing text also rejects booleans and datetimes as numeric values.
        values = pd.to_numeric(df[col].astype("string").str.strip(), errors="coerce")
        finite = np.isfinite(values).fillna(False)
        required = ~_blank(df[col]) if col in ("cashed_out", "total_profit") else True
        reject(~finite & required, f"{col} harus berupa angka hingga")
        if col != "total_profit":
            reject(finite & values.lt(0), f"{col} tidak boleh negatif")
        if col == "win_rate":
            reject(finite & values.gt(1), "win_rate harus antara 0 dan 1")
        clean[col] = values

    valid_mask = reasons.eq("")
    invalid = df.loc[~valid_mask].copy()
    invalid["alasan"] = reasons.loc[~valid_mask].str.rstrip("; ")
    valid = clean.loc[valid_mask].copy()
    if aggregated:
        return valid, invalid

    valid["won"] = valid["cashed_out"].notna()
    groups = valid.groupby("account_id", sort=False, observed=True)
    accounts = groups.agg(
        total_bets=("bet", "size"),
        avg_bet=("bet", "mean"),
        win_rate=("won", "mean"),
        avg_cashout=("cashed_out", "mean"),
    )
    # A finite mean can overflow during summation for very large stakes.
    for source, target in [("bet", "avg_bet"), ("cashed_out", "avg_cashout")]:
        overflow = groups[source].count().gt(0) & ~np.isfinite(accounts[target]).fillna(False)
        for account_id in accounts.index[overflow]:
            values = groups.get_group(account_id)[source].dropna().to_numpy(dtype=float)
            largest = values.max()
            accounts.at[account_id, target] = (values / largest).mean() * largest
    accounts["avg_cashout"] = accounts["avg_cashout"].fillna(1.0)
    return accounts.reset_index(), invalid


def transform(df: pd.DataFrame, scaler):
    """Apply the training feature order and log1p transforms, then the fitted scaler."""
    features = df[FEATURE_COLS].astype(float)
    features[LOG_COLS] = np.log1p(features[LOG_COLS])
    return scaler.transform(features if hasattr(scaler, "feature_names_in_") else features.to_numpy())
