
"use client";

import { useEffect, useMemo, useState } from "react";
import axios from "axios";

import {
  AlertTriangle,
  CalendarDays,
  CheckCircle2,
  Loader2,
  TrendingUp,
  History,
  BarChart3,
} from "lucide-react";

import {
  generateForecast,
  runHistoricalBacktest,
} from "../services/forecastService";

import { getMarkets } from "../services/marketService";

import type {
  ForecastRequest,
  ForecastResult,
  BacktestResult,
} from "../types/forecast";

import type { Market } from "../types/market";

import { formatCurrency } from "../utils/formatCurrency";
import { formatDate } from "../utils/formatDate";

import {
  COMMODITIES,
  STATES,
  FORECAST_HORIZONS,
} from "../utils/constants";

interface ApiErrorResponse {
  detail?: string | { message?: string };
}

export default function ForecastPanel() {
  const [form, setForm] = useState<ForecastRequest>({
    state: "Andhra Pradesh",
    district: "",
    market: "",
    commodity: "Tomato",
    horizon: 7,
  });

  const [markets, setMarkets] = useState<Market[]>([]);
  const [loadingMarkets, setLoadingMarkets] = useState(false);
  const [marketError, setMarketError] = useState<string | null>(null);

  const [result, setResult] = useState<ForecastResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isConflict, setIsConflict] = useState(false);

  const [backtest, setBacktest] = useState<BacktestResult | null>(null);
  const [loadingBacktest, setLoadingBacktest] = useState(false);
  const [backtestError, setBacktestError] = useState<string | null>(null);

  // Load markets whenever state or commodity changes.
  useEffect(() => {
    let cancelled = false;

    const loadMarkets = async () => {
      setLoadingMarkets(true);
      setMarketError(null);
      setMarkets([]);

      try {
        const response = await getMarkets({
          state: form.state,
          commodity: form.commodity,
        });

        if (!cancelled) {
          setMarkets(response);
        }
      } catch (err: unknown) {
        console.error("Market loading error:", err);

        if (!cancelled) {
          setMarketError(
            "Unable to load markets. Please check the backend connection."
          );
        }
      } finally {
        if (!cancelled) {
          setLoadingMarkets(false);
        }
      }
    };

    loadMarkets();

    return () => {
      cancelled = true;
    };
  }, [form.state, form.commodity]);

  // Extract unique districts.
  const districts = useMemo(() => {
    return [...new Set(markets.map((item) => item.district))]
      .filter(Boolean)
      .sort((a, b) => a.localeCompare(b));
  }, [markets]);

  // Markets belonging to selected district.
  const availableMarkets = useMemo(() => {
    return markets
      .filter((item) => item.district === form.district)
      .sort((a, b) => a.market.localeCompare(b.market));
  }, [markets, form.district]);

  // Handle form changes.
  const handleChange = (
    event: React.ChangeEvent<HTMLSelectElement>
  ) => {
    const { name, value } = event.target;

    setForm((previous) => {
      if (name === "state" || name === "commodity") {
        return {
          ...previous,
          [name]: value,
          district: "",
          market: "",
        };
      }

      if (name === "district") {
        return {
          ...previous,
          district: value,
          market: "",
        };
      }

      return {
        ...previous,
        [name]: name === "horizon" ? Number(value) : value,
      };
    });

    setResult(null);
    setError(null);
    setIsConflict(false);
    setBacktest(null);
    setBacktestError(null);
  };

  // Common API error extraction.
  const getErrorMessage = (err: unknown, fallback: string) => {
    if (axios.isAxiosError<ApiErrorResponse>(err)) {
      const detail = err.response?.data?.detail;

      return (
        typeof detail === "string"
          ? detail
          : detail?.message
      ) || err.message || fallback;
    }

    return fallback;
  };

  // Generate current forecast.
  const handleGenerate = async (
    event: React.FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault();

    if (!form.district || !form.market) {
      setError("Please select a district and market.");
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);
    setIsConflict(false);

    try {
      const response = await generateForecast(form);
      setResult(response);
    } catch (err: unknown) {
      // Handle stale market data without producing a console Axios error.
      if (
        axios.isAxiosError(err) &&
        err.response?.status === 409
      ) {
        setIsConflict(true);
        setError(
          "Live forecast is currently unavailable because the latest market data is outdated. Please update the dataset before generating a new forecast."
        );
      } else {
        console.error("Forecast API error:", err);

        setError(
          getErrorMessage(err, "Unable to generate forecast.")
        );
      }
    } finally {
      setLoading(false);
    }
  };

  // Run historical walk-forward backtest.
  const handleBacktest = async () => {
    if (!form.district || !form.market) {
      setBacktestError("Please select a district and market.");
      return;
    }

    setLoadingBacktest(true);
    setBacktest(null);
    setBacktestError(null);

    try {
      const response = await runHistoricalBacktest({
        state: form.state,
        district: form.district,
        market: form.market,
        commodity: form.commodity,
        forecast_horizon: form.horizon,
        tolerance_days: 7,
      });

      setBacktest(response);
    } catch (err: unknown) {
      console.error("Historical backtest error:", err);

      setBacktestError(
        getErrorMessage(
          err,
          "Unable to run historical backtesting."
        )
      );
    } finally {
      setLoadingBacktest(false);
    }
  };

  return (
    <section className="forecast-panel">

      {/* HEADER */}
      <div className="forecast-panel-header">
        <div>
          <h2>AI Price Forecasting</h2>
          <p>
            Generate agricultural commodity price forecasts
            and evaluate historical prediction performance.
          </p>
        </div>

        <div className="forecast-icon">
          <TrendingUp size={24} />
        </div>
      </div>

      {/* FORECAST FORM */}
      <form
        className="forecast-form"
        onSubmit={handleGenerate}
      >
        <div className="forecast-form-grid">

          <div className="form-group">
            <label htmlFor="state">State</label>

            <select
              id="state"
              name="state"
              value={form.state}
              onChange={handleChange}
              required
            >
              {STATES.map((state) => (
                <option key={state} value={state}>
                  {state}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="district">District</label>

            <select
              id="district"
              name="district"
              value={form.district}
              onChange={handleChange}
              disabled={loadingMarkets || districts.length === 0}
              required
            >
              <option value="">
                {loadingMarkets
                  ? "Loading districts..."
                  : districts.length === 0
                    ? "No districts available"
                    : "Select district"}
              </option>

              {districts.map((district) => (
                <option key={district} value={district}>
                  {district}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="market">Market / Mandi</label>

            <select
              id="market"
              name="market"
              value={form.market}
              onChange={handleChange}
              disabled={
                !form.district ||
                loadingMarkets ||
                availableMarkets.length === 0
              }
              required
            >
              <option value="">
                {!form.district
                  ? "Select district first"
                  : loadingMarkets
                    ? "Loading markets..."
                    : availableMarkets.length === 0
                      ? "No markets available"
                      : "Select market"}
              </option>

              {availableMarkets.map((item) => (
                <option
                  key={`${item.district}-${item.market}`}
                  value={item.market}
                >
                  {item.market}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="commodity">Commodity</label>

            <select
              id="commodity"
              name="commodity"
              value={form.commodity}
              onChange={handleChange}
              required
            >
              {COMMODITIES.map((commodity) => (
                <option key={commodity} value={commodity}>
                  {commodity}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="horizon">Forecast Horizon</label>

            <select
              id="horizon"
              name="horizon"
              value={form.horizon}
              onChange={handleChange}
            >
              {FORECAST_HORIZONS.map((days) => (
                <option key={days} value={days}>
                  {days} Days
                </option>
              ))}
            </select>
          </div>

        </div>

        {/* MARKET ERROR */}
        {marketError && (
          <div className="forecast-message forecast-error" role="alert">
            <AlertTriangle size={20} />
            <div>
              <strong>Market Loading Failed</strong>
              <p>{marketError}</p>
            </div>
          </div>
        )}

        {!loadingMarkets && !marketError && markets.length === 0 && (
          <p className="forecast-message-note">
            No markets were found for this state and commodity.
            Try selecting another combination.
          </p>
        )}

        {/* ACTION BUTTONS */}
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: "12px",
            marginTop: "18px",
          }}
        >
          <button
            type="submit"
            className="forecast-submit-button"
            disabled={
              loading ||
              loadingBacktest ||
              loadingMarkets ||
              !form.district ||
              !form.market ||
              Boolean(marketError)
            }
          >
            {loading ? (
              <>
                <Loader2 size={17} className="spin" />
                Generating Forecast...
              </>
            ) : (
              <>
                <TrendingUp size={17} />
                Generate Forecast
              </>
            )}
          </button>

          <button
            type="button"
            className="forecast-submit-button"
            onClick={handleBacktest}
            disabled={
              loading ||
              loadingBacktest ||
              loadingMarkets ||
              !form.district ||
              !form.market ||
              Boolean(marketError)
            }
            style={{
              background: "#2563eb",
            }}
          >
            {loadingBacktest ? (
              <>
                <Loader2 size={17} className="spin" />
                Evaluating History...
              </>
            ) : (
              <>
                <History size={17} />
                Run Historical Backtest
              </>
            )}
          </button>
        </div>
      </form>

      {/* CURRENT FORECAST ERROR */}
      {error && (
        <div
          className={`forecast-message ${
            isConflict ? "forecast-warning" : "forecast-error"
          }`}
          role="alert"
          style={{ marginTop: "20px" }}
        >
          <AlertTriangle size={20} />

          <div>
            <strong>
              {isConflict
                ? "Market Data Outdated"
                : "Forecast Generation Failed"}
            </strong>

            <p>{error}</p>

            {isConflict && (
              <p className="forecast-message-note">
                The selected market data is older than the
                allowed freshness period. Historical backtesting
                is available separately. The freshness validation
                has not been disabled.
              </p>
            )}
          </div>
        </div>
      )}

      {/* CURRENT FORECAST RESULT */}
      {result && (
        <div className="forecast-result">

          <div className="forecast-result-header">
            <div>
              <CheckCircle2 size={21} />
              <h3>Forecast Generated Successfully</h3>
            </div>
          </div>

          <div className="forecast-result-grid">

            <div className="forecast-result-card">
              <span>Predicted Price</span>
              <strong>{formatCurrency(result.predicted_price)}</strong>
              <small>Per quintal</small>
            </div>

            <div className="forecast-result-card">
              <span>Commodity</span>
              <strong>{result.commodity}</strong>
              <small>{result.market}</small>
            </div>

            <div className="forecast-result-card">
              <span>Forecast Horizon</span>
              <strong>{result.forecast_horizon} Days</strong>
              <small>Prediction period</small>
            </div>

            <div className="forecast-result-card">
              <span>Target Date</span>
              <strong>{formatDate(result.target_date)}</strong>
              <small>
                <CalendarDays size={13} />
                Forecast target
              </small>
            </div>

          </div>

          <div className="forecast-result-details">
            <p>
              <strong>Location:</strong>{" "}
              {result.district}, {result.state}
            </p>

            <p>
              <strong>Forecast origin:</strong>{" "}
              {formatDate(result.forecast_origin_date)}
            </p>

            <p>
              <strong>Model:</strong> {result.model_name}
            </p>

            <p>
              <strong>Model version:</strong>{" "}
              {result.model_version || "N/A"}
            </p>
          </div>

          <p className="forecast-disclaimer">
            This persistence-baseline estimate assumes the price
            remains unchanged. It is not a guaranteed market price
            or financial recommendation.
          </p>
        </div>
      )}

      {/* HISTORICAL BACKTEST ERROR */}
      {backtestError && (
        <div
          className="forecast-message forecast-error"
          role="alert"
          style={{ marginTop: "24px" }}
        >
          <AlertTriangle size={20} />
          <div>
            <strong>Historical Backtesting Failed</strong>
            <p>{backtestError}</p>
          </div>
        </div>
      )}

      {/* HISTORICAL BACKTEST RESULTS */}
      {backtest && (
        <div
          className="forecast-result"
          style={{ marginTop: "28px" }}
        >
          <div className="forecast-result-header">
            <div>
              <BarChart3 size={22} />
              <h3>Historical Backtesting Results</h3>
            </div>
          </div>

          <p style={{ marginBottom: "18px" }}>
            <strong>
              {backtest.commodity} – {backtest.market}
            </strong>
            {" · "}
            {backtest.district}, {backtest.state}
          </p>

          {/* METRICS */}
          <div className="forecast-result-grid">

            <div className="forecast-result-card">
              <span>Mean Absolute Error</span>
              <strong>{formatCurrency(backtest.mae)}</strong>
              <small>MAE – lower is better</small>
            </div>

            <div className="forecast-result-card">
              <span>Root Mean Squared Error</span>
              <strong>{formatCurrency(backtest.rmse)}</strong>
              <small>RMSE – lower is better</small>
            </div>

            <div className="forecast-result-card">
              <span>Mean Absolute Percentage Error</span>
              <strong>
                {backtest.mape !== null
                  ? `${backtest.mape.toFixed(2)}%`
                  : "N/A"}
              </strong>
              <small>MAPE</small>
            </div>

            <div className="forecast-result-card">
              <span>Evaluated Predictions</span>
              <strong>{backtest.evaluated_forecasts}</strong>
              <small>
                From {backtest.total_observations} observations
              </small>
            </div>

          </div>

          {/* DETAILS */}
          <div className="forecast-result-details">
            <p>
              <strong>Model:</strong> {backtest.model_name}
            </p>

            <p>
              <strong>Evaluation:</strong> {backtest.evaluation_type}
            </p>

            <p>
              <strong>Requested horizon:</strong>{" "}
              {backtest.forecast_horizon} days
            </p>

            <p>
              <strong>Observation tolerance:</strong>{" "}
              {backtest.tolerance_days} days
            </p>

            <p>
              <strong>Evaluation period:</strong>{" "}
              {formatDate(backtest.evaluation_start)} –{" "}
              {formatDate(backtest.evaluation_end)}
            </p>
          </div>

          {/* PREDICTION TABLE */}
          <div style={{ marginTop: "26px" }}>
            <h3 style={{ marginBottom: "14px" }}>
              Prediction vs Actual Price
            </h3>

            <div
              style={{
                width: "100%",
                overflowX: "auto",
                border: "1px solid #e5e7eb",
                borderRadius: "10px",
              }}
            >
              <table
                style={{
                  width: "100%",
                  borderCollapse: "collapse",
                  minWidth: "850px",
                  textAlign: "left",
                }}
              >
                <thead>
                  <tr style={{ background: "#f3f4f6" }}>
                    {[
                      "Origin Date",
                      "Target Date",
                      "Actual Date",
                      "Effective Days",
                      "Predicted",
                      "Actual",
                      "Absolute Error",
                    ].map((heading) => (
                      <th
                        key={heading}
                        style={{
                          padding: "12px",
                          fontSize: "12px",
                          whiteSpace: "nowrap",
                          borderBottom: "1px solid #e5e7eb",
                        }}
                      >
                        {heading}
                      </th>
                    ))}
                  </tr>
                </thead>

                <tbody>
                  {backtest.predictions.map((item, index) => (
                    <tr
                      key={`${item.forecast_origin_date}-${index}`}
                      style={{
                        borderBottom: "1px solid #e5e7eb",
                      }}
                    >
                      <td style={{ padding: "11px", fontSize: "13px" }}>
                        {formatDate(item.forecast_origin_date)}
                      </td>

                      <td style={{ padding: "11px", fontSize: "13px" }}>
                        {formatDate(item.target_date)}
                      </td>

                      <td style={{ padding: "11px", fontSize: "13px" }}>
                        {formatDate(item.actual_observation_date)}
                      </td>

                      <td style={{ padding: "11px", fontSize: "13px" }}>
                        {item.effective_horizon_days}
                      </td>

                      <td style={{ padding: "11px", fontSize: "13px" }}>
                        {formatCurrency(item.predicted_price)}
                      </td>

                      <td style={{ padding: "11px", fontSize: "13px" }}>
                        {formatCurrency(item.actual_price)}
                      </td>

                      <td style={{ padding: "11px", fontSize: "13px" }}>
                        {formatCurrency(item.absolute_error)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* DISCLAIMER */}
          <div
            className="forecast-message forecast-warning"
            style={{ marginTop: "20px" }}
          >
            <History size={20} />

            <div>
              <strong>Historical Evaluation Only</strong>

              <p>
                These results evaluate a PersistenceBaseline using
                historical observations. The requested horizon may
                differ from the effective evaluation horizon because
                of the observation tolerance. These results are not
                live forecasts or guaranteed future prices.
              </p>
            </div>
          </div>

        </div>
      )}

    </section>
  );
}
