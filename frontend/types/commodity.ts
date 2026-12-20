export interface CommoditySummary {
  commodity: string;
  average_price: number;
  minimum_price: number;
  maximum_price: number;
  latest_price: number;
  total_records: number;
}

export type CommodityName =
  | "Tomato"
  | "Onion"
  | "Potato"
  | "Paddy"
  | "Groundnut";