
"use client";

import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

export interface ForecastChartPoint {
  date: string;
  predicted_price: number;
  actual_price?: number | null;
}

interface ForecastChartProps {
  data: ForecastChartPoint[];
}

export default function ForecastChart({ data }: ForecastChartProps) {
  return (
    <section className="chart-card">
      <div className="section-heading">
        <div>
          <h2>Price Forecast</h2>
          <p>Predicted prices compared with actual prices, where available</p>
        </div>
      </div>

      {data.length === 0 ? (
        <div className="chart-empty">
          No forecast results available. Generate a forecast to view this chart.
        </div>
      ) : (
        <div className="chart-container">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart
              data={data}
              margin={{ top: 15, right: 20, left: 5, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e7eee8" />

              <XAxis
                dataKey="date"
                tick={{ fontSize: 11 }}
                tickFormatter={(value) =>
                  new Date(value).toLocaleDateString("en-IN", {
                    day: "2-digit",
                    month: "short",
                  })
                }
              />

              <YAxis
                tick={{ fontSize: 11 }}
                tickFormatter={(value) => `₹${value}`}
              />

              <Tooltip
                formatter={(value) =>
                  value == null ? "—" : `₹${Number(value).toLocaleString("en-IN")}`
                }
                labelFormatter={(label) =>
                  new Date(String(label)).toLocaleDateString("en-IN")
                }
              />

              <Legend />

              <Line
                type="monotone"
                dataKey="predicted_price"
                name="Predicted Price"
                stroke="#258653"
                strokeWidth={2.5}
                dot={{ r: 4 }}
                connectNulls={false}
              />

              <Line
                type="monotone"
                dataKey="actual_price"
                name="Actual Price"
                stroke="#e49b38"
                strokeWidth={2}
                dot={{ r: 3 }}
                connectNulls={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </section>
  );
}
