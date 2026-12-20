
"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Database,
  MapPin,
  Package,
  Layers,
} from "lucide-react";

import { getDashboardStats } from "../../services/dashboardService";
import type {
  DashboardStats as DashboardStatsType,
} from "../../types/dashboard";

import { formatNumber } from "../../utils/formatCurrency";
import { formatDate } from "../../utils/formatDate";

import LoadingSpinner from "../common/LoadingSpinner";
import ErrorMessage from "../common/ErrorMessage";

export default function DashboardStats() {
  const [stats, setStats] = useState<DashboardStatsType | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);

  const fetchStats = useCallback(async () => {
    try {
      setError(null);

      const data = await getDashboardStats();
      setStats(data);
    } catch (err) {
      console.error("Dashboard statistics error:", err);

      setError("Unable to load dashboard statistics.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;

    const loadStats = async () => {
      try {
        setLoading(true);
        setError(null);

        const data = await getDashboardStats();

        if (active) {
          setStats(data);
        }
      } catch (err) {
        console.error("Dashboard statistics error:", err);

        if (active) {
          setError("Unable to load dashboard statistics.");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    void loadStats();

    return () => {
      active = false;
    };
  }, [retryCount]);

  const handleRetry = () => {
    setLoading(true);
    setRetryCount((previous) => previous + 1);
  };

  if (loading && !stats) {
    return (
      <LoadingSpinner message="Loading dashboard statistics..." />
    );
  }

  if (error && !stats) {
    return (
      <ErrorMessage
        message={error}
        onRetry={handleRetry}
      />
    );
  }

  if (!stats) return null;

  const cards = [
    {
      title: "Total Price Records",
      value: formatNumber(stats.total_records),
      description: "Historical market records",
      icon: Database,
    },
    {
      title: "Markets Covered",
      value: formatNumber(stats.total_markets),
      description: "Agricultural markets",
      icon: MapPin,
    },
    {
      title: "Commodities",
      value: formatNumber(stats.total_commodities),
      description: "Commodity categories",
      icon: Package,
    },
    {
      title: "States Covered",
      value: formatNumber(stats.total_states),
      description: "South Indian states",
      icon: Layers,
    },
  ];

  return (
    <section className="dashboard-stats-section">
      <div className="stats-grid">
        {cards.map((card) => {
          const Icon = card.icon;

          return (
            <article
              className="stat-card"
              key={card.title}
            >
              <div className="stat-card-content">
                <span className="stat-card-title">
                  {card.title}
                </span>

                <strong className="stat-card-value">
                  {card.value}
                </strong>

                <span className="stat-card-description">
                  {card.description}
                </span>
              </div>

              <div className="stat-card-icon">
                <Icon size={23} />
              </div>
            </article>
          );
        })}
      </div>

      <div className="dashboard-data-date">
        <span>
          Latest available dataset date:{" "}
          {formatDate(stats.latest_data_date)}
        </span>

        {error && (
          <span role="status">
            Refresh failed. Showing previously loaded statistics.
          </span>
        )}

        {loading && stats && (
          <span role="status">
            Refreshing statistics...
          </span>
        )}
      </div>
    </section>
  );
}
