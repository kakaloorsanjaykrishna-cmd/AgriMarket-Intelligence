import type { CommodityName } from "../types/commodity";

export const COMMODITIES: CommodityName[] = [
  "Tomato",
  "Onion",
  "Potato",
  "Paddy",
  "Groundnut",
];

export const STATES = [
  "Andhra Pradesh",
  "Telangana",
  "Karnataka",
  "Tamil Nadu",
] as const;

export const FORECAST_HORIZONS = [7, 15, 30] as const;

export const DEFAULT_COMMODITY: CommodityName = "Tomato";

export const DEFAULT_STATE = "Andhra Pradesh";

export const CURRENCY = "INR";

export const PRICE_UNIT = "₹ / quintal";

export const DATA_SOURCE = "Hugging Face – Mandi India Daily Prices";

export const DATA_LAST_UPDATED = "2026-04-20";