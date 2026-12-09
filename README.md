<p align="center">
  <img src="assets/banner.png" alt="GambleRisk Guard Banner" width="100%" />
</p>

<p align="center">
  <img src="assets/logo.png" alt="GambleRisk Guard Logo" width="84" />
</p>

# GambleRisk Guard

Behavioral risk profiling for online betting accounts. GambleRisk Guard segments accounts by how they bet (frequency, stake size, win rate, and cash-out target) and maps each segment to a risk level that an analyst can review.

> **Status:** live on Streamlit Community Cloud ([GambleRisk Guard Demo](https://januarsyah901-gamblerisk-guard-app-ch1qgp.streamlit.app), `scikit-learn==1.9.1`, verified 100% parity on 1,111 UTS profiles).

## What it does

- **Single Profile Simulator:** enter one account's betting metrics and get its behavioral segment, risk level, confidence score, and a comparison radar chart.
- **Batch CSV Auditor:** upload many accounts (aggregated metrics or raw bet logs), get a labeled table, and download the results as CSV.
- **Analytics Dashboard:** PCA scatter plots (2D/3D) with explained variance, risk distribution, and segment comparison.

Outputs are indications for human review, not diagnoses.

## How it works

```text
input → validation → log1p → StandardScaler → Isolation Forest (anomaly flag)
      → K-Means (k=5, segment) → risk level + recommendation
      → GMM predict_proba (confidence / borderline flag)
```

The model was trained on 1,111 player profiles (accounts with at least 10 bets) derived from 50,000 bets on the Bustabit crash game. Features: `total_bets`, `avg_bet`, `win_rate`, `avg_cashout`. Profit is deliberately excluded from the features and used only to interpret segments.

| Risk level | Segment |
|:---|:---|
| 🟢 Low | Low target, high win rate |
| 🟡 Monitor | High frequency, low target |
| 🟡 Monitor | High stake |
| 🔴 High | Medium target |
| 🔴 High | High cash-out target |
| ⚪ Review | Anomaly flagged by Isolation Forest |

Inputs outside the training range (P1–P99) trigger an extrapolation warning but still get a prediction. Accounts with fewer than 10 bets are reported as insufficient data.

## Getting started

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Run the tests:

```bash
pytest
```

## Project structure

```text
app.py            Streamlit entry point
pages/            App modules (simulator, batch auditor, dashboard)
src/              Preprocessing, inference, and visualization logic
models/           Trained artifacts and segment/reference metadata
notebooks/        Model training and benchmarking
data/             Reference profiles and demo data
tests/            Pipeline consistency and input validation tests
docs/             Product requirements (PRD.md) and development plan
```

## Limitations

- The model works in the behavioral feature space of the training data (stakes in bits, cash-out multipliers). Applying it to bank or e-wallet transactions requires retraining on that domain, not just renaming columns.
- Clusters are descriptive segments with weak-to-moderate separation (Silhouette ≈ 0.26). Relationships between behavior and losses are associations, not causal claims.

Set `GAMBLERISK_UTS_REFERENCE` to the genuine labeled UTS profile CSV to use it as the dashboard reference and enable the notebook parity test. The CSV requires 1,111 unique eligible accounts with `account_id`, `total_bets`, `avg_bet`, `win_rate`, `avg_cashout` and `segment`. An optional `risk_level` provides the reference risk label. Without a configured export, the dashboard labels the bundled reference profiles as synthetic.
