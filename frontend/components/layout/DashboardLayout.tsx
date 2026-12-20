
"use client";

import { useState, type ReactNode } from "react";

import Sidebar from "./Sidebar";
import Header from "./Header";
import Footer from "./Footer";

interface DashboardLayoutProps {
  children: ReactNode;
}

export default function DashboardLayout({
  children,
}: DashboardLayoutProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const toggleSidebar = () => {
    setCollapsed((previous) => !previous);
  };

  return (
    <div
      className={[
        "dashboard-shell",
        collapsed ? "sidebar-is-collapsed" : "",
      ].filter(Boolean).join(" ")}
    >
      <Sidebar
        collapsed={collapsed}
        onToggle={toggleSidebar}
        mobileOpen={mobileOpen}
        onCloseMobile={() => setMobileOpen(false)}
      />

      <div className="dashboard-main">
        <Header onMenuClick={() => setMobileOpen(true)} />

        <main className="dashboard-content">
          {children}
        </main>

        <Footer />
      </div>
    </div>
  );
}
