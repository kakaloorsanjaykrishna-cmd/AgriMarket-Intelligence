
# AgriMarket Intelligence
## Machine Learning Experiment Results

### 1. Project Overview

AgriMarket Intelligence is an AI-powered agricultural commodity price forecasting and market decision-support system.

The system analyzes historical mandi prices across Andhra Pradesh, Telangana, Karnataka and Tamil Nadu.

### 2. Dataset

- Source: Hugging Face – Mandi India Daily Prices
- Period: 2001–2026
- Total records: 2,589,577
- States: 4
- Commodity groups: 5

Commodities:
- Tomato
- Onion
- Potato
- Paddy
- Groundnut

### 3. Data Engineering

Completed:
- Dataset inspection and profiling
- South Indian state extraction
- Commodity filtering
- Data validation
- Duplicate checks
- Missing-value analysis
- Outlier investigation
- Data cleaning
- Parquet-based storage

The original cleaned dataset was preserved during anomaly investigations.

### 4. Feature Engineering

Implemented:
- Calendar features
- Lag features: 1, 7, 14 and 30 observations
- Rolling mean and median
- Rolling standard deviation
- Previous observed price
- Price change
- Percentage price change
- Days since previous observation
- Cyclical calendar features

Rolling features use shifted historical observations to prevent current-target leakage.

### 5. Forecasting Experiments

Forecast horizons:
- 7 days
- 15 days
- 30 days

Models evaluated:
- XGBoost
- Prophet
- ARIMA
- Persistence baseline

#### Aligned test-set MAE comparison

| Horizon | XGBoost | Persistence |
|---|---:|---:|
| 7 days | ₹269.42 | ₹227.62 |
| 15 days | ₹338.65 | ₹293.42 |
| 30 days | ₹428.88 | ₹388.28 |

The persistence baseline performed better than XGBoost on overall MAE.

Prophet also underperformed the persistence baseline.

ARIMA produced numerically unstable predictions and was not selected.

### 6. Anomaly Detection

Implemented historical price anomaly investigation.

- Record-level spike detection
- Market-day aggregation
- Historical price ratio analysis
- Anomaly severity classification
- Treatment recommendations

Potential anomalies were flagged for investigation rather than automatically deleted.

### 7. Paddy Direction Classification

A separate experimental model predicts:

- Decrease
- Unchanged
- Increase

Test results from the original classifier:

| Metric | Result |
|---|---:|
| Accuracy | 77.92% |
| Balanced accuracy | 66.96% |
| Macro F1 | 0.6398 |
| Weighted F1 | 0.7754 |

Always-unchanged baseline accuracy: 66.28%.

The classifier performed better than the majority-class baseline, but increase-direction recall remained relatively low at 31%.

### 8. Feature Ablation Experiment

Two feature configurations were compared.

| Metric | All Features | Without Price Change |
|---|---:|---:|
| Accuracy | 77.59% | 75.37% |
| Balanced Accuracy | 66.75% | 63.98% |
| Macro F1 | 0.6341 | 0.6044 |

Price-change features contributed useful predictive information under the tested forecast-origin assumptions.

### 9. Current ML Limitations

- Significant train-test price distribution shift.
- Expansion of markets in the test period.
- Unseen market categories.
- Extreme historical price observations.
- Forecasting models do not consistently outperform persistence.
- Paddy direction classification has weak increase recall.

### 10. Final ML Decision

The ML experimentation phase is complete for the current project milestone.

No forecasting model is claimed as production-ready.

The persistence baseline will remain the benchmark until a predictive model demonstrates reliable improvement on chronological holdout data.

Future improvements:
- Model recalibration
- Market-specific forecasting
- Improved anomaly verification
- Additional temporal validation
- Monitoring of prediction performance

### 11. Conclusion

AgriMarket Intelligence combines agricultural price data engineering, machine learning experimentation, anomaly investigation and market analytics.

The project emphasizes honest model evaluation and practical market decision support rather than claiming unsupported forecasting accuracy.
