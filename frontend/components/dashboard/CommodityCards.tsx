
"use client";

import { useCallback, useEffect, useState } from "react";
import { Package } from "lucide-react";

import { getAllCommoditySummaries } from "../../services/commodityService";
import type { CommoditySummary } from "../../types/commodity";
import {
  formatCurrency,
  formatNumber,
} from "../../utils/formatCurrency";

import LoadingSpinner from "../common/LoadingSpinner";
import ErrorMessage from "../common/ErrorMessage";

export default function CommodityCards() {
  const [commodities, setCommodities] = useState<CommoditySummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);

  const fetchCommodities = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const data = await getAllCommoditySummaries();
      setCommodities(data);
    } catch (err) {
      console.error("Commodity summary error:", err);
      setError("Unable to load commodity summaries. Please try again.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;

    const loadCommodities = async () => {
      setLoading(true);
      setError(null);

      try {
        const data = await getAllCommoditySummaries();

        if (active) {
          setCommodities(data);
        }
      } catch (err) {
        console.error("Commodity summary error:", err);

        if (active) {
          setError("Unable to load commodity summaries. Please try again.");
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    void loadCommodities();

    return () => {
      active = false;
    };
  }, [retryCount]);

  const handleRetry = () => {
    setRetryCount((previous) => previous + 1);
  };

  if (loading) {
    return (
      <LoadingSpinner message="Loading commodity prices..." />
    );
  }

  if (error) {
    return (
      <ErrorMessage
        message={error}
        onRetry={handleRetry}
      />
    );
  }

  return (
    <section className="commodity-section">
      <div className="section-heading">
        <div>
          <h2>Commodity Overview</h2>
          <p>
            Historical price summaries for available commodities.
          </p>
        </div>
      </div>

      {commodities.length === 0 ? (
        <div className="empty-state" role="status">
          <Package size={32} />
          <h3>No commodity data available</h3>
          <p>
            There are currently no historical commodity summaries
            available. Please try again later.
          </p>

          <button
            type="button"
            className="btn btn-primary"
            onClick={handleRetry}
          >
            Refresh Data
          </button>
        </div>
      ) : (
        <div className="commodity-grid">
          {commodities.map((item) => (
            <article
              className="commodity-card"
              key={item.commodity}
            >
              <div className="commodity-card-header">
                <div className="commodity-icon">
                  <Package size={20} />
                </div>

                <span className="commodity-name">
                  {item.commodity}
                </span>
              </div>

              <div className="commodity-latest">
                <span>Latest available price</span>

                <strong>
                  {formatCurrency(item.latest_price)}
                </strong>

                <small>Per quintal</small>
              </div>

              <div className="commodity-price-details">
                <div>
                  <span>Minimum price</span>
                  <strong>
                    {formatCurrency(item.minimum_price)}
                  </strong>
                </div>

                <div>
                  <span>Maximum price</span>
                  <strong>
                    {formatCurrency(item.maximum_price)}
                  </strong>
                </div>
              </div>

              <div className="commodity-records">
                <span>Historical records</span>
                <strong>
                  {formatNumber(item.total_records)}
                </strong>
              </div>
            </article>
          ))}
        </div>
      )}

      <p className="commodity-disclaimer">
        Prices are based on the latest available historical records.
        They should not be interpreted as live market quotations.
      </p>
    </section>
  );
}
