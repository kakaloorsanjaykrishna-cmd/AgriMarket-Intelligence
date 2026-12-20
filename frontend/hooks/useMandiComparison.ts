"use client";

import { useCallback, useEffect, useState } from "react";
import { compareMarkets } from "../services/marketService";
import type { MandiComparison } from "../types/market";

export const useMandiComparison = (
  commodity: string,
  state?: string
) => {
  const [data, setData] = useState<MandiComparison[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchComparison = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const response = await compareMarkets({
        commodity,
        state,
      });

      setData(response);
    } catch (err) {
      console.error("Mandi comparison fetch failed:", err);
      setError("Unable to load mandi comparison.");
    } finally {
      setLoading(false);
    }
  }, [commodity, state]);

  useEffect(() => {
    void fetchComparison();
  }, [fetchComparison]);

  return {
    data,
    loading,
    error,
    refetch: fetchComparison,
  };
};