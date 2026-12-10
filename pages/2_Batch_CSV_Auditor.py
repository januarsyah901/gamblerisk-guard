import csv
from io import StringIO

import pandas as pd
import streamlit as st

from pages.shared.scoring import (
    DATA_DIR,
    DISCLAIMER,
    INSUFFICIENT,
    load_reference_stats,
    load_sample_csv_bytes,
    prepare_accounts,
    score_accounts,
    warn_outside_training_range,
)
from pages.shared.ui import bs_page_header, setup_shell
from src.preprocessing import MIN_BETS


def read_csv(file):
    text = file.getvalue().decode("utf-8-sig")
    source = StringIO(text, newline="")
    reader = csv.reader(source, strict=True)
    header = next((row for row in reader if row), [])
    if len(header) != len(set(header)):
        raise ValueError("Nama kolom CSV harus unik.")

    rows = []
    malformed = []
    start_line, start_offset = reader.line_num + 1, source.tell()
    for row in reader:
        end_offset = source.tell()
        if row:
            if len(row) == len(header):
                rows.append(row)
            else:
                malformed.append({
                    "Baris": start_line,
                    "Rekaman CSV": text[start_offset:end_offset].rstrip("\r\n"),
                    "alasan": f"Jumlah kolom {len(row)}, seharusnya {len(header)}.",
                })
        start_line, start_offset = reader.line_num + 1, end_offset
    if not rows and not malformed:
        raise ValueError("CSV tidak berisi baris data.")
    return pd.DataFrame(rows, columns=header), pd.DataFrame(malformed)


st.set_page_config(
    page_title="Batch Audit | GambleRisk Guard",
    page_icon=":material/fact_check:",
    layout="wide",
    initial_sidebar_state="expanded",
)
setup_shell("auditor")

bs_page_header("Batch Audit", "Batch CSV Auditor", f"Data hanya diproses di memori sesi. {DISCLAIMER}")

# Shuffled 2-column top section: Schema Guide on LEFT, Upload Dropzone on RIGHT
col_guide, col_upload = st.columns([1.0, 1.5], gap="medium")

with col_guide:
    st.markdown(
        """
        <div class="bs-card" style="height:100%;">
          <div class="bs-card-header">
            <span>Accepted CSV Formats</span>
            <span class="bs-badge bs-badge-secondary">2 Schemas</span>
          </div>
          <div class="bs-card-body" style="font-size:0.84rem;color:#495057;">
            <div style="margin-bottom:0.6rem;">
              <b>1. Aggregated Accounts</b><br>
              <code>account_id, total_bets, avg_bet, win_rate, avg_cashout</code>
            </div>
            <div>
              <b>2. Raw Bet Logs</b><br>
              <code>account_id, bet, cashed_out</code>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col_upload:
    with st.container(border=True):
        st.markdown(
            '<div class="bs-inline-header"><span>Upload CSV Dataset</span>'
            '<span class="bs-badge bs-badge-primary">In-Memory</span></div>',
            unsafe_allow_html=True,
        )
        file = st.file_uploader("Upload CSV", type="csv", label_visibility="collapsed")
        if file is None:
            st.session_state.pop("scored_batch", None)
            sample_path = DATA_DIR / "sample_test.csv"
            if sample_path.exists():
                st.download_button(
                    "Unduh sample_test.csv (15 skenario uji)",
                    load_sample_csv_bytes(),
                    file_name="sample_test.csv",
                    mime="text/csv",
                )
            st.stop()

st.session_state.pop("scored_batch", None)
try:
    uploaded, malformed = read_csv(file)
except (csv.Error, ValueError) as exc:
    st.error(f"File tidak bisa diproses. {exc}")
    st.stop()

if not malformed.empty:
    st.warning(f"{len(malformed)} rekaman memiliki jumlah kolom yang salah.")
    st.dataframe(malformed, hide_index=True, use_container_width=True)

if uploaded.empty:
    st.error("Tidak ada baris valid untuk diproses.")
    st.stop()

try:
    accounts, invalid = prepare_accounts(uploaded)
except (ValueError, FileNotFoundError) as exc:
    st.error(f"File tidak bisa diproses. {exc}")
    st.stop()

if not invalid.empty:
    st.warning(f"{len(invalid)} baris tidak valid.")
    st.dataframe(invalid, hide_index=True, use_container_width=True)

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
        st.dataframe(insufficient.assign(risk_level=INSUFFICIENT), hide_index=True, use_container_width=True)
    st.stop()

st.session_state["scored_batch"] = result

c_tot, c_hi, c_rev = st.columns(3, gap="small")
c_tot.metric("Total Akun Valid", f"{len(result):,}")
c_hi.metric("Risiko Tinggi", f"{int(result['risk_level'].eq('Tinggi').sum()):,}")
c_rev.metric("Review Manual", f"{int(result['risk_level'].eq('Review manual').sum()):,}")

with st.container(border=True):
    st.markdown(
        '<div class="bs-inline-header"><span>Audit Results Table</span>'
        f'<span class="bs-badge bs-badge-success">{len(result):,} rows</span></div>',
        unsafe_allow_html=True,
    )
    levels = sorted(result["risk_level"].dropna().unique())
    chosen = st.multiselect("Filter level risiko", levels, default=levels)
    st.dataframe(result[result["risk_level"].isin(chosen)], hide_index=True, use_container_width=True)

    st.download_button(
        "Unduh semua hasil (CSV)",
        result.to_csv(index=False).encode("utf-8"),
        file_name="gamblerisk_results.csv",
        mime="text/csv",
        type="primary",
    )
