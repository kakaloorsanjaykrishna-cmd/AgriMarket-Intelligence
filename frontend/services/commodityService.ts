
import api from "./api";

export interface CommoditySummary {
  commodity: string;
  average_price: number;
  minimum_price: number;
  maximum_price: number;
  latest_price: number;
  total_records: number;
}

const commodities = [
  "Tomato",
  "Onion",
  "Potato",
  "Paddy",
  "Groundnut",
];

export const getCommoditySummary = async (
  commodity: string
): Promise<CommoditySummary> => {
  const response = await api.get<CommoditySummary>(
    "/analytics/commodity-summary",
    { params: { commodity } }
  );

  return response.data;
};

export const getAllCommoditySummaries = async (): Promise<
  CommoditySummary[]
> => {
  return Promise.all(
    commodities.map((commodity) => getCommoditySummary(commodity))
  );
};
