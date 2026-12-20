
"use client";

import { useEffect, useRef, useState } from "react";
import { RefreshCw } from "lucide-react";

import { compareMarkets } from "../../services/marketService";
import type { MandiComparison as MandiComparisonType } from "../../types/market";
import { COMMODITIES, STATES } from "../../utils/constants";

import MandiComparisonChart from "../charts/MandiComparisonChart";
import MandiRanking from "./MandiRanking";
import MandiTable from "./MandiTable";
import LoadingSpinner from "../common/LoadingSpinner";
import ErrorMessage from "../common/ErrorMessage";

export default function MandiComparison() {
  const [commodity, setCommodity] = useState("Tomato");
  const [state, setState] = useState("Andhra Pradesh");

  const [data, setData] = useState<MandiComparisonType[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const requestId = useRef(0);

  const fetchComparison = async () => {
    const currentRequest = ++requestId.current;

    try {
      setLoading(true);
      setError(null);

      const response = await compareMarkets({
        commodity,
        state,
      });

      // Ignore outdated responses
      if (currentRequest !== requestId.current) return;

      setData(response);
    } catch (err) {
      if (currentRequest !== requestId.current) return;

      console.error("Mandi comparison error:", err);

      setError("Unable to load mandi comparison data.");
      setData([]);
    } finally {
      if (currentRequest === requestId.current) {
        setLoading(false);
      }
    }
  };

  useEffect(() => {
    void fetchComparison();

    return () => {
      // Invalidate any pending request on dependency change or unmount
      requestId.current += 1;
    };
  }, [commodity, state]);

  return (
    <section className="mandi-comparison-page">
      <div className="mandi-page-header">
        <div>
          <h2>Mandi Price Comparison</h2>
          <p>
            Compare available commodity prices across agricultural markets.
          </p>
        </div>

        <button
          type="button"
          className="component-button component-button-secondary"
          onClick={() => void fetchComparison()}
          disabled={loading}
        >
          <RefreshCw size={15} />
          Refresh
        </button>
      </div>

      <div className="mandi-filter-panel">
        <div className="form-group">
          <label htmlFor="mandi-commodity">Commodity</label>
          <select
            id="mandi-commodity"
            value={commodity}
            onChange={(event) => setCommodity(event.target.value)}
          >
            {COMMODITIES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="mandi-state">State</label>
          <select
            id="mandi-state"
            value={state}
            onChange={(event) => setState(event.target.value)}
          >
            {STATES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner message="Comparing market prices..." />
      ) : error ? (
        <ErrorMessage
          message={error}
          onRetry={() => void fetchComparison()}
        />
      ) : data.length === 0 ? (
        <div className="empty-state">
          <h3>No market records found</h3>
          <p>Try another commodity or state.</p>
        </div>
      ) : (
        <>
          <MandiRanking data={data} />

          <MandiComparisonChart data={data} />

          <MandiTable data={data} />
        </>
      )}

      <p className="mandi-data-note">
        Comparison uses available historical records. Check each market's
        arrival date and data age before making a purchasing decision.
      </p>
    </section>
  );
}
