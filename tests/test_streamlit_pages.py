from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import inference, preprocessing

PAGES = Path(__file__).resolve().parents[1] / "pages"
SIMULATOR = PAGES / "1_Single_Profile_Simulator.py"
BATCH = PAGES / "2_Batch_CSV_Auditor.py"
DASHBOARD = PAGES / "3_Analytics_Dashboard.py"


@pytest.fixture
def model(monkeypatch):
    def predict(accounts):
        insufficient = accounts["total_bets"].lt(10)
        return accounts.assign(
            segment="Target Menengah",
            risk_level=insufficient.map({True: "Data belum cukup", False: "Review manual"}),
            confidence=0.55,
            is_borderline=~insufficient,
            is_anomaly=~insufficient,
            recommendation="Tinjau akun.",
        )

    stats = {
        "p1": dict(total_bets=10, avg_bet=10, win_rate=0.1, avg_cashout=1),
        "median": dict(total_bets=20, avg_bet=40, win_rate=0.5, avg_cashout=2),
        "p99": dict(total_bets=100, avg_bet=100, win_rate=0.9, avg_cashout=5),
    }
    monkeypatch.setattr(inference, "predict", predict, raising=False)
    monkeypatch.setattr(inference, "load_reference_stats", lambda: stats, raising=False)
    return predict


def test_simulator_warns_and_keeps_production_score_for_overlay(model):
    simulator = AppTest.from_file(str(SIMULATOR)).run()
    assert not simulator.exception
    assert simulator.number_input[0].value == 20
    simulator.number_input[0].set_value(101)
    simulator.button[0].click().run()

    assert not simulator.exception
    assert any("ekstrapolasi" in warning.value for warning in simulator.warning)
    assert simulator.session_state["scored_account"]["risk_level"] == "Review manual"
    assert simulator.metric[0].value == "55%"
    assert simulator.get("plotly_chart")


def test_simulator_clears_stale_result_if_model_is_unavailable(model, monkeypatch):
    def missing_artifact(_):
        raise FileNotFoundError("scaler.pkl belum tersedia")

    simulator = AppTest.from_file(str(SIMULATOR)).run()
    simulator.button[0].click().run()
    assert "scored_account" in simulator.session_state

    monkeypatch.setattr(inference, "predict", missing_artifact)
    simulator.button[0].click().run()

    assert not simulator.exception
    assert "scaler.pkl" in simulator.error[0].value
    assert "scored_account" not in simulator.session_state


def test_batch_keeps_invalid_rows_separate_and_dashboard_summarizes_only_scores(model, monkeypatch):
    csv = b"account_id,total_bets,avg_bet,win_rate,avg_cashout,total_profit\n007,20,50,.4,2,12\n002,3,45,.5,2,0\nbad,20,40,1.1,2,0"

    def prepare(uploaded):
        invalid = uploaded["account_id"].eq("bad")
        return uploaded.loc[~invalid], uploaded.loc[invalid].assign(alasan="win_rate di luar batas")

    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: BytesIO(csv))
    monkeypatch.setattr(preprocessing, "prepare", prepare, raising=False)

    batch = AppTest.from_file(str(BATCH)).run()
    assert not batch.exception
    assert batch.dataframe[0].value["alasan"].tolist() == ["win_rate di luar batas"]
    assert batch.get("download_button")
    scored = batch.session_state["scored_batch"]
    assert scored["account_id"].tolist() == ["007", "002"]
    assert scored["total_profit"].tolist() == [12, 0]
    assert scored["risk_level"].tolist() == ["Review manual", "Data belum cukup"]

    dashboard = AppTest.from_file(str(DASHBOARD))
    dashboard.session_state["scored_batch"] = scored
    dashboard.session_state["scored_account"] = model(pd.DataFrame([{
        "account_id": "Simulasi",
        "total_bets": 10,
        "avg_bet": 25,
        "win_rate": 0.5,
        "avg_cashout": 2,
    }])).iloc[0].to_dict()
    dashboard.run()

    assert not dashboard.exception
    assert dashboard.metric[0].value == "2"
    assert dashboard.metric[1].value == "1,250.00 bits"
    pca = next(chart for chart in dashboard.get("plotly_chart") if "Akun Overlay" in chart.proto.spec)
    assert all(account in pca.proto.spec for account in ("007", "Simulasi"))
    assert "ID: 002" not in pca.proto.spec

    dashboard.selectbox[0].select("Audit CSV").run()
    assert dashboard.metric[0].value == "1"
    assert dashboard.metric[1].value == "1,000.00 bits"


@pytest.mark.parametrize("csv", [b"", b"account_id,total_bets\n", b'account_id,total_bets\n"abc'])
def test_batch_rejects_empty_or_malformed_csv(csv, monkeypatch):
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: BytesIO(csv))
    batch = AppTest.from_file(str(BATCH)).run()

    assert not batch.exception
    assert "File tidak bisa diproses" in batch.error[0].value
    assert "scored_batch" not in batch.session_state
