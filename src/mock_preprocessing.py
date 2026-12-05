"""SEMENTARA: validasi & agregasi sampai src/preprocessing.py (Role A) jadi."""

import numpy as np
import pandas as pd

FEATURES = ["total_bets", "avg_bet", "win_rate", "avg_cashout"]
AGG_COLS = ["account_id", *FEATURES]
RAW_COLS = ["account_id", "bet", "cashed_out"]


def _split(df, reasons):
    bad = reasons != ""
    return df[~bad].copy(), df[bad].assign(alasan=reasons[bad].str.rstrip("; "))


def _check(df, cols, optional=()):
    """Ubah kolom ke angka dan kumpulkan alasan per baris."""
    out = df.copy()
    reasons = pd.Series("", index=df.index)
    reasons[df["account_id"].isna()] += "account_id kosong; "
    for col in cols:
        num = pd.to_numeric(df[col], errors="coerce")
        empty_ok = df[col].isna() & (col in optional)
        reasons[~np.isfinite(num) & ~empty_ok] += f"{col} kosong/bukan angka; "
        reasons[num < 0] += f"{col} negatif; "
        out[col] = num
    return out, reasons


def prepare(df):
    """Return (data per akun, baris invalid). ValueError kalau file tidak bisa dipakai."""
    if df.empty:
        raise ValueError("File tidak punya baris data.")

    if set(AGG_COLS) <= set(df.columns):
        out, reasons = _check(df, FEATURES)
        reasons[out["win_rate"] > 1] += "win_rate lebih dari 1; "
        valid, invalid = _split(out, reasons)
        invalid = df.loc[invalid.index].assign(alasan=invalid["alasan"])  # nilai asli
        return valid, invalid

    if set(RAW_COLS) <= set(df.columns):
        out, reasons = _check(df, ["bet", "cashed_out"], optional=("cashed_out",))
        valid, invalid = _split(out, reasons)
        invalid = df.loc[invalid.index].assign(alasan=invalid["alasan"])
        agg = valid.groupby("account_id", as_index=False).agg(
            total_bets=("bet", "size"),
            avg_bet=("bet", "mean"),
            win_rate=("cashed_out", lambda s: s.notna().mean()),
            avg_cashout=("cashed_out", "mean"),
        )
        if not agg.empty:
            agg["avg_cashout"] = agg["avg_cashout"].fillna(1.0)
        return agg, invalid

    raise ValueError(
        f"Kolom tidak sesuai. Butuh {', '.join(AGG_COLS)} ATAU {', '.join(RAW_COLS)}."
    )