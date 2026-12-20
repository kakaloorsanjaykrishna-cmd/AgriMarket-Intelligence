
import api from "./api";

export interface ReportRequest {
  report_type: "price_analysis" | "mandi_comparison" | "forecast";
  commodity: string;
  state?: string;
  start_date?: string;
  end_date?: string;
  format: "csv" | "xlsx" | "pdf";
}

export const downloadReport = async (
  payload: ReportRequest
): Promise<Blob> => {
  const response = await api.post(
    "/reports/export",
    payload,
    {
      responseType: "blob",
    }
  );

  return response.data;
};
