
"use client";

import { useMemo, useState } from "react";

import {
  AlertTriangle,
  Activity,
  ShieldAlert,
  TrendingUp,
  TrendingDown,
  Search,
  RefreshCw,
  Database,
  Download,
  ChevronLeft,
  ChevronRight,
  Eye,
  X,
} from "lucide-react";

import type { AnomalyRecord } from "../../services/anomalyService";

interface AnomalyOverviewProps {
  data?: AnomalyRecord[];
  loading?: boolean;
  error?: string | null;
  onRefresh?: () => void;
}

export default function AnomalyOverview({
  data = [],
  loading = false,
  error = null,
  onRefresh,
}: AnomalyOverviewProps) {
  const [search, setSearch] = useState("");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [commodityFilter, setCommodityFilter] = useState("All");
  const [stateFilter, setStateFilter] = useState("All");

  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [selectedRecord, setSelectedRecord] =
    useState<AnomalyRecord | null>(null);

  const safeData = Array.isArray(data) ? data : [];

  // SUMMARY STATISTICS

  const highCount = safeData.filter(
    (item) => item.severity === "High"
  ).length;

  const mediumCount = safeData.filter(
    (item) => item.severity === "Medium"
  ).length;

  const lowCount = safeData.filter(
    (item) => item.severity === "Low"
  ).length;

  // FILTER OPTIONS

  const commodities = useMemo(
    () =>
      [...new Set(safeData.map((item) => item.commodity))].sort(),
    [safeData]
  );

  const states = useMemo(
    () =>
      [...new Set(safeData.map((item) => item.state))].sort(),
    [safeData]
  );

  // FILTER RECORDS

  const filteredData = useMemo(() => {
    const searchTerm = search.trim().toLowerCase();

    return safeData.filter((item) => {
      const searchMatch = [
        item.market,
        item.district,
        item.commodity,
        item.state,
      ]
        .join(" ")
        .toLowerCase()
        .includes(searchTerm);

      const severityMatch =
        severityFilter === "All" ||
        item.severity === severityFilter;

      const commodityMatch =
        commodityFilter === "All" ||
        item.commodity === commodityFilter;

      const stateMatch =
        stateFilter === "All" ||
        item.state === stateFilter;

      return (
        searchMatch &&
        severityMatch &&
        commodityMatch &&
        stateMatch
      );
    });
  }, [
    safeData,
    search,
    severityFilter,
    commodityFilter,
    stateFilter,
  ]);

  // PAGINATION

  const totalPages = Math.max(
    1,
    Math.ceil(filteredData.length / pageSize)
  );

  const paginatedData = useMemo(() => {
    const startIndex = (currentPage - 1) * pageSize;

    return filteredData.slice(
      startIndex,
      startIndex + pageSize
    );
  }, [filteredData, currentPage, pageSize]);

  const startRecord =
    filteredData.length === 0
      ? 0
      : (currentPage - 1) * pageSize + 1;

  const endRecord = Math.min(
    currentPage * pageSize,
    filteredData.length
  );

  // FORMATTING

  const formatPrice = (value: number | null | undefined) => {
    if (
      value === null ||
      value === undefined ||
      !Number.isFinite(value)
    ) {
      return "N/A";
    }

    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 2,
    }).format(value);
  };

  const formatDate = (value: string) => {
    if (!value) return "N/A";

    const date = new Date(`${value.slice(0, 10)}T00:00:00`);

    if (Number.isNaN(date.getTime())) return "N/A";

    return date.toLocaleDateString("en-IN", {
      day: "2-digit",
      month: "short",
      year: "numeric",
    });
  };

  const getSeverityClass = (severity: string) => {
    switch (severity) {
      case "High":
        return "anomaly-severity-high";
      case "Medium":
        return "anomaly-severity-medium";
      case "Low":
        return "anomaly-severity-low";
      default:
        return "";
    }
  };

  // RESET PAGINATION WHEN FILTERS CHANGE

  const updateSearch = (value: string) => {
    setSearch(value);
    setCurrentPage(1);
  };

  const updateSeverity = (value: string) => {
    setSeverityFilter(value);
    setCurrentPage(1);
  };

  const updateCommodity = (value: string) => {
    setCommodityFilter(value);
    setCurrentPage(1);
  };

  const updateState = (value: string) => {
    setStateFilter(value);
    setCurrentPage(1);
  };

  const updatePageSize = (value: number) => {
    setPageSize(value);
    setCurrentPage(1);
  };

  // CSV EXPORT

  const exportCSV = () => {
    if (filteredData.length === 0) return;

    const headers = [
      "ID",
      "State",
      "District",
      "Market",
      "Commodity",
      "Arrival Date",
      "Actual Price",
      "Expected Price",
      "Deviation Percentage",
      "Severity",
      "Anomaly Type",
      "Spike Ratio",
      "Price Range Valid",
      "Explanation",
    ];

    const escapeCSV = (value: unknown) => {
      const text = String(value ?? "");
      return `"${text.replace(/"/g, '""')}"`;
    };

    const rows = filteredData.map((item) => [
      item.id,
      item.state,
      item.district,
      item.market,
      item.commodity,
      item.arrival_date,
      item.actual_price,
      item.expected_price,
      item.deviation_percentage,
      item.severity,
      item.anomaly_type,
      item.spike_ratio,
      item.price_range_valid,
      item.explanation,
    ]);

    const csvContent = [
      headers.map(escapeCSV).join(","),
      ...rows.map((row) => row.map(escapeCSV).join(",")),
    ].join("\r\n");

    const blob = new Blob(
      ["\uFEFF" + csvContent],
      { type: "text/csv;charset=utf-8;" }
    );

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = `agrimarket-anomalies-${new Date()
      .toISOString()
      .slice(0, 10)}.csv`;

    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    URL.revokeObjectURL(url);
  };

  return (
    <section className="anomaly-overview">

      {/* HEADER */}

      <div className="anomaly-page-header">
        <div>
          <h2>Price Anomaly Detection</h2>
          <p>
            Identify unusual agricultural commodity price
            movements across markets.
          </p>
        </div>

        {onRefresh && (
          <button
            type="button"
            className="anomaly-refresh-button"
            onClick={onRefresh}
            disabled={loading}
          >
            <RefreshCw
              size={16}
              className={loading ? "spin" : ""}
            />
            {loading ? "Refreshing..." : "Refresh"}
          </button>
        )}
      </div>

      {/* SUMMARY CARDS */}

      <div className="anomaly-stats-grid">

        <div className="anomaly-stat-card">
          <div className="anomaly-stat-icon">
            <Activity size={21} />
          </div>
          <span>Total flagged records</span>
          <strong>{safeData.length.toLocaleString("en-IN")}</strong>
          <small>Records requiring review</small>
        </div>

        <div className="anomaly-stat-card high">
          <div className="anomaly-stat-icon">
            <ShieldAlert size={21} />
          </div>
          <span>High severity</span>
          <strong>{highCount.toLocaleString("en-IN")}</strong>
          <small>High-priority review candidates</small>
        </div>

        <div className="anomaly-stat-card medium">
          <div className="anomaly-stat-icon">
            <AlertTriangle size={21} />
          </div>
          <span>Medium severity</span>
          <strong>{mediumCount.toLocaleString("en-IN")}</strong>
          <small>Moderate review candidates</small>
        </div>

        <div className="anomaly-stat-card low">
          <div className="anomaly-stat-icon">
            <TrendingUp size={21} />
          </div>
          <span>Low severity</span>
          <strong>{lowCount.toLocaleString("en-IN")}</strong>
          <small>Lower-priority review candidates</small>
        </div>

      </div>

      {/* ERROR */}

      {error && (
        <div className="anomaly-error-message" role="alert">
          <AlertTriangle size={20} />
          <span>{error}</span>
        </div>
      )}

      {/* FILTER PANEL */}

      <div className="anomaly-filter-panel">

        <div className="anomaly-section-heading">
          <div>
            <h3>Anomaly Records</h3>
            <p>
              Review unusual price observations and their
              deviations from expected prices.
            </p>
          </div>

          <span className="anomaly-record-count">
            {filteredData.length.toLocaleString("en-IN")} records
          </span>
        </div>

        <div className="anomaly-filters">

          <div className="anomaly-search">
            <Search size={17} />

            <input
              type="text"
              placeholder="Search market, district or commodity..."
              value={search}
              onChange={(event) => updateSearch(event.target.value)}
            />
          </div>

          <select
            value={severityFilter}
            onChange={(event) => updateSeverity(event.target.value)}
            aria-label="Filter by severity"
          >
            <option value="All">All severities</option>
            <option value="High">High severity</option>
            <option value="Medium">Medium severity</option>
            <option value="Low">Low severity</option>
          </select>

          <select
            value={commodityFilter}
            onChange={(event) => updateCommodity(event.target.value)}
            aria-label="Filter by commodity"
          >
            <option value="All">All commodities</option>

            {commodities.map((commodity) => (
              <option key={commodity} value={commodity}>
                {commodity}
              </option>
            ))}
          </select>

          <select
            value={stateFilter}
            onChange={(event) => updateState(event.target.value)}
            aria-label="Filter by state"
          >
            <option value="All">All states</option>

            {states.map((state) => (
              <option key={state} value={state}>
                {state}
              </option>
            ))}
          </select>

        </div>

        {/* EXPORT AND PAGE SIZE */}

        <div className="anomaly-toolbar">
          <div className="anomaly-page-size">
            <label htmlFor="anomaly-page-size">
              Rows per page
            </label>

            <select
              id="anomaly-page-size"
              value={pageSize}
              onChange={(event) =>
                updatePageSize(Number(event.target.value))
              }
            >
              <option value={10}>10</option>
              <option value={20}>20</option>
              <option value={50}>50</option>
            </select>
          </div>

          <button
            type="button"
            className="anomaly-export-button"
            onClick={exportCSV}
            disabled={filteredData.length === 0 || loading}
          >
            <Download size={16} />
            Export CSV ({filteredData.length})
          </button>
        </div>

      </div>

      {/* TABLE */}

      {loading ? (
        <div className="anomaly-empty-state">
          <RefreshCw size={28} className="spin" />
          <h3>Loading anomaly records</h3>
          <p>Please wait while the data is retrieved.</p>
        </div>
      ) : filteredData.length > 0 ? (
        <>
          <div className="anomaly-table-wrapper">
            <table className="anomaly-table">

              <thead>
                <tr>
                  <th>Commodity</th>
                  <th>Market</th>
                  <th>Arrival Date</th>
                  <th>Actual Price</th>
                  <th>Expected Price</th>
                  <th>Deviation</th>
                  <th>Severity</th>
                  <th>Details</th>
                </tr>
              </thead>

              <tbody>
                {paginatedData.map((item) => (
                  <tr key={item.id}>

                    <td>
                      <strong>{item.commodity}</strong>
                    </td>

                    <td>
                      <strong>{item.market}</strong>
                      <small>
                        {item.district}, {item.state}
                      </small>
                    </td>

                    <td className="anomaly-date">
                      {formatDate(item.arrival_date)}
                    </td>

                    <td className="anomaly-price">
                      {formatPrice(item.actual_price)}
                    </td>

                    <td>
                      {formatPrice(item.expected_price)}
                    </td>

                    <td
                      className={
                        item.deviation_percentage === null
                          ? ""
                          : item.deviation_percentage >= 0
                          ? "anomaly-positive"
                          : "anomaly-negative"
                      }
                    >
                      {item.deviation_percentage === null ||
                      !Number.isFinite(item.deviation_percentage) ? (
                        "N/A"
                      ) : (
                        <>
                          {item.deviation_percentage >= 0 ? (
                            <TrendingUp size={14} />
                          ) : (
                            <TrendingDown size={14} />
                          )}

                          {Math.abs(
                            item.deviation_percentage
                          ).toFixed(2)}
                          %
                        </>
                      )}
                    </td>

                    <td>
                      <span
                        className={`anomaly-severity-badge ${getSeverityClass(
                          item.severity
                        )}`}
                      >
                        {item.severity}
                      </span>
                    </td>

                    <td>
                      <button
                        type="button"
                        className="anomaly-details-button"
                        onClick={() => setSelectedRecord(item)}
                        aria-label={`View details for ${item.commodity} in ${item.market}`}
                      >
                        <Eye size={15} />
                        View
                      </button>
                    </td>

                  </tr>
                ))}
              </tbody>

            </table>
          </div>

          {/* PAGINATION */}

          <div className="anomaly-pagination">

            <span className="anomaly-pagination-info">
              Showing <strong>{startRecord}</strong> to{" "}
              <strong>{endRecord}</strong> of{" "}
              <strong>{filteredData.length}</strong> records
            </span>

            <div className="anomaly-pagination-controls">

              <button
                type="button"
                onClick={() =>
                  setCurrentPage((page) => Math.max(1, page - 1))
                }
                disabled={currentPage === 1}
                aria-label="Previous page"
              >
                <ChevronLeft size={17} />
                Previous
              </button>

              <span>
                Page <strong>{currentPage}</strong> of{" "}
                <strong>{totalPages}</strong>
              </span>

              <button
                type="button"
                onClick={() =>
                  setCurrentPage((page) =>
                    Math.min(totalPages, page + 1)
                  )
                }
                disabled={currentPage === totalPages}
                aria-label="Next page"
              >
                Next
                <ChevronRight size={17} />
              </button>

            </div>
          </div>
        </>
      ) : (
        <div className="anomaly-empty-state">
          {safeData.length === 0 ? (
            <>
              <Database size={32} />
              <h3>No anomaly records available</h3>
              <p>
                No anomaly records were returned by the API.
                Check the backend and try refreshing.
              </p>
            </>
          ) : (
            <>
              <Search size={30} />
              <h3>No matching records</h3>
              <p>Try changing your search term or filters.</p>
            </>
          )}
        </div>
      )}

      {/* RECORD DETAILS MODAL */}

      {selectedRecord && (
        <div
          className="anomaly-modal-overlay"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              setSelectedRecord(null);
            }
          }}
        >
          <div
            className="anomaly-details-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="anomaly-details-title"
          >
            <div className="anomaly-modal-header">
              <div>
                <span className="anomaly-modal-eyebrow">
                  ANOMALY INVESTIGATION
                </span>
                <h3 id="anomaly-details-title">
                  Record Details
                </h3>
              </div>

              <button
                type="button"
                className="anomaly-modal-close"
                onClick={() => setSelectedRecord(null)}
                aria-label="Close details"
              >
                <X size={20} />
              </button>
            </div>

            <div className="anomaly-modal-body">

              <div className="anomaly-detail-location">
                <div>
                  <span>Commodity</span>
                  <strong>{selectedRecord.commodity}</strong>
                </div>

                <span
                  className={`anomaly-severity-badge ${getSeverityClass(
                    selectedRecord.severity
                  )}`}
                >
                  {selectedRecord.severity} Severity
                </span>
              </div>

              <div className="anomaly-detail-grid">

                <div>
                  <span>Market</span>
                  <strong>{selectedRecord.market}</strong>
                </div>

                <div>
                  <span>District</span>
                  <strong>{selectedRecord.district}</strong>
                </div>

                <div>
                  <span>State</span>
                  <strong>{selectedRecord.state}</strong>
                </div>

                <div>
                  <span>Arrival Date</span>
                  <strong>
                    {formatDate(selectedRecord.arrival_date)}
                  </strong>
                </div>

                <div>
                  <span>Actual Price</span>
                  <strong>
                    {formatPrice(selectedRecord.actual_price)}
                  </strong>
                </div>

                <div>
                  <span>Expected Price</span>
                  <strong>
                    {formatPrice(selectedRecord.expected_price)}
                  </strong>
                </div>

                <div>
                  <span>Deviation</span>
                  <strong>
                    {selectedRecord.deviation_percentage === null ||
                    !Number.isFinite(
                      selectedRecord.deviation_percentage
                    )
                      ? "N/A"
                      : `${selectedRecord.deviation_percentage.toFixed(2)}%`}
                  </strong>
                </div>

                <div>
                  <span>Spike Ratio</span>
                  <strong>
                    {Number.isFinite(selectedRecord.spike_ratio)
                      ? `${selectedRecord.spike_ratio.toFixed(2)}x`
                      : "N/A"}
                  </strong>
                </div>

                <div>
                  <span>Anomaly Type</span>
                  <strong>
                    {selectedRecord.anomaly_type || "N/A"}
                  </strong>
                </div>

                <div>
                  <span>Price Range Valid</span>
                  <strong>
                    {selectedRecord.price_range_valid
                      ? "Yes"
                      : "No"}
                  </strong>
                </div>

              </div>

              <div className="anomaly-detail-explanation">
                <h4>Detection Explanation</h4>
                <p>
                  {selectedRecord.explanation ||
                    "No explanation available."}
                </p>
              </div>

              <div className="anomaly-detail-disclaimer">
                <AlertTriangle size={17} />
                <p>
                  This is an anomaly candidate, not a confirmed
                  data error. Verify the underlying market data
                  before taking action.
                </p>
              </div>

            </div>

            <div className="anomaly-modal-footer">
              <button
                type="button"
                onClick={() => setSelectedRecord(null)}
              >
                Close
              </button>
            </div>

          </div>
        </div>
      )}

      {/* DISCLAIMER */}

      <div className="anomaly-disclaimer">
        <AlertTriangle size={17} />
        <p>
          Anomaly candidates indicate unusual price observations.
          They are not confirmed data errors. Review market context
          before making data-quality decisions.
        </p>
      </div>

    </section>
  );
}
