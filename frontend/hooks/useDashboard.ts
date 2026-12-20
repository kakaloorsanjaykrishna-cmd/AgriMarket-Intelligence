"use client";

import { useCallback, useEffect, useState } from "react";
import { getDashboardStats } from "../services/dashboardService";
import type { DashboardStats } from "../types/dashboard";

export const useDashboard = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDashboard = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const response = await getDashboardStats();
      setStats(response);
    } catch (err) {
      console.error("Dashboard fetch failed:", err);
      setError("Unable to load dashboard statistics.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchDashboard();
  }, [fetchDashboard]);

  return {
    stats,
    loading,
    error,
    refetch: fetchDashboard,
  };
};