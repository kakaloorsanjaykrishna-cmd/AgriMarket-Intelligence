
"use client";

import { useEffect, useState } from "react";
import {
  getCommoditySummary,
  type CommoditySummary,
} from "../../services/commodityService";

export default function TestApiPage() {
  const [data, setData] = useState<CommoditySummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchData = async () => {
      try {
        const result = await getCommoditySummary("Groundnut");
        setData(result);
      } catch (err) {
        console.error("API Error:", err);
        setError("Unable to fetch commodity data. Check your backend server and API connection.");
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  if (loading) {
    return (
      <main style={{ padding: "40px" }}>
        <h1>AgriMarket Intelligence</h1>
        <p>Loading commodity data...</p>
      </main>
    );
  }

  if (error) {
    return (
      <main style={{ padding: "40px" }}>
        <h1>API Connection Error</h1>
        <p>{error}</p>
      </main>
    );
  }

  if (!data) return <p>No commodity data available.</p>;

  return (
    <main style={{ padding: "40px", fontFamily: "Arial, sans-serif" }}>
      <h1>AgriMarket Intelligence</h1>
      <h2>Commodity API Test</h2>

      <div
        style={{
          maxWidth: "500px",
          padding: "25px",
          border: "1px solid #ddd",
          borderRadius: "12px",
          marginTop: "20px",
        }}
      >
        <h2>{data.commodity}</h2>

        <p>
          <strong>Average Price:</strong>{" "}
          ₹{data.average_price.toLocaleString("en-IN", {
            maximumFractionDigits: 2,
          })}
        </p>

        <p>
          <strong>Latest Price:</strong>{" "}
          ₹{data.latest_price.toLocaleString("en-IN")}
        </p>

        <p>
          <strong>Minimum Price:</strong>{" "}
          ₹{data.minimum_price.toLocaleString("en-IN")}
        </p>

        <p>
          <strong>Maximum Price:</strong>{" "}
          ₹{data.maximum_price.toLocaleString("en-IN")}
        </p>

        <p>
          <strong>Total Records:</strong>{" "}
          {data.total_records.toLocaleString("en-IN")}
        </p>

        <p style={{ color: "green", fontWeight: "bold" }}>
          API Connected Successfully!
        </p>
      </div>
    </main>
  );
}
