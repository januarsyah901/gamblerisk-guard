from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from pages.shared.scoring import load_training_profiles
from src import inference, preprocessing

PAGES = Path(__file__).resolve().parents[1] / "pages"
SIMULATOR = PAGES / "1_Single_Profile_Simulator.py"
BATCH = PAGES / "2_Batch_CSV_Auditor.py"
DASHBOARD = PAGES / "3_Analytics_Dashboard.py"
FEATURES = ["total_bets", "avg_bet", "win_rate", "avg_cashout"]


@pytest.fixture
def model(monkeypatch):
    def predict(accounts):
        insufficient = accounts["total_bets"].lt(10)
        return accounts.assign(
            segment="Target Menengah",
            risk_level=insufficient.map({True: "Data belum cukup", False: "Review manual"}),
            confidence=0.599,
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
    assert simulator.metric[0].value == "59.90%"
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
    csv = (
        b"account_id,total_bets,avg_bet,win_rate,avg_cashout,total_profit,reference\n"
        b"NA,20,50,.4,2,12,007\n002,3,45,.5,2,0,090\nbad,20,40,1.1,2,0,000"
    )

    def prepare(uploaded):
        invalid = uploaded["account_id"].eq("bad")
        valid = uploaded.loc[~invalid].copy()
        numeric = [col for col in [*FEATURES, "total_profit"] if col in valid.columns]
        valid[numeric] = valid[numeric].apply(pd.to_numeric)
        return valid, uploaded.loc[invalid].assign(alasan="win_rate di luar batas")

    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: BytesIO(csv))
    monkeypatch.setattr(preprocessing, "prepare", prepare, raising=False)

    batch = AppTest.from_file(str(BATCH)).run()
    assert not batch.exception
    assert batch.dataframe[0].value["alasan"].tolist() == ["win_rate di luar batas"]
    assert batch.get("download_button")
    scored = batch.session_state["scored_batch"]
    assert scored["account_id"].tolist() == ["NA", "002"]
    assert scored["reference"].tolist() == ["007", "090"]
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
    assert all(account in pca.proto.spec for account in ("ID: NA", "ID: Simulasi"))
    assert "ID: 002" not in pca.proto.spec

    dashboard.selectbox[0].select("Audit CSV").run()
    assert dashboard.metric[0].value == "1"
    assert dashboard.metric[1].value == "1,000.00 bits"


@pytest.mark.parametrize("csv", [
    b"",
    b"account_id,total_bets\n",
    b'account_id,total_bets\n"abc',
    b'account_id,bet,cashed_out\na,1,\n"unclosed',
    b"account_id,bet,bet,cashed_out\na,1,5000,",
])
def test_batch_rejects_empty_or_malformed_csv(csv, monkeypatch):
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: BytesIO(csv))

    def unexpected_prepare(_):
        pytest.fail("Malformed CSV reached preprocessing")

    monkeypatch.setattr(preprocessing, "prepare", unexpected_prepare, raising=False)
    batch = AppTest.from_file(str(BATCH)).run()

    assert not batch.exception
    assert "File tidak bisa diproses" in batch.error[0].value
    assert "scored_batch" not in batch.session_state


def test_batch_reports_wrong_width_rows_and_scores_surrounding_valid_bets(model, monkeypatch):
    csv = (
        b"account_id,bet,cashed_out\r\n"
        b"NA,1,\r\n"
        b"NA,9000\r\n"
        b'NA,5000,,"extra\r\nfield"\r\n'
        b"NA,3,1.5\r\n"
    )

    def prepare(uploaded):
        assert uploaded.to_dict("records") == [
            {"account_id": "NA", "bet": "1", "cashed_out": ""},
            {"account_id": "NA", "bet": "3", "cashed_out": "1.5"},
        ]
        accounts = pd.DataFrame([{
            "account_id": "NA",
            "total_bets": 2,
            "avg_bet": 2,
            "win_rate": 0.5,
            "avg_cashout": 1.5,
        }])
        return accounts, pd.DataFrame()

    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: BytesIO(csv))
    monkeypatch.setattr(preprocessing, "prepare", prepare, raising=False)
    batch = AppTest.from_file(str(BATCH)).run()

    assert not batch.exception
    assert not batch.error
    assert batch.dataframe[0].value.to_dict("records") == [
        {"Baris": 3, "Rekaman CSV": "NA,9000", "alasan": "Jumlah kolom 2, seharusnya 3."},
        {
            "Baris": 4,
            "Rekaman CSV": 'NA,5000,,"extra\r\nfield"',
            "alasan": "Jumlah kolom 4, seharusnya 3.",
        },
    ]
    scored = batch.session_state["scored_batch"]
    assert scored[["account_id", "total_bets", "risk_level"]].values.tolist() == [
        ["NA", 2, "Data belum cukup"]
    ]
    assert batch.get("download_button")


def test_batch_reports_wrong_width_when_no_valid_records_remain(monkeypatch):
    csv = b"account_id,bet,cashed_out\na,1"
    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: BytesIO(csv))

    def unexpected_prepare(_):
        pytest.fail("A truncated row reached preprocessing")

    monkeypatch.setattr(preprocessing, "prepare", unexpected_prepare, raising=False)
    batch = AppTest.from_file(str(BATCH)).run()

    assert not batch.exception
    assert batch.dataframe[0].value["Rekaman CSV"].tolist() == ["a,1"]
    assert "Tidak ada baris valid" in batch.error[0].value
    assert "scored_batch" not in batch.session_state


def test_raw_csv_distinguishes_empty_cashout_from_literal_nan(monkeypatch):
    csv = b"\xef\xbb\xbfaccount_id,bet,cashed_out\r\nNA,1,\r\nNA,2,NaN"

    def prepare(uploaded):
        assert uploaded.to_dict("records") == [
            {"account_id": "NA", "bet": "1", "cashed_out": ""},
            {"account_id": "NA", "bet": "2", "cashed_out": "NaN"},
        ]
        return pd.DataFrame(), uploaded.iloc[[1]].assign(alasan="cashed_out harus berupa angka hingga")

    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: BytesIO(csv))
    monkeypatch.setattr(preprocessing, "prepare", prepare, raising=False)
    batch = AppTest.from_file(str(BATCH)).run()

    assert not batch.exception
    assert batch.dataframe[0].value["cashed_out"].tolist() == ["NaN"]


def test_missing_artifacts_still_displays_insufficient_accounts(model, monkeypatch):
    csv = (
        b"account_id,total_bets,avg_bet,win_rate,avg_cashout\n"
        b"eligible,20,50,.4,2\ninsufficient,3,45,.5,2"
    )

    def prepare(uploaded):
        uploaded[FEATURES] = uploaded[FEATURES].apply(pd.to_numeric)
        return uploaded, pd.DataFrame()

    def missing_artifact(_):
        raise FileNotFoundError("scaler.pkl belum tersedia")

    monkeypatch.setattr(st, "file_uploader", lambda *args, **kwargs: BytesIO(csv))
    monkeypatch.setattr(preprocessing, "prepare", prepare, raising=False)
    monkeypatch.setattr(inference, "predict", missing_artifact)
    batch = AppTest.from_file(str(BATCH)).run()

    assert not batch.exception
    assert "scaler.pkl" in batch.error[0].value
    assert batch.dataframe[0].value[["account_id", "risk_level"]].values.tolist() == [
        ["insufficient", "Data belum cukup"]
    ]
    assert "scored_batch" not in batch.session_state
    assert not batch.get("download_button")


def test_simulator_restores_submitted_inputs_after_navigation(model):
    app = AppTest.from_file(str(PAGES.parent / "app.py")).run()
    app.switch_page("pages/1_Single_Profile_Simulator.py").run()
    app.number_input(key="profile_total_bets").set_value(101)
    app.number_input(key="profile_avg_bet").set_value(52)
    app.button[0].click().run()

    app.switch_page("pages/3_Analytics_Dashboard.py").run()
    app.switch_page("pages/1_Single_Profile_Simulator.py").run()

    assert not app.exception
    assert app.number_input(key="profile_total_bets").value == 101
    assert app.number_input(key="profile_avg_bet").value == 52
    assert app.metric[0].value == "59.90%"


def test_simulator_rejects_fractional_bet_count(model, monkeypatch):
    def unexpected_predict(_):
        pytest.fail("Fractional bet count reached inference")

    monkeypatch.setattr(inference, "predict", unexpected_predict)
    simulator = AppTest.from_file(str(SIMULATOR)).run()
    simulator.number_input(key="profile_total_bets").set_value(20.5)
    simulator.button[0].click().run()

    assert not simulator.exception
    assert "bilangan bulat" in simulator.error[0].value
    assert "scored_account" not in simulator.session_state


def test_simulator_displays_near_cutoff_confidence_below_cutoff(model, monkeypatch):
    monkeypatch.setattr(inference, "predict", lambda accounts: model(accounts).assign(confidence=0.59999))
    simulator = AppTest.from_file(str(SIMULATOR)).run()
    simulator.button[0].click().run()

    assert not simulator.exception
    assert simulator.metric[0].value == "59.99%"


def test_dashboard_turnover_does_not_overflow_int64(model):
    dashboard = AppTest.from_file(str(DASHBOARD))
    dashboard.session_state["scored_batch"] = model(pd.DataFrame([{
        "account_id": "large",
        "total_bets": 4_000_000_000,
        "avg_bet": 4_000_000_000,
        "win_rate": 0.5,
        "avg_cashout": 2,
    }]))
    dashboard.run()

    assert not dashboard.exception
    assert dashboard.metric[1].value == "16,000,000,000,000,000,000.00 bits"
    assert dashboard.dataframe[0].value["Estimasi Perputaran (bits)"].tolist() == [16e18]


@pytest.mark.parametrize(("stake", "turnover_available"), [(5e306, True), (9e306, False), (1e308, False)])
def test_dashboard_turnover_handles_float_range_limits(model, stake, turnover_available):
    dashboard = AppTest.from_file(str(DASHBOARD))
    dashboard.session_state["scored_batch"] = model(pd.DataFrame({
        "account_id": ["a", "b"],
        "total_bets": [10, 10],
        "avg_bet": [stake, stake],
        "win_rate": [0.5, 0.5],
        "avg_cashout": [2, 2],
    }))
    dashboard.run()

    assert not dashboard.exception
    assert dashboard.metric[0].value == "2"
    summary = dashboard.dataframe[0].value
    if turnover_available:
        assert summary["% Volume"].tolist() == [100.0]
    else:
        assert dashboard.metric[1].value == "Tidak tersedia"
        assert "% Volume" not in summary
        assert "Estimasi Perputaran (bits)" not in summary


def test_pages_use_exported_training_medians(model, monkeypatch):
    stats = inference.load_reference_stats()
    stats["segment_medians"] = {name: dict(stats["median"]) for name in inference.SEGMENT_RISK}
    stats["segment_medians"]["Target Menengah"]["avg_bet"] = 73.25
    monkeypatch.setattr(inference, "load_reference_stats", lambda: stats)

    simulator = AppTest.from_file(str(SIMULATOR)).run()
    simulator.button[0].click().run()
    assert not simulator.exception
    assert any("median segmen dan populasi data latih" in item.value for item in simulator.caption)
    assert len(simulator.get("plotly_chart")) == 1

    dashboard = AppTest.from_file(str(DASHBOARD)).run()
    assert not dashboard.exception
    training_tab = next(tab for tab in dashboard.tabs if tab.label == "Median data latih")
    assert len(training_tab.get("plotly_chart")) == 1


@pytest.fixture
def training_reference():
    return pd.DataFrame({
        "account_id": [f"UTS-{i:04}" for i in range(1111)],
        "total_bets": range(10, 1121),
        "avg_bet": [i % 11 for i in range(1111)],
        "avg_cashout": 1,
        "win_rate": 0.5,
        "segment": "Target Menengah",
    })


@pytest.mark.parametrize("has_risk_column", [False, True])
def test_training_profiles_derives_missing_risk_and_preserves_valid_labels(tmp_path, training_reference, has_risk_column):
    path = tmp_path / "training.csv"
    training_reference.loc[0, "segment"] = "Target Rendah, Win Rate Tinggi"
    if has_risk_column:
        training_reference["risk_level"] = "Tinggi"
        training_reference.loc[:2, "risk_level"] = ["Rendah", "Review manual", ""]
    training_reference.to_csv(path, index=False)

    result = load_training_profiles(path)

    assert len(result) == 1111
    assert result["risk_level"].head(4).tolist() == [
        "Rendah", "Review manual" if has_risk_column else "Tinggi", "Tinggi", "Tinggi"
    ]


@pytest.mark.parametrize(("risk", "message"), [
    ("Rendah", "bertentangan dengan risiko segmen"),
    ("Tidak dikenal", "Label risiko UTS tidak dikenal"),
])
def test_training_profiles_rejects_invalid_risk_labels(tmp_path, training_reference, risk, message):
    path = tmp_path / "training.csv"
    training_reference["risk_level"] = "Tinggi"
    training_reference.loc[1109, "risk_level"] = risk
    training_reference.to_csv(path, index=False)

    with pytest.raises(ValueError, match=message):
        load_training_profiles(path)


def test_dashboard_uses_configured_labeled_profile_source(tmp_path, monkeypatch, training_reference):
    path = tmp_path / "training.csv"
    training_reference.to_csv(path, index=False)
    monkeypatch.setenv("GAMBLERISK_UTS_REFERENCE", str(path))
    dashboard = AppTest.from_file(str(DASHBOARD)).run()
    assert not dashboard.exception
    tab = next(tab for tab in dashboard.tabs if tab.label == "PCA data latih UTS")
    assert "UTS-0000" in tab.get("plotly_chart")[0].proto.spec

    path.unlink()
    dashboard.run()
    assert not dashboard.exception
    assert any("Profil referensi data latih UTS belum tersedia" in item.value for item in dashboard.info)
