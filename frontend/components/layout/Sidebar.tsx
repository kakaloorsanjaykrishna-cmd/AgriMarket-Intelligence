
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import {
  Sprout,
  LayoutDashboard,
  TrendingUp,
  GitCompareArrows,
  BrainCircuit,
  Activity,
  CalendarDays,
  FileText,
  ChevronLeft,
  ChevronRight,
  X,
} from "lucide-react";

interface SidebarProps {
  collapsed: boolean;
  onToggle: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

const navigationGroups = [
  {
    title: "OVERVIEW",
    items: [
      {
        label: "Dashboard",
        href: "/",
        icon: LayoutDashboard,
      },
    ],
  },
  {
    title: "MARKET INTELLIGENCE",
    items: [
      {
        label: "Price Analysis",
        href: "/price-analysis",
        icon: TrendingUp,
      },
      {
        label: "Mandi Comparison",
        href: "/mandi-comparison",
        icon: GitCompareArrows,
      },
      {
        label: "Forecasting",
        href: "/forecasting",
        icon: BrainCircuit,
      },
    ],
  },
  {
    title: "ADVANCED ANALYTICS",
    items: [
      {
        label: "Anomaly Detection",
        href: "/anomaly-detection",
        icon: Activity,
      },
      {
        label: "Seasonal Analysis",
        href: "/seasonal-analysis",
        icon: CalendarDays,
      },
      {
        label: "Reports",
        href: "/reports",
        icon: FileText,
      },
    ],
  },
];

export default function Sidebar({
  collapsed,
  onToggle,
  mobileOpen,
  onCloseMobile,
}: SidebarProps) {
  const pathname = usePathname();

  return (
    <>
      {mobileOpen && (
        <button
          type="button"
          className="sidebar-mobile-overlay"
          onClick={onCloseMobile}
          aria-label="Close navigation overlay"
          tabIndex={-1}
        />
      )}

      <aside
        id="main-sidebar"
        className={[
          "sidebar",
          collapsed ? "sidebar-collapsed" : "",
          mobileOpen ? "sidebar-mobile-open" : "",
        ]
          .filter(Boolean)
          .join(" ")}
        aria-label="Main navigation"
      >
        {/* BRAND */}
        <div className="sidebar-header">
          <Link
            href="/"
            className="sidebar-brand-link"
            onClick={onCloseMobile}
            aria-label="AgriMarket Intelligence home"
          >
            <div className="sidebar-logo">
              <Sprout size={25} />
            </div>

            {!collapsed && (
              <div className="sidebar-brand-content">
                <span className="sidebar-brand">
                  AgriMarket
                </span>

                <span className="sidebar-brand-subtitle">
                  INTELLIGENCE
                </span>
              </div>
            )}
          </Link>

          <button
            type="button"
            className="sidebar-mobile-close"
            onClick={onCloseMobile}
            aria-label="Close sidebar"
          >
            <X size={19} />
          </button>
        </div>

        {/* NAVIGATION */}
        <nav
          className="sidebar-navigation"
          aria-label="Dashboard sections"
        >
          {navigationGroups.map((group) => (
            <div
              className="sidebar-group"
              key={group.title}
            >
              {!collapsed && (
                <p className="sidebar-group-title">
                  {group.title}
                </p>
              )}

              <div className="sidebar-nav">
                {group.items.map((item) => {
                  const Icon = item.icon;

                  const active =
                    pathname === item.href ||
                    (item.href !== "/" &&
                      pathname.startsWith(`${item.href}/`));

                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={onCloseMobile}
                      title={collapsed ? item.label : undefined}
                      aria-current={
                        active ? "page" : undefined
                      }
                      className={[
                        "sidebar-link",
                        active ? "active" : "",
                      ]
                        .filter(Boolean)
                        .join(" ")}
                    >
                      <Icon
                        size={19}
                        strokeWidth={1.9}
                      />

                      {!collapsed && (
                        <span>{item.label}</span>
                      )}
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        {/* SIDEBAR FOOTER */}
        <div className="sidebar-bottom">
          {!collapsed && (
            <div className="sidebar-message">
              <Sprout size={22} />

              <p>
                Smarter agriculture.
                <br />
                Better decisions.
              </p>
            </div>
          )}

          <button
            type="button"
            className="sidebar-collapse-button"
            onClick={onToggle}
            aria-label={
              collapsed
                ? "Expand sidebar"
                : "Collapse sidebar"
            }
            aria-expanded={!collapsed}
            title={
              collapsed
                ? "Expand sidebar"
                : "Collapse sidebar"
            }
          >
            {collapsed ? (
              <ChevronRight size={18} />
            ) : (
              <ChevronLeft size={18} />
            )}

            {!collapsed && (
              <span>Collapse sidebar</span>
            )}
          </button>
        </div>
      </aside>
    </>
  );
}
