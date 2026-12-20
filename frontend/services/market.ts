
export interface Market {
  state: string;
  district: string;
  market: string;
}

export interface MandiComparison {
  market: string;
  district: string;
  state: string;
  average_price: number;
  minimum_price: number;
  maximum_price: number;
  record_count: number;
}

export interface MarketFilters {
  state?: string;
  commodity?: string;
}
