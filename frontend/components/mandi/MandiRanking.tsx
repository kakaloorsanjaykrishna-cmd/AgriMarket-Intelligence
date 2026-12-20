
"use client";

import { Award, TrendingDown, TrendingUp } from "lucide-react";

import type { MandiComparison } from "../../types/market";
import { formatCurrency, formatNumber } from "../../utils/formatCurrency";

interface MandiRankingProps {
  data: MandiComparison[];
}

export default function MandiRanking({ data }: MandiRankingProps) {
  if (!data || data.length === 0) return null;

  // Rank markets using their average recorded prices.
  const validMarkets = data.filter(
    (item) =>
      Number.isFinite(Number(item.average_price)) &&
      Number(item.average_price) > 0
  );

  if (validMarkets.length === 0) return null;

  const sortedMarkets = [...validMarkets].sort(
    (a, b) => Number(a.average_price) - Number(b.average_price)
  );

  const cheapest = sortedMarkets[0];
  const expensive = sortedMarkets[sortedMarkets.length - 1];

  const cards = [
    {
      title: "Lowest Average Price",
      item: cheapest,
      icon: TrendingDown,
      className: "ranking-cheapest",
    },
    {
      title: "Highest Average Price",
      item: expensive,
      icon: TrendingUp,
      className: "ranking-expensive",
    },
  ];

  return (
    <section className="mandi-ranking-grid">
      {cards.map((card) => {
        const Icon = card.icon;

        return (
          <article
            className={`ranking-card ${card.className}`}
            key={card.title}
          >
            <div className="ranking-card-heading">
              <Icon size={19} />
              <span>{card.title}</span>
            </div>

            <h3>{card.item.market}</h3>

            <strong>
              {formatCurrency(Number(card.item.average_price))}
            </strong>

            <p>
              {card.item.district}, {card.item.state}
            </p>

            <div className="ranking-card-footer">
              <span>
                <Award size={13} />
                {formatNumber(Number(card.item.record_count))} records
              </span>
            </div>
          </article>
        );
      })}
    </section>
  );
}
