import pandas as pd
import streamlit as st

from pages.shared.scoring import (
    DISCLAIMER,
    load_reference_stats,
    prepare_accounts,
    score_accounts,
    warn_outside_training_range,
)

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
    uploaded = pd.read_csv(file, dtype={"account_id": "string"})
    if uploaded.empty:
        raise ValueError("CSV tidak berisi baris data.")
    if not isinstance(uploaded.index, pd.RangeIndex):
        raise ValueError("Jumlah kolom pada baris data tidak cocok dengan header CSV.")
    accounts, invalid = prepare_accounts(uploaded)
except (ValueError, FileNotFoundError) as exc:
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
