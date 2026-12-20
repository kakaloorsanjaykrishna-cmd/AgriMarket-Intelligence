
export interface ForecastRequest {
  state: string;
  district: string;
  market: string;
  commodity: string;
  horizon: 7 | 15 | 30;
}

export interface ForecastResult {
  id: number;
  state: string;
  district: string;
  market: string;
  commodity: string;
  forecast_horizon: number;
  forecast_origin_date: string;
  target_date: string;
  predicted_price: number;
  actual_price: number | null;
  model_name: string;
  model_version: string | null;
  created_at: string;
}

// Historical backtest request
export interface BacktestRequest {
  state: string;
  district: string;
  market: string;
  commodity: string;
  forecast_horizon: 7 | 15 | 30;
  tolerance_days: number;
}

// Individual historical prediction
export interface BacktestPrediction {
  forecast_origin_date: string;
  target_date: string;
  actual_observation_date: string;
  effective_horizon_days: number;
  predicted_price: number;
  actual_price: number;
  absolute_error: number;
}

// Historical backtest response
export interface BacktestResult {
  state: string;
  district: string;
  market: string;
  commodity: string;
  forecast_horizon: number;
  model_name: string;
  evaluation_type: string;
  is_live_forecast: false;
  tolerance_days: number;
  total_observations: number;
  evaluated_forecasts: number;
  mae: number;
  rmse: number;
  mape: number | null;
  evaluation_start: string;
  evaluation_end: string;
  predictions: BacktestPrediction[];
}
