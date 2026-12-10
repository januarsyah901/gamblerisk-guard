import math
import os

import numpy as np
import pandas as pd
import streamlit as st

from pages.shared.scoring import (
    DATA_DIR,
    DISCLAIMER,
    load_reference_stats,
    load_sample_csv_df,
    load_synthetic_reference,
    load_training_profiles,
    predicted_accounts,
    synthetic_radar,
)
from pages.shared.ui import bs_page_header, setup_shell
from src.visualization import (
    plot_pca_2d,
    plot_pca_3d,
    plot_radar_comparison,
    plot_risk_distribution,
    plot_segment_comparison,
    plot_segment_medians_summary,
    plot_turnover_by_risk,
)


@st.cache_data(show_spinner=False)
def _cached_training_medians_fig(medians: dict):
    profiles = pd.DataFrame.from_dict(medians, orient="index").rename_axis("segment").reset_index()
    return plot_segment_medians_summary(profiles)


@st.cache_data(show_spinner=False)
def _cached_pca_fig(ref_df: pd.DataFrame, overlay_df: pd.DataFrame, dim: str, color_by: str):
    plot_pca = plot_pca_2d if dim == "2D" else plot_pca_3d
    fig = plot_pca(ref_df, extra_df=overlay_df, color_by=color_by)
    if not overlay_df.empty:
        fig.data[-1].name = "Akun Overlay"
    return fig


@st.cache_data(show_spinner=False)
def _cached_segment_comparison_fig(ref_df: pd.DataFrame, metric: str):
    return plot_segment_comparison(ref_df, metric=metric)


@st.cache_data(show_spinner=False)
def _cached_segment_medians_fig(ref_df: pd.DataFrame):
    return plot_segment_medians_summary(ref_df)

st.set_page_config(
    page_title="Statistics | GambleRisk Guard",
    page_icon=":material/monitoring:",
    layout="wide",
    initial_sidebar_state="expanded",
)
setup_shell("analytics")
bs_page_header("Statistics", "Analytics Dashboard", DISCLAIMER)

sources = {}
if "scored_batch" in st.session_state:
    sources["Audit CSV"] = st.session_state["scored_batch"]
if "scored_account" in st.session_state:
    sources["Simulasi"] = pd.DataFrame([st.session_state["scored_account"]])

session_results = pd.concat(sources.values(), ignore_index=True) if sources else pd.DataFrame()
overlay = predicted_accounts(session_results) if sources else session_results

training_path = os.environ.get("GAMBLERISK_UTS_REFERENCE")
baseline = "data latih UTS" if training_path else "sintetis"

tab_results, tab_training, tab_pca, tab_segments, tab_radar = st.tabs(
    ["Prediksi sesi", "Median data latih", f"PCA {baseline}", f"Segmen {baseline}", f"Radar {baseline}"]
)

with tab_results:
    st.subheader("Distribusi Risiko dan Estimasi Perputaran Dana")
    if not sources:
        st.info("Jalankan simulasi atau audit CSV untuk melihat hasil prediksi sesi.")
    else:
        selected = session_results
        if len(sources) > 1:
            source = st.selectbox("Sumber prediksi", ["Semua hasil sesi", *sources])
            selected = sources.get(source, session_results)

        predicted = predicted_accounts(selected).copy()
        insufficient = len(selected) - len(predicted)
        if insufficient:
            st.caption(f"{insufficient} akun berstatus Data belum cukup dikeluarkan dari ringkasan prediksi.")

        if predicted.empty:
            st.info("Belum ada akun dengan prediksi risiko.")
        else:
            with np.errstate(over="ignore"):
                predicted["turnover"] = predicted["total_bets"].astype(float) * predicted["avg_bet"].astype(float)
                total_turnover = predicted["turnover"].sum()
            turnover_available = math.isfinite(total_turnover)
            count = len(predicted)
            high_risk_count = predicted["risk_level"].eq("Tinggi").sum()

            col_count, col_turnover, col_high_risk = st.columns(3, gap="small")
            col_count.metric("Akun diprediksi", f"{count:,}")
            turnover_text = f"{total_turnover:,.2f} bits" if turnover_available else "Tidak tersedia"
            col_turnover.metric("Estimasi perputaran dana", turnover_text)
            col_high_risk.metric("Risiko tinggi", f"{high_risk_count / count:.1%} ({high_risk_count} akun)")

            # Shuffled order: Summary Table Card ABOVE Charts, and Charts swapped
            with st.container(border=True):
                st.markdown(
                    '<div class="bs-inline-header"><span>Risk Tier Breakdown Table</span>'
                    f'<span class="bs-badge bs-badge-primary">{count:,} accounts</span></div>',
                    unsafe_allow_html=True,
                )
                grouped = predicted.groupby("risk_level", observed=True)
                summary = grouped.size().rename("Jumlah Akun").to_frame()
                summary["% Akun"] = (summary["Jumlah Akun"] / count * 100).round(1)
                if turnover_available:
                    volume = grouped["turnover"].sum()
                    summary["Estimasi Perputaran (bits)"] = volume
                    summary["% Volume"] = (volume / total_turnover * 100).round(1) if total_turnover else 0.0
                st.dataframe(
                    summary.rename_axis("Level Risiko").reset_index(),
                    hide_index=True,
                    use_container_width=True,
                )

            col_volume, col_risk = st.columns(2, gap="medium")
            with col_volume:
                with st.container(border=True):
                    st.markdown(
                        '<div class="bs-inline-header"><span>Estimated Turnover by Risk</span></div>',
                        unsafe_allow_html=True,
                    )
                    if turnover_available:
                        st.plotly_chart(plot_turnover_by_risk(predicted), use_container_width=True)
                    else:
                        st.info("Estimasi perputaran dana melebihi batas perhitungan.")
            with col_risk:
                with st.container(border=True):
                    st.markdown(
                        '<div class="bs-inline-header"><span>Account Distribution</span></div>',
                        unsafe_allow_html=True,
                    )
                    chart_type = st.radio("Format distribusi akun", ["Donut", "Batang"], horizontal=True)
                    st.plotly_chart(plot_risk_distribution(predicted, as_donut=chart_type == "Donut"), use_container_width=True)

            with st.expander("High-Priority Accounts Queue & Quick Export", expanded=False):
                priority = predicted.loc[predicted["risk_level"].isin(["Tinggi", "Review manual"])].copy()
                if priority.empty:
                    st.info("Tidak ada akun berstatus Tinggi atau Review manual di sesi ini.")
                else:
                    show_cols = [c for c in ["account_id", "segment", "risk_level", "confidence", "total_bets", "avg_bet", "win_rate", "avg_cashout"] if c in priority.columns]
                    st.dataframe(priority[show_cols], hide_index=True, use_container_width=True)

with tab_training:
    try:
        training_stats = load_reference_stats()
    except (ValueError, FileNotFoundError) as exc:
        st.info(f"Statistik data latih belum tersedia. {exc}")
    else:
        medians = training_stats.get("segment_medians")
        if medians:
            with st.container(border=True):
                st.markdown(
                    '<div class="bs-inline-header"><span>Training Segment Medians</span>'
                    '<span class="bs-badge bs-badge-secondary">Reference</span></div>',
                    unsafe_allow_html=True,
                )
                st.plotly_chart(_cached_training_medians_fig(medians), key="training_medians", use_container_width=True)
        else:
            st.info("Median per segmen belum tersedia di reference_stats.json.")

try:
    reference = load_training_profiles(training_path) if training_path else load_synthetic_reference()
except (ValueError, OSError) as exc:
    for tab in (tab_pca, tab_segments, tab_radar):
        with tab:
            st.info(f"Profil referensi {baseline} belum tersedia. {exc}")
    st.stop()

segments = sorted(reference["segment"].unique())

with st.sidebar:
    st.header(f"Filter Referensi {baseline}")
    selected_segments = st.multiselect("Segmen perilaku", segments, default=segments)
    risks = sorted(reference["risk_level"].unique())
    selected_risks = st.multiselect("Level risiko referensi", risks, default=risks)

filtered_reference = reference.loc[
    reference["segment"].isin(selected_segments) & reference["risk_level"].isin(selected_risks)
]

with tab_pca:
    with st.container(border=True):
        st.markdown(
            f'<div class="bs-inline-header"><span>Proyeksi PCA ({baseline})</span>'
            f'<span class="bs-badge bs-badge-primary">Interactive</span></div>',
            unsafe_allow_html=True,
        )
        st.caption(
            f"Sumbu PCA dihitung dari profil referensi {baseline}. Penanda overlay menunjukkan akun "
            "hasil simulasi dan audit CSV yang memiliki prediksi, serta sampel sintetis jika dipilih."
        )
        col_dim, col_color = st.columns(2)
        dim = col_dim.radio("Dimensi proyeksi", ["2D", "3D"], horizontal=True)
        color = col_color.radio("Pewarnaan", ["Segmen perilaku", "Level risiko"], horizontal=True)
        color_by = "segment" if color == "Segmen perilaku" else "risk_level"

        if st.checkbox("Tampilkan sampel akun sintetis"):
            try:
                samples = load_sample_csv_df()
            except (ValueError, FileNotFoundError) as exc:
                st.warning(f"Sampel sintetis belum tersedia. {exc}")
            else:
                overlay = pd.concat([overlay, samples], ignore_index=True)

        components = 2 if dim == "2D" else 3
        if len(filtered_reference) < components:
            st.info(f"Pilih filter dengan minimal {components} profil referensi untuk proyeksi {dim}.")
        else:
            fig = _cached_pca_fig(filtered_reference, overlay, dim, color_by)
            st.plotly_chart(fig, use_container_width=True)

with tab_segments:
    with st.container(border=True):
        st.markdown(
            f'<div class="bs-inline-header"><span>Perbandingan Segmen Referensi ({baseline})</span></div>',
            unsafe_allow_html=True,
        )
        st.caption(f"Distribusi dan median dihitung dari profil {baseline} dalam segmen dan level risiko yang dipilih.")
        if filtered_reference.empty:
            st.info(f"Tidak ada profil {baseline} yang sesuai dengan filter.")
        else:
            metric = st.selectbox("Metrik perilaku", ["win_rate", "avg_cashout", "avg_bet", "total_bets"])
            st.plotly_chart(_cached_segment_comparison_fig(filtered_reference, metric), use_container_width=True)
            st.plotly_chart(_cached_segment_medians_fig(filtered_reference), use_container_width=True)

with tab_radar:
    st.subheader("Radar Pembanding Profil")
    st.caption(f"Median segmen dan median populasi dihitung dari seluruh profil referensi {baseline}.")
    # Shuffled columns: Radar chart on LEFT, Parameter Controls on RIGHT
    col_chart, col_input = st.columns([2, 1], gap="small")
    with col_input:
        with st.container(border=True):
            st.markdown('<div class="bs-inline-header"><span>Parameter Profil</span></div>', unsafe_allow_html=True)
            values = {
                "total_bets": st.number_input("Total taruhan", min_value=0, value=25),
                "avg_bet": st.number_input("Rata-rata taruhan (bits)", min_value=0.0, value=45.0),
                "win_rate": st.slider("Win rate", min_value=0.0, max_value=1.0, value=0.75, step=0.01),
                "avg_cashout": st.number_input("Rata-rata cashout (x)", min_value=0.0, value=1.25),
            }
            segment = st.selectbox("Segmen pembanding", segments)
    with col_chart:
        with st.container(border=True):
            st.markdown('<div class="bs-inline-header"><span>Radar Comparison</span></div>', unsafe_allow_html=True)
            radar = plot_radar_comparison if training_path else synthetic_radar
            st.plotly_chart(radar(values, reference, segment), use_container_width=True)
