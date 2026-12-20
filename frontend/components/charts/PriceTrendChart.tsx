
"use client";

import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { RefreshCw, TrendingUp, AlertTriangle } from "lucide-react";

import api from "../../services/api";
import { COMMODITIES, STATES } from "../../utils/constants";
import { formatCurrency } from "../../utils/formatCurrency";

interface PriceTrendItem {
  date?: string;
  month?: string;
  period?: string;
  arrival_date?: string;
  average_price?: number;
  avg_price?: number;
  modal_price?: number;
  price?: number;
}

interface ChartItem {
  date: string;
  price: number;
}

export default function PriceTrendChart() {
  const [commodity, setCommodity] = useState("Tomato");
  const [state, setState] = useState("Andhra Pradesh");
  const [data, setData] = useState<ChartItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadPriceTrend = async () => {
    setLoading(true);
    setError(null);

    try {
      const response = await api.get<PriceTrendItem[]>(
        "/analytics/price-trend",
        {
          params: {
            commodity,
            state,
          },
        }
      );

      const rows = Array.isArray(response.data)
        ? response.data
        : [];

      const chartData = rows
        .map((item) => {
          const price = Number(
            item.average_price ??
            item.avg_price ??
            item.modal_price ??
            item.price
          );

          const date =
            item.date ??
            item.month ??
            item.period ??
            item.arrival_date;

          if (!date || !Number.isFinite(price) || price <= 0) {
            return null;
          }

          return {
            date: String(date),
            price,
          };
        })
        .filter((item): item is ChartItem => item !== null)
        .sort((a, b) => a.date.localeCompare(b.date));

      setData(chartData);

      if (chartData.length === 0) {
        setError("No valid price trend records were returned.");
      }
    } catch (err) {
      console.error("Price trend API error:", err);
      setError(
        "Unable to load price trends. Please check the backend API."
      );
      setData([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPriceTrend();
  }, [commodity, state]);

  return (
    <section className="price-trend-panel">
      <div className="price-trend-header">
        <div>
          <h2>Historical Commodity Price Trend</h2>
          <p>
            Historical modal price movement from agricultural
            market records.
          </p>
        </div>

        <div className="price-trend-icon">
          <TrendingUp size={23} />
        </div>
      </div>

      <div className="price-trend-filters">
        <div className="form-group">
          <label htmlFor="trend-commodity">Commodity</label>
          <select
            id="trend-commodity"
            value={commodity}
            onChange={(e) => setCommodity(e.target.value)}
          >
            {COMMODITIES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="trend-state">State</label>
          <select
            id="trend-state"
            value={state}
            onChange={(e) => setState(e.target.value)}
          >
            {STATES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        <button
          type="button"
          className="price-trend-refresh"
          onClick={loadPriceTrend}
          disabled={loading}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {loading ? (
        <div className="price-trend-state">
          <RefreshCw size={24} className="spin" />
          <p>Loading historical price data...</p>
        </div>
      ) : error ? (
        <div className="price-trend-state price-trend-error">
          <AlertTriangle size={24} />
          <p>{error}</p>
          <button type="button" onClick={loadPriceTrend}>
            Try Again
          </button>
        </div>
      ) : (
        <>
          <div className="price-trend-summary">
            <div>
              <span>Average recorded price</span>
              <strong>
                {formatCurrency(
                  data.reduce((sum, item) => sum + item.price, 0) /
                    data.length
                )}
              </strong>
            </div>

            <div>
              <span>Records displayed</span>
              <strong>{data.length}</strong>
            </div>
          </div>

          <div className="price-trend-chart">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={data}
                margin={{
                  top: 15,
                  right: 25,
                  left: 15,
                  bottom: 15,
                }}
              >
                <CartesianGrid
                  strokeDasharray="4 4"
                  vertical={false}
                />

                <XAxis
                  dataKey="date"
                  tick={{ fontSize: 12 }}
                  minTickGap={35}
                />

                <YAxis
                  tickFormatter={(value) =>
                    `₹${Number(value).toLocaleString("en-IN")}`
                  }
                  tick={{ fontSize: 12 }}
                  width={85}
                />

                <Tooltip
                  formatter={(value) => [
                    formatCurrency(Number(value)),
                    "Average modal price",
                  ]}
                  labelFormatter={(label) => `Date: ${label}`}
                />

                <Line
                  type="monotone"
                  dataKey="price"
                  stroke="#16834a"
                  strokeWidth={3}
                  dot={false}
                  activeDot={{ r: 6 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <p className="price-trend-footer">
            Historical prices are shown in ₹ per quintal.
            This dataset is not a live market feed.
          </p>
        </>
      )}
    </section>
  );
}
