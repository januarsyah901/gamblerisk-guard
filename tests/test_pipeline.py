import json
import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler

from src import inference
from src.preprocessing import AGGREGATED_REQUIRED_COLS, FEATURE_COLS, PREDICTION_COLS, prepare

ROOT = Path(__file__).resolve().parents[1]


def test_validate_profiles():
    df = pd.read_csv(ROOT / "data/sample_test.csv")
    accounts, invalid = prepare(df)
    assert invalid.empty and accounts.columns.tolist() == df.columns.tolist()
    assert len(accounts) == len(df)
    bad = df.iloc[:5].copy().astype(object)
    for pos, (col, value) in enumerate([
        ("total_bets", 10.5), ("avg_bet", -2), ("win_rate", 1.1),
        ("avg_cashout", "inf"), ("total_profit", "bad"),
    ]):
        bad.iloc[pos, bad.columns.get_loc(col)] = value
    accounts, invalid = prepare(bad)
    assert accounts.empty
    pd.testing.assert_frame_equal(invalid[bad.columns], bad)
    for reason, field in zip(invalid.alasan, [*FEATURE_COLS, "total_profit"]):
        assert field in reason


def test_raw_aggregation_and_invalid_rows():
    raw = pd.DataFrame({
        "account_id": ["z", "a", "z", "a", "z", "z", " ", "z"],
        "bet": [2, 12, 4, 8, 6, "bad", 1, 13],
        "cashed_out": [2, None, 4, " ", None, None, None, "NaN"],
    })
    accounts, invalid = prepare(raw)
    assert invalid.index.tolist() == [5, 6, 7]
    assert accounts.account_id.tolist() == ["z", "a"]
    np.testing.assert_allclose(accounts[FEATURE_COLS].to_numpy(dtype=float),
                               [[3, 4, 2/3, 3], [2, 10, 0, 1]])
    assert prepare(raw.iloc[5:])[0].empty


@pytest.mark.parametrize("df", [pd.DataFrame(), pd.DataFrame({"bet": [1]})])
def test_unusable_schema(df):
    with pytest.raises(ValueError):
        prepare(df)


def test_missing_assets_and_short_profiles(monkeypatch, tmp_path):
    monkeypatch.setattr(inference, "MODELS_DIR", tmp_path)
    frame = pd.DataFrame([["x", 9, 2, 0, 1]], columns=AGGREGATED_REQUIRED_COLS)
    row = inference.predict(frame).iloc[0]
    assert row.risk_level == "Data belum cukup" and pd.isna(row.confidence)
    with pytest.raises(ValueError, match="segment_map.json"):
        inference.predict(frame.assign(total_bets=10))
    with pytest.raises(ValueError, match="reference_stats.json"):
        inference.load_reference_stats()


def test_stats(monkeypatch, tmp_path):
    monkeypatch.setattr(inference, "MODELS_DIR", tmp_path)
    stats = {k: dict.fromkeys(FEATURE_COLS, v) for k, v in [("p1", 0), ("median", .5), ("p99", 1)]}
    path = tmp_path / "reference_stats.json"
    path.write_text(json.dumps(stats))
    assert inference.load_reference_stats() == stats
    stats["median"]["win_rate"] = 2
    path.write_text(json.dumps(stats))
    with pytest.raises(ValueError, match="win_rate"):
        inference.load_reference_stats()


def test_scoring_with_controlled_sklearn_exports(monkeypatch, tmp_path):
    monkeypatch.setattr(inference, "MODELS_DIR", tmp_path)
    # Small numerical fixture scoped to this test's temporary directory.
    x = np.arange(30)
    frame = pd.DataFrame(dict(total_bets=10+x, avg_bet=x*3, win_rate=(x % 5)/5, avg_cashout=1+x/10))
    logged = frame.astype(float)
    for col in ["total_bets", "avg_bet", "avg_cashout"]:
        logged[col] = np.log1p(frame[col])
    scaler = StandardScaler().fit(logged)
    scaled = scaler.transform(logged)
    km = KMeans(5, random_state=1, n_init=1).fit(scaled)
    gm = GaussianMixture(5, random_state=2).fit(scaled)
    forest = IsolationForest(n_estimators=12, contamination=.2, random_state=3).fit(scaled)
    mapping = dict(zip(map(str, range(5)), reversed(inference.SEGMENT_RISK)))
    (tmp_path / "segment_map.json").write_text(json.dumps(mapping))
    for name, model in [("scaler", scaler), ("kmeans", km), ("gmm", gm), ("isolation_forest", forest)]:
        joblib.dump(model, tmp_path / f"{name}.pkl")

    source = frame.assign(account_id=x, total_profit=-x)
    source = pd.concat([source.iloc[:1].assign(total_bets=9), source])
    scored = inference.predict(source)
    pd.testing.assert_frame_equal(source, scored[source.columns])
    assert scored.columns.tolist() == [*source.columns, *PREDICTION_COLS]
    assert scored.iloc[0].risk_level == "Data belum cukup"
    eligible = scored.iloc[1:]
    segments = [mapping[str(label)] for label in km.predict(scaled)]
    assert eligible.segment.tolist() == segments
    anomaly = forest.predict(scaled) == -1
    assert anomaly.any()
    assert eligible.risk_level.tolist() == [
        "Review manual" if flag else inference.SEGMENT_RISK[name] for name, flag in zip(segments, anomaly)
    ]
    np.testing.assert_array_equal(eligible.is_anomaly, anomaly)
    np.testing.assert_allclose(eligible.confidence, gm.predict_proba(scaled).max(axis=1))
    assert scored.recommendation.str.len().gt(0).all()
    monkeypatch.setattr(GaussianMixture, "predict_proba", lambda self, a: np.array([
        [.60, .4, 0, 0, 0], [.59, .41, 0, 0, 0]
    ]))
    assert inference.predict(source.iloc[1:3]).is_borderline.tolist() == [False, True]


def test_labels_match_training_notebook():
    """Set GAMBLERISK_UTS_REFERENCE to the genuine notebook's labeled profile CSV."""
    path = os.environ.get("GAMBLERISK_UTS_REFERENCE")
    if not path:
        pytest.skip("Awaiting genuine labeled UTS profiles and evaluated notebook artifacts")
    reference = pd.read_csv(path, dtype=str, keep_default_na=False)
    accounts, invalid = prepare(reference[AGGREGATED_REQUIRED_COLS])
    assert invalid.empty and len(accounts) == accounts.account_id.nunique() == 1111
    assert inference.predict(accounts).segment.tolist() == reference.segment.tolist()


def test_segment_medians_export(monkeypatch, tmp_path):
    monkeypatch.setattr(inference, "MODELS_DIR", tmp_path)
    stats = {key: dict.fromkeys(FEATURE_COLS, .5) for key in ("p1", "median", "p99")}
    medians = {name: dict.fromkeys(FEATURE_COLS, .75) for name in inference.SEGMENT_RISK}
    stats["segment_medians"] = medians
    path = tmp_path / "reference_stats.json"
    path.write_text(json.dumps(stats))
    assert inference.load_reference_stats() == stats
    profile = next(iter(medians.values()))
    for bad in [float("nan"), True, -1, 1.1, "0.2", None]:
        profile["win_rate"] = bad
        path.write_text(json.dumps(stats))
        with pytest.raises(inference.ArtifactError, match=r"segment_medians.*win_rate"):
            inference.load_reference_stats()
    del profile["win_rate"]
    path.write_text(json.dumps(stats))
    with pytest.raises(inference.ArtifactError, match="win_rate"):
        inference.load_reference_stats()
    medians.popitem()
    path.write_text(json.dumps(stats))
    with pytest.raises(inference.ArtifactError, match="lima nama segmen"):
        inference.load_reference_stats()


def test_counts_remain_exact_across_mixed_rows():
    literals = [
        "9.9999999999999999", "9007199254740993.0", " 9.00 ", "1.00e1",
        "120e-1", "18446744073709551615", "18446744073709551616",
        "1e999999999", "1e-999999999", float("inf"), True, 2**63,
        "9.007199254740993e15", "-1", "sNaN", float(2**63),
    ]
    frame = pd.DataFrame({"account_id": range(len(literals)), "total_bets": literals,
                          "avg_bet": 1, "win_rate": .5, "avg_cashout": 2})
    accounts, invalid = prepare(frame)
    assert accounts.total_bets.tolist() == [
        9007199254740993, 9, 10, 12, 2**64 - 1, 2**63, 9007199254740993, 2**63,
    ]
    assert str(accounts.total_bets.dtype) == "UInt64"
    assert invalid.index.tolist() == [0, 6, 7, 8, 9, 10, 13, 14]
    assert invalid.alasan.str.contains("total_bets harus bilangan bulat").all()
    short = accounts.loc[accounts.total_bets < 10]
    assert inference.predict(short).risk_level.to_dict() == {2: "Data belum cukup"}
