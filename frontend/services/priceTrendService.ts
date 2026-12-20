
import api from "./api";

// --------------------------------------------------
// PRICE TREND TYPES
// --------------------------------------------------

export interface PriceTrendPoint {
  arrival_date: string;
  modal_price: number;
  record_count: number;
}

// --------------------------------------------------
// FILTER TYPES
// --------------------------------------------------

export interface PriceTrendParams {
  commodity: string;
  state?: string;
  market?: string;
}

// Backward compatibility for existing hooks
export type PriceTrendFilters = PriceTrendParams;

// --------------------------------------------------
// FETCH PRICE TREND
// --------------------------------------------------

export async function getPriceTrend(
  params: PriceTrendFilters
): Promise<PriceTrendPoint[]> {
  const normalizedParams: PriceTrendFilters = {
    commodity: params.commodity.trim(),
    ...(params.state?.trim()
      ? { state: params.state.trim() }
      : {}),
    ...(params.market?.trim()
      ? { market: params.market.trim() }
      : {}),
  };

  const response = await api.get<PriceTrendPoint[]>(
    "/analytics/price-trend",
    {
      params: normalizedParams,
    }
  );

  if (!Array.isArray(response.data)) {
    throw new Error("Invalid price trend API response.");
  }

  return response.data.map((item) => ({
    arrival_date: item.arrival_date,
    modal_price: Number(item.modal_price),
    record_count: Number(item.record_count),
  }));
}
