
import { LucideIcon, TrendingDown, TrendingUp } from "lucide-react";

interface StatCardProps {
  title: string;
  value: string | number;
  description?: string;
  icon: LucideIcon;
  trend?: number;
  trendLabel?: string;
}

export default function StatCard({
  title,
  value,
  description,
  icon: Icon,
  trend,
  trendLabel,
}: StatCardProps) {
  const hasTrend = typeof trend === "number";

  return (
    <article className="common-stat-card">
      <div className="common-stat-top">
        <span className="common-stat-title">{title}</span>

        <div className="common-stat-icon">
          <Icon size={21} />
        </div>
      </div>

      <h2 className="common-stat-value">
        {typeof value === "number"
          ? value.toLocaleString("en-IN")
          : value}
      </h2>

      <div className="common-stat-bottom">
        {hasTrend && (
          <span
            className={`common-stat-trend ${
              trend >= 0 ? "trend-positive" : "trend-negative"
            }`}
          >
            {trend >= 0 ? (
              <TrendingUp size={14} />
            ) : (
              <TrendingDown size={14} />
            )}
            {Math.abs(trend).toFixed(2)}%
          </span>
        )}

        {trendLabel && (
          <span className="common-stat-trend-label">
            {trendLabel}
          </span>
        )}

        {description && !trendLabel && (
          <span className="common-stat-description">
            {description}
          </span>
        )}
      </div>
    </article>
  );
}
