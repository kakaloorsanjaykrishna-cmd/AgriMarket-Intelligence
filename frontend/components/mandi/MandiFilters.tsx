
"use client";

interface MandiFiltersProps {
  commodity: string;
  state: string;
  onCommodityChange: (value: string) => void;
  onStateChange: (value: string) => void;
}

const commodities = [
  "Tomato",
  "Onion",
  "Potato",
  "Paddy",
  "Groundnut",
];

const states = [
  "Andhra Pradesh",
  "Telangana",
  "Karnataka",
  "Tamil Nadu",
];

export default function MandiFilters({
  commodity,
  state,
  onCommodityChange,
  onStateChange,
}: MandiFiltersProps) {
  return (
    <section className="mandi-filters">
      <div className="mandi-filter-field">
        <label htmlFor="mandi-commodity">Commodity</label>
        <select
          id="mandi-commodity"
          value={commodity}
          onChange={(event) => onCommodityChange(event.target.value)}
        >
          {commodities.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
      </div>

      <div className="mandi-filter-field">
        <label htmlFor="mandi-state">State</label>
        <select
          id="mandi-state"
          value={state}
          onChange={(event) => onStateChange(event.target.value)}
        >
          <option value="">All South Indian States</option>
          {states.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>
      </div>

      <div className="mandi-window-label">
        <span>Comparison period</span>
        <strong>Last 90 days of available data</strong>
      </div>
    </section>
  );
}
