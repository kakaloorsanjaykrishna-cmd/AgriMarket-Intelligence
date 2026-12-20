"use client";

import { useCallback, useEffect, useState } from "react";
import {
  getPriceTrend,
  type PriceTrendFilters,
  type PriceTrendPoint,
} from "../services/priceTrendService";

export const usePriceTrend = (filters: PriceTrendFilters) => {
  const [data, setData] = useState<PriceTrendPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const { commodity, state, market } = filters;

  const fetchPriceTrend = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const response = await getPriceTrend({
        commodity,
        state,
        market,
      });

      setData(response);
    } catch (err) {
      console.error("Price trend fetch failed:", err);
      setError("Unable to load historical price trends.");
    } finally {
      setLoading(false);
    }
  }, [commodity, state, market]);

  useEffect(() => {
    void fetchPriceTrend();
  }, [fetchPriceTrend]);

  return {
    data,
    loading,
    error,
    refetch: fetchPriceTrend,
  };
};