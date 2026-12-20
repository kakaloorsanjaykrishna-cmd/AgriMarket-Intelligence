import api from "./api";
import type { Market, MandiComparison } from "../types/market";

export interface MarketFilters {
  state?: string;
  commodity?: string;
}

export const getMarkets = async (
  filters: MarketFilters = {}
): Promise<Market[]> => {
  const response = await api.get<Market[]>("/markets/", {
    params: {
      state: filters.state || undefined,
      commodity: filters.commodity || undefined,
    },
  });

  return response.data;
};

export const compareMarkets = async (
  filters: Required<Pick<MarketFilters, "commodity">> &
    Pick<MarketFilters, "state">
): Promise<MandiComparison[]> => {
  const response = await api.get<MandiComparison[]>("/markets/compare", {
    params: {
      commodity: filters.commodity,
      state: filters.state || undefined,
    },
  });

  return response.data;
};