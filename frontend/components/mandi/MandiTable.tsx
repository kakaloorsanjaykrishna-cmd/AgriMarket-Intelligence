
"use client";

import type { MandiComparison } from "../../types/market";
import { formatCurrency, formatNumber } from "../../utils/formatCurrency";

interface MandiTableProps {
  data: MandiComparison[];
}

export default function MandiTable({ data }: MandiTableProps) {
  if (!data || data.length === 0) return null;

  return (
    <section className="mandi-table-section">
      <div className="mandi-table-heading">
        <div>
          <h3>Market Comparison Details</h3>
          <p>
            Average, minimum and maximum recorded prices across markets.
          </p>
        </div>

        <span>{data.length} markets</span>
      </div>

      <div className="table-responsive">
        <table className="mandi-table">
          <thead>
            <tr>
              <th>Market</th>
              <th>District</th>
              <th>Average Price</th>
              <th>Minimum Price</th>
              <th>Maximum Price</th>
              <th>Records</th>
            </tr>
          </thead>

          <tbody>
            {data.map((item, index) => (
              <tr key={`${item.market}-${item.district}-${index}`}>
                <td className="market-name">
                  {item.market}
                </td>

                <td>{item.district}</td>

                <td className="market-price">
                  {formatCurrency(Number(item.average_price))}
                </td>

                <td>
                  {formatCurrency(Number(item.minimum_price))}
                </td>

                <td>
                  {formatCurrency(Number(item.maximum_price))}
                </td>

                <td>
                  {formatNumber(Number(item.record_count))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
