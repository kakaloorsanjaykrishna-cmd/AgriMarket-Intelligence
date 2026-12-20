
import DashboardLayout from "../../components/layout/DashboardLayout";
import PriceTrendChart from "../../components/charts/PriceTrendChart";

export default function PriceAnalysisPage() {
  return (
    <DashboardLayout>
      <main className="page-container">
        <div className="page-header">
          <div>
            <h1>Price Analysis</h1>
            <p>
              Explore historical agricultural commodity
              price movements across South India.
            </p>
          </div>
        </div>

        <section className="content-card">
          <PriceTrendChart />
        </section>

        <p className="price-analysis-disclaimer">
          Historical prices are shown in ₹ per quintal.
          This dataset is not a live market feed.
          Historical price movements do not guarantee
          future market prices.
        </p>
      </main>
    </DashboardLayout>
  );
}
