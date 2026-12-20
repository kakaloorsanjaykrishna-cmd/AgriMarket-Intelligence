
"use client";

import { useCallback, useEffect, useState } from "react";

import DashboardLayout from "../../components/layout/DashboardLayout";
import AnomalyOverview from "../../components/anomaly/AnomalyOverview";

import {
  getAnomalies,
  type AnomalyRecord,
} from "../../services/anomalyService";

export default function AnomalyDetectionPage() {
  const [anomalies, setAnomalies] = useState<AnomalyRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnomalies = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);

      const records = await getAnomalies();

      setAnomalies(records);
    } catch (err) {
      console.error("Failed to load anomaly records:", err);

      setError(
        "Unable to load anomaly records. Please check whether the backend is running and try again."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAnomalies();
  }, [loadAnomalies]);

  return (
    <DashboardLayout>
      <div className="page-container">
        <div className="page-header">
          <div>
            <h1>Anomaly Detection</h1>
            <p>
              Identify unusual agricultural commodity price movements
              and market anomalies.
            </p>
          </div>
        </div>

        <AnomalyOverview
          data={anomalies}
          loading={loading}
          error={error}
          onRefresh={loadAnomalies}
        />
      </div>
    </DashboardLayout>
  );
}
