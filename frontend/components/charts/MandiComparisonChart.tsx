
"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

import type { MandiComparison } from "../../types/market";
import { formatCurrency } from "../../utils/formatCurrency";

interface MandiComparisonChartProps {
  data: MandiComparison[];
}

export default function MandiComparisonChart({
  data,
}: MandiComparisonChartProps) {
  if (!data || data.length === 0) {
    return (
      <div className="empty-state">
        <h3>No comparison data available</h3>
        <p>Select a commodity and state to compare market prices.</p>
      </div>
    );
  }

  const chartData = data
    .filter((item) =>
      Number.isFinite(Number(item.average_price))
    )
    .map((item) => ({
      market: item.market,
      price: Number(item.average_price),
    }));

  return (
    <section className="chart-card">
      <div className="chart-header">
        <div>
          <h3>Mandi Price Comparison</h3>
          <p>Market-wise average price (₹ / quintal)</p>
        </div>
      </div>

      <div className="chart-container">
        <ResponsiveContainer width="100%" height={320}>
          <BarChart
            data={chartData}
            margin={{
              top: 10,
              right: 20,
              left: 10,
              bottom: 55,
            }}
          >
            <CartesianGrid
              strokeDasharray="3 3"
              vertical={false}
            />

            <XAxis
              dataKey="market"
              angle={-30}
              textAnchor="end"
              interval={0}
              height={75}
              tick={{ fontSize: 11 }}
            />

            <YAxis
              tickFormatter={(value: number) =>
                `₹${value.toLocaleString("en-IN")}`
              }
              tick={{ fontSize: 11 }}
            />

            <Tooltip
              formatter={(value) => [
                formatCurrency(Number(value)),
                "Average Price",
              ]}
            />

            <Bar
              dataKey="price"
              name="Average Price"
              fill="#15803d"
              radius={[5, 5, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
