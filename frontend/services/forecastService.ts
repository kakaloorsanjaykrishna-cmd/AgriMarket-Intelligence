
import api from "./api";

import type {
  ForecastRequest,
  ForecastResult,
  BacktestRequest,
  BacktestResult,
} from "../types/forecast";

// --------------------------------------------------
// GENERATE CURRENT FORECAST
// --------------------------------------------------

export const generateForecast = async (
  payload: ForecastRequest
): Promise<ForecastResult> => {
  const response = await api.post<ForecastResult>(
    "/forecasts/generate",
    {
      state: payload.state,
      district: payload.district,
      market: payload.market,
      commodity: payload.commodity,
      forecast_horizon: payload.horizon,
    }
  );

  return response.data;
};

// --------------------------------------------------
// HISTORICAL WALK-FORWARD BACKTEST
// --------------------------------------------------

export const runHistoricalBacktest = async (
  payload: BacktestRequest
): Promise<BacktestResult> => {
  const response = await api.post<BacktestResult>(
    "/forecasts/backtest",
    {
      state: payload.state,
      district: payload.district,
      market: payload.market,
      commodity: payload.commodity,
      forecast_horizon: payload.forecast_horizon,
      tolerance_days: payload.tolerance_days,
    }
  );

  return response.data;
};
