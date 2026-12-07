import csv
from io import StringIO

import pandas as pd
import streamlit as st

from pages.shared.scoring import (
    DISCLAIMER,
    INSUFFICIENT,
    load_reference_stats,
    prepare_accounts,
    score_accounts,
    warn_outside_training_range,
)
from src.preprocessing import MIN_BETS


def read_csv(file):
    text = file.getvalue().decode("utf-8-sig")
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    header = next((row for row in reader if row), [])
    if len(header) != len(set(header)):
        raise ValueError("Nama kolom CSV harus unik.")

    rows = []
    for row in reader:
        if not row:
            continue
        if len(row) != len(header):
            raise ValueError(f"Jumlah kolom di baris {reader.line_num} tidak cocok dengan header CSV.")
        rows.append(row)
    if not rows:
        raise ValueError("CSV tidak berisi baris data.")
    return pd.DataFrame(rows, columns=header)

st.title("Batch CSV Auditor")
st.caption("Data hanya diproses di memori sesi.")
st.caption(DISCLAIMER)

st.caption(
    "Unggah CSV per akun dengan kolom account_id, total_bets, avg_bet, win_rate, avg_cashout, "
    "atau log taruhan dengan kolom account_id, bet, cashed_out."
)
file = st.file_uploader("Upload CSV", type="csv")
if file is None:
    st.session_state.pop("scored_batch", None)
    st.stop()

st.session_state.pop("scored_batch", None)
try:
    accounts, invalid = prepare_accounts(read_csv(file))
except (csv.Error, ValueError, FileNotFoundError) as exc:
    st.error(f"File tidak bisa diproses. {exc}")
    st.stop()

if not invalid.empty:
    st.warning(f"{len(invalid)} baris tidak valid.")
    st.dataframe(invalid, hide_index=True)

if accounts.empty:
    st.error("Tidak ada baris valid untuk diproses.")
    st.stop()

try:
    stats = load_reference_stats()
except (ValueError, FileNotFoundError) as exc:
    st.warning(f"Pemeriksaan rentang data latih belum tersedia. {exc}")
else:
    warn_outside_training_range(accounts, stats)

try:
    result = score_accounts(accounts)
except (ValueError, FileNotFoundError) as exc:
    st.error(f"Prediksi belum dapat dijalankan. {exc}")
    insufficient = accounts.loc[accounts["total_bets"].lt(MIN_BETS)]
    if not insufficient.empty:
        st.dataframe(insufficient.assign(risk_level=INSUFFICIENT), hide_index=True)
    st.stop()

st.session_state["scored_batch"] = result

levels = sorted(result["risk_level"].dropna().unique())
chosen = st.multiselect("Filter level risiko", levels, default=levels)
st.dataframe(result[result["risk_level"].isin(chosen)], hide_index=True)

st.download_button(
    "Unduh semua hasil (CSV)",
    result.to_csv(index=False).encode("utf-8"),
    file_name="gamblerisk_results.csv",
    mime="text/csv",
)
