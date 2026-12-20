
import DashboardLayout from "../../components/layout/DashboardLayout";
import DashboardStats from "../../components/dashboard/DashboardStats";
import CommodityCards from "../../components/dashboard/CommodityCards";
import PriceTrendChart from "../../components/PriceTrendChart";

export default function DashboardPage() {
  return (
    <DashboardLayout>
      <div className="page-container">
        <section className="page-header">
          <div>
            <h1 className="page-title">Market Intelligence</h1>
            <p className="page-description">
              Agricultural commodity price analytics and market
              decision support for South India.
            </p>
          </div>
        </section>

        <div className="data-freshness-notice">
          Historical dataset. Latest available matching record:
          {" "}20 April 2026. This is not a live market feed.
        </div>

        <DashboardStats />

        <div className="dashboard-section">
          <CommodityCards />
        </div>

        <div className="dashboard-section">
          <PriceTrendChart />
        </div>
      </div>
    </DashboardLayout>
  );
}
