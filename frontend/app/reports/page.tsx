
"use client";

import { useState } from "react";
import DashboardLayout from "../../components/layout/DashboardLayout";
import api from "../../services/api";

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

type ReportType = "price" | "market";

interface PriceRecord {
  arrival_date: string;
  modal_price: number;
  record_count?: number;
}

interface MarketRecord {
  market: string;
  district?: string;
  average_price: number;
  minimum_price: number;
  maximum_price: number;
  record_count: number;
}

export default function ReportsPage() {
  const [state, setState] = useState("Andhra Pradesh");
  const [commodity, setCommodity] = useState("Tomato");
  const [reportType, setReportType] = useState<ReportType>("price");

  const [priceData, setPriceData] = useState<PriceRecord[]>([]);
  const [marketData, setMarketData] = useState<MarketRecord[]>([]);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [generated, setGenerated] = useState(false);

  async function generateReport() {
    setLoading(true);
    setError("");
    setGenerated(false);
    setPriceData([]);
    setMarketData([]);

    try {
      if (reportType === "price") {
        const response = await api.get("/analytics/price-trend", {
          params: { commodity, state },
        });

        const data = Array.isArray(response.data)
          ? response.data
          : response.data?.data ?? [];

        setPriceData(data);
      } else {
        const response = await api.get("/markets/compare", {
          params: { commodity, state },
        });

        const data = Array.isArray(response.data)
          ? response.data
          : response.data?.data ?? [];

        setMarketData(data);
      }

      setGenerated(true);
    } catch (err) {
      console.error("Report generation failed:", err);
      setError(
        "Unable to generate the report. Check backend connectivity and try again."
      );
    } finally {
      setLoading(false);
    }
  }

  function downloadCSV() {
    const rows =
      reportType === "price"
        ? priceData.map((item) => ({
            Date: item.arrival_date,
            Commodity: commodity,
            State: state,
            Average_Price: item.modal_price,
            Record_Count: item.record_count ?? 1,
          }))
        : marketData.map((item) => ({
            Market: item.market,
            District: item.district ?? "",
            Commodity: commodity,
            State: state,
            Average_Price: item.average_price,
            Minimum_Price: item.minimum_price,
            Maximum_Price: item.maximum_price,
            Record_Count: item.record_count,
          }));

    if (rows.length === 0) return;

    const headers = Object.keys(rows[0]);

    const escapeCSV = (value: unknown) =>
      `"${String(value ?? "").replace(/"/g, '""')}"`;

    const csv = [
      headers.map(escapeCSV).join(","),
      ...rows.map((row) =>
        headers
          .map((header) =>
            escapeCSV(row[header as keyof typeof row])
          )
          .join(",")
      ),
    ].join("\n");

    const blob = new Blob(["\uFEFF" + csv], {
      type: "text/csv;charset=utf-8;",
    });

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = `agrimarket-${reportType}-report-${commodity}-${state
      .replace(/\s+/g, "-")
      .toLowerCase()}.csv`;

    link.click();
    URL.revokeObjectURL(url);
  }

  const totalObservations =
    reportType === "price"
      ? priceData.reduce(
          (sum, item) => sum + (item.record_count ?? 1),
          0
        )
      : marketData.reduce(
          (sum, item) => sum + Number(item.record_count || 0),
          0
        );

  const averagePrice =
    priceData.length > 0
      ? priceData.reduce(
          (sum, item) => sum + Number(item.modal_price || 0),
          0
        ) / priceData.length
      : marketData.length > 0
        ? marketData.reduce(
            (sum, item) => sum + Number(item.average_price || 0),
            0
          ) / marketData.length
        : 0;

  return (
    <DashboardLayout>
      <div className="page-container">
        <div className="page-header">
          <div>
            <h1>Market Reports</h1>
            <p>
              Generate agricultural commodity and market
              intelligence reports from historical data.
            </p>
          </div>
        </div>

        <div className="content-card" style={{ marginBottom: 24 }}>
          <h2>Report Configuration</h2>
          <p>Select your report type and market filters.</p>

          <div style={gridStyle}>
            <div>
              <label>Report Type</label>
              <select
                value={reportType}
                onChange={(e) => {
                  setReportType(e.target.value as ReportType);
                  setGenerated(false);
                }}
                style={inputStyle}
              >
                <option value="price">Commodity Price Report</option>
                <option value="market">Mandi Comparison Report</option>
              </select>
            </div>

            <div>
              <label>State</label>
              <select
                value={state}
                onChange={(e) => {
                  setState(e.target.value);
                  setGenerated(false);
                }}
                style={inputStyle}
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
                onChange={(e) => {
                  setCommodity(e.target.value);
                  setGenerated(false);
                }}
                style={inputStyle}
              >
                {COMMODITIES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div style={{ display: "flex", gap: 12, marginTop: 24 }}>
            <button
              onClick={generateReport}
              disabled={loading}
              style={primaryButton}
            >
              {loading ? "Generating..." : "Generate Report"}
            </button>

            <button
              onClick={downloadCSV}
              disabled={!generated || totalObservations === 0}
              style={secondaryButton}
            >
              Export CSV
            </button>
          </div>
        </div>

        {error && (
          <div className="content-card" style={{ color: "#b91c1c" }}>
            {error}
          </div>
        )}

        {generated && (
          <>
            <div
              style={{
                display: "grid",
                gridTemplateColumns:
                  "repeat(auto-fit, minmax(190px, 1fr))",
                gap: 16,
                marginBottom: 24,
              }}
            >
              <Metric
                title="Report Type"
                value={
                  reportType === "price"
                    ? "Commodity Prices"
                    : "Mandi Comparison"
                }
              />

              <Metric
                title="Commodity"
                value={commodity}
              />

              <Metric
                title="Markets / Price Records"
                value={
                  reportType === "price"
                    ? priceData.length.toLocaleString("en-IN")
                    : marketData.length.toLocaleString("en-IN")
                }
              />

              <Metric
                title="Average Price"
                value={`₹${averagePrice.toFixed(2)}`}
              />
            </div>

            <div className="content-card">
              <h2>
                {reportType === "price"
                  ? "Commodity Price Report"
                  : "Mandi Comparison Report"}
              </h2>

              <p>
                {commodity} · {state} · {totalObservations.toLocaleString("en-IN")} observations
              </p>

              <div style={{ overflowX: "auto", marginTop: 20 }}>
                {reportType === "price" ? (
                  <table style={tableStyle}>
                    <thead>
                      <tr>
                        <th>Date</th>
                        <th>Commodity</th>
                        <th>Average Price</th>
                        <th>Records</th>
                      </tr>
                    </thead>
                    <tbody>
                      {priceData.map((item, index) => (
                        <tr key={`${item.arrival_date}-${index}`}>
                          <td>
                            {new Date(
                              item.arrival_date
                            ).toLocaleDateString("en-IN")}
                          </td>
                          <td>{commodity}</td>
                          <td>
                            ₹{Number(item.modal_price).toFixed(2)}
                          </td>
                          <td>{item.record_count ?? 1}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <table style={tableStyle}>
                    <thead>
                      <tr>
                        <th>Market</th>
                        <th>District</th>
                        <th>Average Price</th>
                        <th>Minimum Price</th>
                        <th>Maximum Price</th>
                        <th>Records</th>
                      </tr>
                    </thead>
                    <tbody>
                      {marketData.map((item, index) => (
                        <tr key={`${item.market}-${index}`}>
                          <td>{item.market}</td>
                          <td>{item.district ?? "—"}</td>
                          <td>
                            ₹{Number(item.average_price).toFixed(2)}
                          </td>
                          <td>
                            ₹{Number(item.minimum_price).toFixed(2)}
                          </td>
                          <td>
                            ₹{Number(item.maximum_price).toFixed(2)}
                          </td>
                          <td>{item.record_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>

              {totalObservations === 0 && (
                <p style={{ marginTop: 16 }}>
                  No report records were returned for this selection.
                </p>
              )}
            </div>
          </>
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
      <h2 style={{ color: "#16834a", marginTop: 10 }}>
        {value}
      </h2>
    </div>
  );
}

const gridStyle: React.CSSProperties = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
  gap: 18,
  marginTop: 20,
};

const inputStyle: React.CSSProperties = {
  display: "block",
  width: "100%",
  padding: 12,
  marginTop: 8,
  border: "1px solid #e5e7eb",
  borderRadius: 8,
  background: "#fff",
  color: "#172033",
};

const primaryButton: React.CSSProperties = {
  padding: "12px 20px",
  background: "#16834a",
  color: "#fff",
  border: 0,
  borderRadius: 8,
  cursor: "pointer",
  fontWeight: 600,
};

const secondaryButton: React.CSSProperties = {
  padding: "12px 20px",
  background: "#dcfce7",
  color: "#116b3b",
  border: 0,
  borderRadius: 8,
  cursor: "pointer",
  fontWeight: 600,
};

const tableStyle: React.CSSProperties = {
  width: "100%",
  borderCollapse: "collapse",
  textAlign: "left",
};
