
import DashboardLayout from "../../components/layout/DashboardLayout";
import ForecastPanel from "../../components/ForecastPanel";

export default function ForecastingPage() {
  return (
    <DashboardLayout>
      <div className="page-container">
        <div className="page-header">
          <div>
            <h1>AI Price Forecasting</h1>
            <p>
              Forecast agricultural commodity prices using
              available historical market data.
            </p>
          </div>
        </div>

        <ForecastPanel />
      </div>
    </DashboardLayout>
  );
}
