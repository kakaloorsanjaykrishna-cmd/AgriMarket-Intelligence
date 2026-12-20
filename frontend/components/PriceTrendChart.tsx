
"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import {
  getPriceTrend,
  type PriceTrendPoint,
} from "../services/priceTrendService";

const commodityOptions = [
  "Tomato",
  "Onion",
  "Potato",
  "Paddy",
  "Groundnut",
];

type RangeOption = "1Y" | "5Y" | "ALL";

type TrendRecord = PriceTrendPoint & {
  record_count?: number;
};

interface ChartPoint {
  date: string;
  price: number;
}

export default function PriceTrendChart() {
  const [commodity, setCommodity] = useState("Tomato");
  const [range, setRange] = useState<RangeOption>("5Y");

  const [data, setData] = useState<TrendRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retryCount, setRetryCount] = useState(0);

  // --------------------------------------------------
  // FETCH PRICE TREND
  // --------------------------------------------------

  const fetchTrend = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const result = await getPriceTrend({ commodity });

      setData(result as TrendRecord[]);
    } catch (err) {
      console.error("Price trend API error:", err);

      setError("Unable to load historical price data.");
      setData([]);
    } finally {
      setLoading(false);
    }
  }, [commodity]);

  useEffect(() => {
    let active = true;

    const loadTrend = async () => {
      try {
        setLoading(true);
        setError("");

        const result = await getPriceTrend({ commodity });

        if (active) {
          setData(result as TrendRecord[]);
        }
      } catch (err) {
        console.error("Price trend API error:", err);

        if (active) {
          setError("Unable to load historical price data.");
          setData([]);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    loadTrend();

    return () => {
      active = false;
    };
  }, [commodity, retryCount]);

  // --------------------------------------------------
  // SORT DATA
  // --------------------------------------------------

  const sortedData = useMemo(() => {
    return [...data].sort((a, b) =>
      a.arrival_date.localeCompare(b.arrival_date)
    );
  }, [data]);

  // --------------------------------------------------
  // FILTER DATE RANGE AND BUILD CHART
  // --------------------------------------------------

  const chartData = useMemo<ChartPoint[]>(() => {
    if (sortedData.length === 0) return [];

    const latestDate = new Date(
      `${sortedData[sortedData.length - 1].arrival_date}T00:00:00`
    );

    const filtered = sortedData.filter((item) => {
      if (range === "ALL") return true;

      const date = new Date(
        `${item.arrival_date}T00:00:00`
      );

      const cutoff = new Date(latestDate);

      cutoff.setFullYear(
        cutoff.getFullYear() - (range === "1Y" ? 1 : 5)
      );

      return date >= cutoff && date <= latestDate;
    });

    // Monthly weighted averages for 5Y and ALL.
    if (range !== "1Y") {
      const monthly = new Map<
        string,
        { weightedTotal: number; totalRecords: number }
      >();

      filtered.forEach((item) => {
        const month = item.arrival_date.slice(0, 7);

        const recordCount = Math.max(
          1,
          item.record_count ?? 1
        );

        const existing = monthly.get(month) || {
          weightedTotal: 0,
          totalRecords: 0,
        };

        existing.weightedTotal +=
          item.modal_price * recordCount;

        existing.totalRecords += recordCount;

        monthly.set(month, existing);
      });

      return Array.from(monthly.entries()).map(
        ([month, values]) => ({
          date: month,
          price: Number(
            (
              values.weightedTotal / values.totalRecords
            ).toFixed(2)
          ),
        })
      );
    }

    // Daily price observations for 1Y.
    return filtered.map((item) => ({
      date: item.arrival_date,
      price: item.modal_price,
    }));
  }, [sortedData, range]);

  // --------------------------------------------------
  // WEIGHTED AVERAGE PRICE
  // --------------------------------------------------

  const averagePrice = useMemo(() => {
    if (data.length === 0) return 0;

    let weightedTotal = 0;
    let totalRecords = 0;

    data.forEach((item) => {
      const count = Math.max(
        1,
        item.record_count ?? 1
      );

      weightedTotal += item.modal_price * count;
      totalRecords += count;
    });

    return totalRecords > 0
      ? weightedTotal / totalRecords
      : 0;
  }, [data]);

  // --------------------------------------------------
  // TOTAL MARKET RECORDS
  // --------------------------------------------------

  const totalMarketRecords = useMemo(() => {
    return data.reduce(
      (total, item) =>
        total + Math.max(1, item.record_count ?? 1),
      0
    );
  }, [data]);

  // --------------------------------------------------
  // FORMAT PRICE
  // --------------------------------------------------

  const formatPrice = (value: number) =>
    `₹${value.toLocaleString("en-IN", {
      maximumFractionDigits: 2,
    })}`;

  // --------------------------------------------------
  // LATEST DATE
  // --------------------------------------------------

  const latestDate = sortedData.length > 0
    ? sortedData[sortedData.length - 1].arrival_date
    : "Unavailable";

  // --------------------------------------------------
  // REFRESH
  // --------------------------------------------------

  const handleRetry = () => {
    setRetryCount((previous) => previous + 1);
  };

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

        <div className="price-trend-filters">

          <div className="select-field">
            <label htmlFor="trend-commodity">
              Commodity
            </label>

            <select
              id="trend-commodity"
              value={commodity}
              onChange={(event) =>
                setCommodity(event.target.value)
              }
            >
              {commodityOptions.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>

          <div className="select-field">
            <label htmlFor="trend-range">
              Date Range
            </label>

            <select
              id="trend-range"
              value={range}
              onChange={(event) =>
                setRange(event.target.value as RangeOption)
              }
            >
              <option value="1Y">Last 1 year</option>
              <option value="5Y">Last 5 years</option>
              <option value="ALL">All history</option>
            </select>
          </div>

          <button
            type="button"
            className="btn btn-primary"
            onClick={fetchTrend}
            disabled={loading}
          >
            {loading ? "Loading..." : "Refresh"}
          </button>

        </div>
      </div>

      {loading ? (

        <div
          className="price-trend-state"
          role="status"
          aria-live="polite"
        >
          <div className="loading-spinner" />
          <p>Loading historical prices...</p>
        </div>

      ) : error ? (

        <div className="price-trend-error" role="alert">
          <p>{error}</p>

          <button
            type="button"
            className="btn btn-primary"
            onClick={handleRetry}
          >
            Try Again
          </button>
        </div>

      ) : chartData.length === 0 ? (

        <div className="price-trend-state">
          <p>No historical price records found.</p>
        </div>

      ) : (

        <>
          {/* SUMMARY METRICS */}

          <div className="price-trend-summary">

            <div className="summary-item">
              <span>Weighted average price</span>

              <strong>
                {formatPrice(averagePrice)}
              </strong>
            </div>

            <div className="summary-item">
              <span>Total market records</span>

              <strong>
                {totalMarketRecords.toLocaleString("en-IN")}
              </strong>
            </div>

            <div className="summary-item">
              <span>Daily observations</span>

              <strong>
                {data.length.toLocaleString("en-IN")}
              </strong>
            </div>

          </div>

          {/* PRICE CHART */}

          <div
            className="price-trend-chart"
            role="img"
            aria-label={`${commodity} historical modal price trend`}
          >
            <ResponsiveContainer width="100%" height="100%">

              <LineChart
                data={chartData}
                margin={{
                  top: 10,
                  right: 20,
                  left: 15,
                  bottom: 10,
                }}
              >

                <CartesianGrid
                  strokeDasharray="4 4"
                  stroke="#e8eee9"
                />

                <XAxis
                  dataKey="date"
                  tick={{
                    fill: "#87928a",
                    fontSize: 11,
                  }}
                  minTickGap={35}
                />

                <YAxis
                  tickFormatter={formatPrice}
                  tick={{
                    fill: "#87928a",
                    fontSize: 11,
                  }}
                  width={90}
                />

                <Tooltip
                  formatter={(value) => [
                    formatPrice(Number(value)),
                    "Modal Price",
                  ]}
                  labelFormatter={(label) =>
                    `Date: ${label}`
                  }
                />

                <Line
                  type="monotone"
                  dataKey="price"
                  stroke="#27845f"
                  strokeWidth={2.5}
                  dot={false}
                  activeDot={{ r: 5 }}
                  isAnimationActive={false}
                />

              </LineChart>

            </ResponsiveContainer>
          </div>

          {/* FOOTER */}

          <div className="price-trend-footer">

            <p>
              {chartData.length.toLocaleString("en-IN")} chart
              points.{" "}

              {range === "ALL"
                ? "Monthly weighted average prices across all available history."
                : range === "5Y"
                  ? "Monthly weighted average prices over the selected period."
                  : "Daily market prices over the selected period."}
            </p>

            <p>
              Commodity: {commodity} | Latest available record:{" "}
              {latestDate}
            </p>

            <p>
              Source data covers historical market records
              through {latestDate}. This is not a live market feed.
            </p>

          </div>
        </>

      )}

    </section>
  );
}
