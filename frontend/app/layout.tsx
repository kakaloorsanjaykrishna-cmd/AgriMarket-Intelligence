
import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "AgriMarket Intelligence",
    template: "%s | AgriMarket Intelligence",
  },
  description:
    "AI-powered agricultural commodity price analytics, historical market intelligence, mandi comparison and price forecasting for South India.",
  applicationName: "AgriMarket Intelligence",
  keywords: [
    "Agricultural Market Intelligence",
    "Commodity Price Analysis",
    "Mandi Price Comparison",
    "Agricultural Price Forecasting",
    "South India Agriculture",
    "AI Agriculture",
    "Market Analytics",
  ],
  authors: [
    {
      name: "AgriMarket Intelligence",
    },
  ],
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#15803d",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" data-scroll-behavior="smooth">
      <body>{children}</body>
    </html>
  );
}
