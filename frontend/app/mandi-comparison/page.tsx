
import DashboardLayout from "../../components/layout/DashboardLayout";
import MandiComparison from "../../components/mandi/MandiComparison";

export default function MandiComparisonPage() {
  return (
    <DashboardLayout>
      <div className="page-container">
        <div className="page-header">
          <div>
            <h1>Mandi Comparison</h1>
            <p>
              Compare agricultural commodity prices across
              different markets.
            </p>
          </div>
        </div>

        <MandiComparison />
      </div>
    </DashboardLayout>
  );
}
