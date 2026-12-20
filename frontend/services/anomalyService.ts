
import api from "./api";

export interface AnomalyRecord {
  id: number;
  state: string;
  district: string;
  market: string;
  commodity: string;
  arrival_date: string;
  actual_price: number;
  expected_price: number;
  deviation_percentage: number | null;
  severity: "High" | "Medium" | "Low";
  anomaly_type: string;
  spike_ratio: number;
  price_range_valid: boolean;
  explanation: string;
}

export interface AnomalySummary {
  total_records: number;
  extreme_isolated_spikes: number;
  moderate_isolated_spikes: number;
  other_records: number;
  classification: string;
  data_source: string;
}

export interface AnomalyFilters {
  states: string[];
  commodities: string[];
  anomaly_types: string[];
}

// Fetch anomaly records
export const getAnomalies = async (): Promise<AnomalyRecord[]> => {
  const response = await api.get<AnomalyRecord[]>("/anomalies/");
  return response.data;
};

// Fetch anomaly summary
export const getAnomalySummary = async (): Promise<AnomalySummary> => {
  const response = await api.get<AnomalySummary>("/anomalies/summary");
  return response.data;
};

// Fetch available filters
export const getAnomalyFilters = async (): Promise<AnomalyFilters> => {
  const response = await api.get<AnomalyFilters>("/anomalies/filters");
  return response.data;
};
