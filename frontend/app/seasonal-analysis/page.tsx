
"use client";

import { useEffect, useMemo, useState } from "react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import api from "../../services/api";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

interface PriceRecord {
  arrival_date: string;
  modal_price: number;
  record_count?: number;
}

const STATES = [
  "Andhra Pradesh",
  "Telangana",
  "Karnataka",
  "Tamil Nadu",
];

const COMMODITIES = [
  "Tomato",
  "Onion",
  "Potato",
  "Paddy",
  "Groundnut",
];

const MONTHS = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

export default function SeasonalAnalysisPage() {
  const [state, setState] = useState("Andhra Pradesh");
  const [commodity, setCommodity] = useState("Tomato");
  const [records, setRecords] = useState<PriceRecord[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadSeasonalData() {
      setLoading(true);
      setError("");

      try {
        const response = await api.get("/analytics/price-trend", {
          params: {
            commodity,
            state,
          },
        });

        const result = Array.isArray(response.data)
          ? response.data
          : response.data?.data ?? [];

        if (active) {
          setRecords(result);
        }
      } catch (err) {
        console.error("Seasonal analysis API error:", err);

        if (active) {
          setRecords([]);
          setError(
            "Unable to load historical price data. Please check the backend API."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    loadSeasonalData();

    return () => {
      active = false;
    };
  }, [state, commodity]);

  const processedData = useMemo(() => {
    const monthly: Record<
      number,
      { total: number; count: number }
    > = {};

    const yearly: Record<
      number,
      { total: number; count: number }
    > = {};

    records.forEach((record) => {
      const date = new Date(record.arrival_date);
      const price = Number(record.modal_price);

      if (
        Number.isNaN(date.getTime()) ||
        !Number.isFinite(price) ||
        price <= 0
      ) {
        return;
      }

      const month = date.getUTCMonth();
      const year = date.getUTCFullYear();

      if (!monthly[month]) {
        monthly[month] = { total: 0, count: 0 };
      }

      if (!yearly[year]) {
        yearly[year] = { total: 0, count: 0 };
      }

      monthly[month].total += price;
      monthly[month].count += 1;

      yearly[year].total += price;
      yearly[year].count += 1;
    });

    const monthlyData = MONTHS.map((name, index) => ({
      month: name,
      averagePrice: monthly[index]
        ? Number(
            (
              monthly[index].total / monthly[index].count
            ).toFixed(2)
          )
        : null,
      observations: monthly[index]?.count ?? 0,
    }));

    const yearlyData = Object.entries(yearly)
      .map(([year, values]) => ({
        year,
        averagePrice: Number(
          (values.total / values.count).toFixed(2)
        ),
        observations: values.count,
      }))
      .sort((a, b) => Number(a.year) - Number(b.year));

    return { monthlyData, yearlyData };
  }, [records]);

  const totalObservations = records.length;

  const overallAverage =
    records.length > 0
      ? records.reduce(
          (sum, record) => sum + Number(record.modal_price || 0),
          0
        ) / records.length
      : 0;

  const highestMonth = [...processedData.monthlyData]
    .filter((item) => item.averagePrice !== null)
    .sort(
      (a, b) =>
        (b.averagePrice ?? 0) - (a.averagePrice ?? 0)
    )[0];

  const lowestMonth = [...processedData.monthlyData]
    .filter((item) => item.averagePrice !== null)
    .sort(
      (a, b) =>
        (a.averagePrice ?? 0) - (b.averagePrice ?? 0)
    )[0];

  return (
    <DashboardLayout>
      <div className="page-container">
        <div className="page-header">
          <div>
            <h1>Seasonal Analysis</h1>
            <p>
              Understand monthly and yearly agricultural
              commodity price patterns using historical data.
            </p>
          </div>
        </div>

        <div className="content-card" style={{ marginBottom: 24 }}>
          <h2>Seasonal Analysis Filters</h2>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
              gap: 16,
              marginTop: 18,
            }}
          >
            <div>
              <label>State</label>
              <select
                value={state}
                onChange={(e) => setState(e.target.value)}
                style={selectStyle}
              >
                {STATES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label>Commodity</label>
              <select
                value={commodity}
                onChange={(e) => setCommodity(e.target.value)}
                style={selectStyle}
              >
                {COMMODITIES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {loading && (
          <div className="content-card">
            Loading seasonal market data...
          </div>
        )}

        {error && (
          <div
            className="content-card"
            style={{ color: "#b91c1c" }}
          >
            {error}
          </div>
        )}

        {!loading && !error && records.length > 0 && (
          <>
            <div
              style={{
                display: "grid",
                gridTemplateColumns:
                  "repeat(auto-fit, minmax(190px, 1fr))",
                gap: 18,
                marginBottom: 24,
              }}
            >
              <Metric
                title="Total Observations"
                value={totalObservations.toLocaleString("en-IN")}
              />

              <Metric
                title="Overall Average Price"
                value={`₹${overallAverage.toFixed(2)}`}
              />

              <Metric
                title="Highest Average Month"
                value={
                  highestMonth
                    ? `${highestMonth.month} · ₹${highestMonth.averagePrice}`
                    : "N/A"
                }
              />

              <Metric
                title="Lowest Average Month"
                value={
                  lowestMonth
                    ? `${lowestMonth.month} · ₹${lowestMonth.averagePrice}`
                    : "N/A"
                }
              />
            </div>

            <div className="content-card" style={{ marginBottom: 24 }}>
              <h2>Monthly Seasonal Price Trend</h2>
              <p>
                Average historical price for each calendar month,
                calculated across all available years.
              </p>

              <div style={{ width: "100%", height: 350, marginTop: 20 }}>
                <ResponsiveContainer>
                  <LineChart data={processedData.monthlyData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="month" />
                    <YAxis />
                    <Tooltip
                      formatter={(value) =>
                        `₹${Number(value).toFixed(2)}`
                      }
                    />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="averagePrice"
                      name="Average Price"
                      stroke="#16834a"
                      strokeWidth={3}
                      connectNulls={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="content-card" style={{ marginBottom: 24 }}>
              <h2>Year-wise Average Price Comparison</h2>
              <p>
                Compare average commodity prices across historical years.
              </p>

              <div style={{ width: "100%", height: 350, marginTop: 20 }}>
                <ResponsiveContainer>
                  <BarChart data={processedData.yearlyData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="year" />
                    <YAxis />
                    <Tooltip
                      formatter={(value) =>
                        `₹${Number(value).toFixed(2)}`
                      }
                    />
                    <Legend />
                    <Bar
                      dataKey="averagePrice"
                      name="Average Price"
                      fill="#16834a"
                      radius={[5, 5, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="content-card">
              <h2>Monthly Price Summary</h2>

              <div style={{ overflowX: "auto", marginTop: 16 }}>
                <table style={tableStyle}>
                  <thead>
                    <tr>
                      <th>Month</th>
                      <th>Average Price</th>
                      <th>Observations</th>
                    </tr>
                  </thead>

                  <tbody>
                    {processedData.monthlyData.map((item) => (
                      <tr key={item.month}>
                        <td>{item.month}</td>
                        <td>
                          {item.averagePrice !== null
                            ? `₹${item.averagePrice.toFixed(2)}`
                            : "No data"}
                        </td>
                        <td>
                          {item.observations.toLocaleString("en-IN")}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}

        {!loading && !error && records.length === 0 && (
          <div className="content-card">
            <h3>No seasonal observations found</h3>
            <p>
              No historical prices were returned for this state
              and commodity combination.
            </p>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}

function Metric({
  title,
  value,
}: {
  title: string;
  value: string;
}) {
  return (
    <div className="content-card">
      <p style={{ color: "#718096" }}>{title}</p>
      <h2 style={{ marginTop: 10, color: "#16834a" }}>
        {value}
      </h2>
    </div>
  );
}

const selectStyle: React.CSSProperties = {
  width: "100%",
  padding: "12px",
  marginTop: 8,
  border: "1px solid #e5e7eb",
  borderRadius: 8,
  background: "#ffffff",
  color: "#172033",
};

const tableStyle: React.CSSProperties = {
  width: "100%",
  borderCollapse: "collapse",
  textAlign: "left",
};
