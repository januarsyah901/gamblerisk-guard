import pandas as pd
import streamlit as st

from src.mock_inference import predict  # TODO: ganti ke src.inference
from src.mock_preprocessing import prepare  # TODO: ganti ke src.preprocessing

st.title("Batch CSV Auditor")
st.caption("Data hanya diproses di memori sesi, tidak disimpan.")

file = st.file_uploader("Upload CSV (per akun atau log taruhan mentah)", type="csv")
if file is None:
    st.session_state.pop("scored_batch", None)
    st.stop()

try:
    accounts, invalid = prepare(pd.read_csv(file))
except (ValueError, UnicodeDecodeError) as e:  # termasuk file kosong / CSV rusak
    st.session_state.pop("scored_batch", None)
    st.error(f"File tidak bisa diproses: {e}")
    st.stop()

if not invalid.empty:
    st.warning(f"{len(invalid)} baris tidak valid dan tidak ikut dihitung.")
    st.dataframe(invalid, hide_index=True)

if accounts.empty:
    st.session_state.pop("scored_batch", None)
    st.error("Tidak ada baris valid untuk diproses.")
    st.stop()

result = predict(accounts)
result.loc[result["is_anomaly"].fillna(False).astype(bool), "risk_level"] = "Review manual"
st.session_state["scored_batch"] = result  # dipakai Modul 3

levels = sorted(result["risk_level"].unique())
chosen = st.multiselect("Filter level risiko", levels, default=levels)
st.dataframe(result[result["risk_level"].isin(chosen)], hide_index=True)

st.download_button(
    "Unduh semua hasil (CSV)",
    result.to_csv(index=False).encode("utf-8"),
    file_name="gamblerisk_results.csv",
    mime="text/csv",
)
st.caption("Hasil ini indikasi untuk ditinjau analis, bukan diagnosis.")