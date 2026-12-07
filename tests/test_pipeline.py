import time

import numpy as np
import pandas as pd
import pytest
import sklearn
from sklearn.ensemble import IsolationForest
from sklearn.mixture import GaussianMixture

from src.inference import (
    ANOMALY_RECOMMENDATION,
    ANOMALY_RISK_LEVEL,
    BORDERLINE_THRESHOLD,
    DISCLAIMER_TEXT,
    build_segment_map,
    load_artifacts,
    predict,
    predict_single,
)
from src.preprocessing import (
    FEATURE_COLS,
    INSUFFICIENT_DATA_STATUS,
    MIN_BETS,
    aggregate_raw_bets,
    detect_csv_format,
    log_transform,
    transform_features,
    validate_aggregated,
)

REF_DATA_PATH = "data/reference_profiles.csv"
SAMPLE_DATA_PATH = "data/sample_test.csv"
SAMPLE_RAW_PATH = "data/sample_raw_bets.csv"


@pytest.fixture(scope="module")
def artifacts():
    return load_artifacts()


@pytest.fixture(scope="module")
def ref_df():
    return pd.read_csv(REF_DATA_PATH)


@pytest.fixture(scope="module")
def sample_df():
    return pd.read_csv(SAMPLE_DATA_PATH)


# ---------------------------------------------------------------------------
# 1. Model Consistency & Artifact Integrity Tests
# ---------------------------------------------------------------------------


def test_artifacts_and_sklearn_version(artifacts):
    """Required artifacts load cleanly and sklearn version matches metadata."""
    for key in ("scaler", "kmeans", "segment_map", "reference_stats"):
        assert artifacts[key] is not None
    assert artifacts["reference_stats"]["sklearn_version"] == sklearn.__version__
    assert artifacts["reference_stats"]["n_profiles"] == 1111


def test_labels_match_training_notebook(artifacts, ref_df):
    """Pipeline labels for the 1,111 reference profiles must match the notebook 100%."""
    scaler = artifacts["scaler"]
    kmeans = artifacts["kmeans"]
    segment_map = artifacts["segment_map"]

    # Ground-truth notebook transformation & clustering
    X_expected = ref_df[FEATURE_COLS].astype(float).copy()
    for col in ("total_bets", "avg_bet", "avg_cashout"):
        X_expected[col] = np.log1p(X_expected[col])
    expected_clusters = kmeans.predict(scaler.transform(X_expected))
    expected_segments = [segment_map[str(int(c))]["segment"] for c in expected_clusters]
    expected_risks = [segment_map[str(int(c))]["risk_level"] for c in expected_clusters]

    # Run application pipeline
    pred_df = predict(ref_df, artifacts=artifacts)

    assert len(pred_df) == 1111
    assert pred_df["cluster_id"].tolist() == expected_clusters.tolist()
    assert pred_df["segment"].tolist() == expected_segments
    assert pred_df["risk_level"].tolist() == expected_risks
    assert pred_df["recommendation"].str.len().gt(0).all()


def test_segment_map_matches_centroid_rules(artifacts):
    """segment_map.json must match deterministic centroid rules and expected risk mapping."""
    seg_map = artifacts["segment_map"]
    assert len(seg_map) == 5

    # Re-deriving segment map from loaded models must match saved JSON
    derived = build_segment_map(artifacts["kmeans"], artifacts["scaler"])
    assert derived == seg_map

    by_name = {v["segment"]: v for v in seg_map.values()}
    expected_risk_by_segment = {
        "Target Rendah, Win Rate Tinggi": "Rendah",
        "Frekuensi Tinggi, Target Rendah": "Perlu Dipantau",
        "Taruhan Nominal Tinggi": "Perlu Dipantau",
        "Target Menengah": "Tinggi",
        "Target Cashout Tinggi": "Tinggi",
    }
    assert set(by_name.keys()) == set(expected_risk_by_segment.keys())
    for seg_name, expected_risk in expected_risk_by_segment.items():
        assert by_name[seg_name]["risk_level"] == expected_risk

    # Centroid ordering invariants from development-plan.md Section 2.1 & 3
    max_avg_bet_seg = max(by_name, key=lambda s: by_name[s]["centroid"]["avg_bet"])
    assert max_avg_bet_seg == "Taruhan Nominal Tinggi"

    max_cashout_seg = max(by_name, key=lambda s: by_name[s]["centroid"]["avg_cashout"])
    assert max_cashout_seg == "Target Cashout Tinggi"

    assert (
        by_name["Target Menengah"]["centroid"]["avg_cashout"]
        > by_name["Target Rendah, Win Rate Tinggi"]["centroid"]["avg_cashout"]
    )
    assert (
        by_name["Target Rendah, Win Rate Tinggi"]["centroid"]["win_rate"]
        > by_name["Target Cashout Tinggi"]["centroid"]["win_rate"]
    )


# ---------------------------------------------------------------------------
# 2. Preprocessing & Aggregation Unit Tests
# ---------------------------------------------------------------------------


def test_log_transform_exact():
    """log1p applies only to total_bets, avg_bet, avg_cashout; win_rate stays unchanged."""
    df = pd.DataFrame(
        [{"total_bets": 20, "avg_bet": 100.0, "win_rate": 0.65, "avg_cashout": 1.5}]
    )
    transformed = log_transform(df)
    assert np.isclose(transformed.loc[0, "total_bets"], np.log1p(20))
    assert np.isclose(transformed.loc[0, "avg_bet"], np.log1p(100.0))
    assert np.isclose(transformed.loc[0, "win_rate"], 0.65)
    assert np.isclose(transformed.loc[0, "avg_cashout"], np.log1p(1.5))


def test_aggregate_raw_bets_and_never_won():
    """Raw bet aggregation must compute metrics accurately and set avg_cashout=1.0 when never won."""
    raw = pd.DataFrame(
        [
            {"account_id": "WIN_ACC", "bet": 100, "cashed_out": 2.0},
            {"account_id": "WIN_ACC", "bet": 50, "cashed_out": np.nan},
            {"account_id": "WIN_ACC", "bet": 50, "cashed_out": 3.0},
            {"account_id": "LOSE_ACC", "bet": 20, "cashed_out": np.nan},
            {"account_id": "LOSE_ACC", "bet": 40, "cashed_out": ""},
        ]
    )
    agg, invalid = aggregate_raw_bets(raw)
    assert invalid.empty
    assert len(agg) == 2

    win_row = agg.loc[agg["account_id"] == "WIN_ACC"].iloc[0]
    assert win_row["total_bets"] == 3
    assert np.isclose(win_row["avg_bet"], 200.0 / 3.0)
    assert np.isclose(win_row["win_rate"], 2.0 / 3.0)
    assert np.isclose(win_row["avg_cashout"], 2.5)
    # Profit: (100*(2-1)) + (-50) + (50*(3-1)) = 100 - 50 + 100 = 150
    assert np.isclose(win_row["total_profit"], 150.0)

    lose_row = agg.loc[agg["account_id"] == "LOSE_ACC"].iloc[0]
    assert lose_row["total_bets"] == 2
    assert np.isclose(lose_row["avg_bet"], 30.0)
    assert np.isclose(lose_row["win_rate"], 0.0)
    assert np.isclose(lose_row["avg_cashout"], 1.0)
    assert np.isclose(lose_row["total_profit"], -60.0)


def test_sample_raw_bets_csv_end_to_end(artifacts):
    """data/sample_raw_bets.csv must aggregate and score cleanly, marking <10 bets as insufficient."""
    raw_df = pd.read_csv(SAMPLE_RAW_PATH)
    assert detect_csv_format(raw_df) == "raw"

    agg_df, invalid_df = aggregate_raw_bets(raw_df)
    assert invalid_df.empty
    assert len(agg_df) == 3

    scored = predict(agg_df, artifacts=artifacts)
    acc3 = scored.loc[scored["account_id"] == "ACC_RAW_03"].iloc[0]
    assert acc3["total_bets"] < MIN_BETS
    assert acc3["segment"] == INSUFFICIENT_DATA_STATUS
    assert acc3["risk_level"] == INSUFFICIENT_DATA_STATUS

    for acc_id in ("ACC_RAW_01", "ACC_RAW_02"):
        row = scored.loc[scored["account_id"] == acc_id].iloc[0]
        assert row["total_bets"] >= MIN_BETS
        assert row["segment"] != INSUFFICIENT_DATA_STATUS


# ---------------------------------------------------------------------------
# 3. Input Validation Edge Cases
# ---------------------------------------------------------------------------


def test_validation_empty_and_missing_columns():
    """Empty CSV or missing required columns must raise clear ValueError."""
    with pytest.raises(ValueError, match="kosong"):
        validate_aggregated(pd.DataFrame())

    with pytest.raises(ValueError, match="Kolom wajib"):
        validate_aggregated(pd.DataFrame([{"account_id": "A1", "total_bets": 20}]))

    with pytest.raises(ValueError, match="tidak dikenali"):
        detect_csv_format(pd.DataFrame([{"foo": 1, "bar": 2}]))


def test_validation_separates_invalid_rows_without_crashing():
    """Invalid rows (negative, win_rate > 1, non-numeric, empty id) are separated with reasons."""
    dirty = pd.DataFrame(
        [
            {"account_id": "OK_1", "total_bets": 25, "avg_bet": 50.0, "win_rate": 0.7, "avg_cashout": 1.3},
            {"account_id": "", "total_bets": 20, "avg_bet": 50.0, "win_rate": 0.5, "avg_cashout": 1.5},
            {"account_id": "BAD_WR", "total_bets": 20, "avg_bet": 50.0, "win_rate": 1.5, "avg_cashout": 1.5},
            {"account_id": "BAD_NEG", "total_bets": -5, "avg_bet": 50.0, "win_rate": 0.5, "avg_cashout": 1.5},
            {"account_id": "BAD_TXT", "total_bets": 20, "avg_bet": "abc", "win_rate": 0.5, "avg_cashout": 1.5},
        ]
    )
    valid, invalid = validate_aggregated(dirty)
    assert len(valid) == 1
    assert valid.loc[0, "account_id"] == "OK_1"
    assert len(invalid) == 4
    assert "error_reason" in invalid.columns
    assert invalid["error_reason"].str.len().gt(0).all()


# ---------------------------------------------------------------------------
# 4. Demo Scenarios, Extrapolation, GMM & Isolation Forest Integration
# ---------------------------------------------------------------------------


def test_sample_test_scenarios_and_extrapolation(artifacts, sample_df):
    """sample_test.csv must cover all risk levels, insufficient data, and extrapolation warnings."""
    assert detect_csv_format(sample_df) == "aggregated"
    valid_df, invalid_df = validate_aggregated(sample_df)
    assert invalid_df.empty

    scored = predict(valid_df, artifacts=artifacts)
    assert len(scored) == len(sample_df)

    risk_levels = set(scored["risk_level"].unique())
    assert {"Rendah", "Perlu Dipantau", "Tinggi", INSUFFICIENT_DATA_STATUS}.issubset(risk_levels)

    # Extreme outlier ACC_SMP_012 must trigger extrapolation warning without blocking prediction
    outlier = scored.loc[scored["account_id"] == "ACC_SMP_012"].iloc[0]
    assert bool(outlier["is_extrapolated"]) is True
    assert len(outlier["extrapolation_warning"]) > 0
    assert outlier["segment"] != INSUFFICIENT_DATA_STATUS

    # Insufficient data accounts (<10 bets) must remain in output
    insuff = scored.loc[scored["account_id"].isin(["ACC_SMP_014", "ACC_SMP_015"])]
    assert len(insuff) == 2
    assert (insuff["risk_level"] == INSUFFICIENT_DATA_STATUS).all()


def test_predict_single(artifacts):
    """Single profile helper returns full dict with disclaimer."""
    res = predict_single(
        total_bets=20,
        avg_bet=45.0,
        win_rate=0.80,
        avg_cashout=1.20,
        artifacts=artifacts,
    )
    assert res["segment"] == "Target Rendah, Win Rate Tinggi"
    assert res["risk_level"] == "Rendah"
    assert res["disclaimer"] == DISCLAIMER_TEXT
    assert len(res["recommendation"]) > 0


def test_gmm_and_isolation_forest_integration(artifacts, ref_df, sample_df):
    """Pipeline integrates GMM confidence/borderline and Isolation Forest manual review flags."""
    X_ref = transform_features(ref_df, artifacts["scaler"])

    gmm = GaussianMixture(
        n_components=5,
        means_init=artifacts["kmeans"].cluster_centers_,
        random_state=42,
    ).fit(X_ref)
    iforest = IsolationForest(contamination=0.04, random_state=42).fit(X_ref)

    enriched_artifacts = {
        **artifacts,
        "gmm": gmm,
        "isolation_forest": iforest,
    }

    valid_df, _ = validate_aggregated(sample_df)
    scored = predict(valid_df, artifacts=enriched_artifacts)

    eligible = scored.loc[scored["total_bets"] >= MIN_BETS]
    assert eligible["confidence"].notna().all()
    assert ((eligible["confidence"] >= 0.0) & (eligible["confidence"] <= 1.0)).all()
    assert (eligible["is_borderline"] == (eligible["confidence"] < BORDERLINE_THRESHOLD)).all()

    # Extreme outlier ACC_SMP_012 must be flagged by Isolation Forest and never dropped
    outlier = scored.loc[scored["account_id"] == "ACC_SMP_012"].iloc[0]
    assert bool(outlier["is_anomaly"]) is True
    assert outlier["risk_level"] == ANOMALY_RISK_LEVEL
    assert outlier["recommendation"] == ANOMALY_RECOMMENDATION
    assert outlier["segment"] != INSUFFICIENT_DATA_STATUS


# ---------------------------------------------------------------------------
# 5. Performance Test (PRD NFR-01)
# ---------------------------------------------------------------------------


def test_performance_nfr01(artifacts, ref_df):
    """Single prediction < 1s and 10,000-row batch prediction < 10s."""
    t0 = time.perf_counter()
    predict_single(25, 50.0, 0.75, 1.25, artifacts=artifacts)
    single_elapsed = time.perf_counter() - t0
    assert single_elapsed < 1.0, f"Single prediction too slow: {single_elapsed:.3f}s"

    # Tile reference profiles to 10,000 rows
    reps = int(np.ceil(10_000 / len(ref_df)))
    batch_10k = pd.concat([ref_df] * reps, ignore_index=True).iloc[:10_000].copy()
    batch_10k["account_id"] = [f"PERF_{i:05d}" for i in range(len(batch_10k))]

    t1 = time.perf_counter()
    valid_10k, invalid_10k = validate_aggregated(batch_10k)
    scored_10k = predict(valid_10k, artifacts=artifacts)
    batch_elapsed = time.perf_counter() - t1

    assert invalid_10k.empty
    assert len(scored_10k) == 10_000
    assert batch_elapsed < 10.0, f"10k batch prediction too slow: {batch_elapsed:.3f}s"
