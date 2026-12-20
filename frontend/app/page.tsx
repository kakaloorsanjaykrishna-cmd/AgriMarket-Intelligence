
import Link from "next/link";

const features = [
  {
    icon: "📈",
    title: "Price Analytics",
    description:
      "Explore historical agricultural commodity price movements and market trends.",
  },
  {
    icon: "🏪",
    title: "Mandi Comparison",
    description:
      "Compare agricultural commodity prices across different markets.",
  },
  {
    icon: "🤖",
    title: "AI Price Forecasting",
    description:
      "Evaluate historical forecasts and machine learning model performance.",
  },
  {
    icon: "🔍",
    title: "Anomaly Detection",
    description:
      "Identify unusual price observations and potential market anomalies.",
  },
  {
    icon: "📅",
    title: "Seasonal Analysis",
    description:
      "Understand monthly and yearly commodity price patterns.",
  },
  {
    icon: "📊",
    title: "Market Reports",
    description:
      "Generate market intelligence reports and export results.",
  },
];

export default function HomePage() {
  return (
    <main style={{ color: "#172033", background: "#ffffff" }}>
      <nav style={navStyle}>
        <Link href="/" style={brandStyle}>
          🌱 AgriMarket Intelligence
        </Link>

        <div style={{ display: "flex", gap: 24, alignItems: "center" }}>
          <a href="#features" style={navLink}>Features</a>
          <a href="#about" style={navLink}>About</a>
          <Link href="/dashboard" style={buttonStyle}>
            Open Dashboard →
          </Link>
        </div>
      </nav>

      <section style={heroStyle}>
        <div style={{ maxWidth: 850 }}>
          <p style={{ color: "#bbf7d0", fontWeight: 700 }}>
            AGRICULTURAL MARKET INTELLIGENCE PLATFORM
          </p>

          <h1 style={{
            fontSize: "clamp(36px, 6vw, 60px)",
            lineHeight: 1.15,
            margin: "22px 0",
          }}>
            Smarter Insights for a
            <br />
            <span style={{ color: "#86efac" }}>
              Better Agricultural Future
            </span>
          </h1>

          <p style={{
            fontSize: 18,
            lineHeight: 1.8,
            color: "#e2e8f0",
            maxWidth: 700,
          }}>
            Transform historical agricultural market data into
            meaningful insights through price analytics, market
            comparisons, anomaly detection and forecasting evaluation.
          </p>

          <div style={{
            display: "flex",
            gap: 14,
            flexWrap: "wrap",
            marginTop: 30,
          }}>
            <Link href="/dashboard" style={heroButton}>
              Explore Dashboard →
            </Link>

            <a href="#features" style={outlineButton}>
              Discover Features
            </a>
          </div>
        </div>
      </section>

      <section id="features" style={sectionStyle}>
        <div style={{ textAlign: "center", marginBottom: 38 }}>
          <h2 style={{ fontSize: 32 }}>
            Agricultural Intelligence Tools
          </h2>
          <p style={{ color: "#718096", marginTop: 12 }}>
            Everything you need to explore historical market information.
          </p>
        </div>

        <div style={featureGrid}>
          {features.map((feature) => (
            <article key={feature.title} style={featureCard}>
              <div style={{ fontSize: 32 }}>{feature.icon}</div>
              <h3 style={{ margin: "16px 0 10px" }}>
                {feature.title}
              </h3>
              <p style={{ color: "#718096", lineHeight: 1.7 }}>
                {feature.description}
              </p>
            </article>
          ))}
        </div>
      </section>

      <section id="about" style={aboutStyle}>
        <h2 style={{ fontSize: 30 }}>
          Data-Driven Agricultural Decisions
        </h2>
        <p style={{
          maxWidth: 800,
          margin: "18px auto 0",
          lineHeight: 1.8,
          color: "#64748b",
        }}>
          AgriMarket Intelligence is an agricultural market analytics
          platform focused on historical commodity price data across
          Andhra Pradesh, Telangana, Karnataka and Tamil Nadu.
          It helps users understand market behaviour and evaluate
          analytical models.
        </p>

        <div style={statsGrid}>
          {[
            ["2.58M+", "Historical Records"],
            ["1,453", "Markets"],
            ["4", "States"],
            ["5", "Commodities"],
          ].map(([value, label]) => (
            <div key={label}>
              <h3 style={{ color: "#16834a", fontSize: 30 }}>
                {value}
              </h3>
              <p style={{ color: "#718096" }}>{label}</p>
            </div>
          ))}
        </div>

        <p style={{ color: "#9ca3af", fontSize: 13, marginTop: 24 }}>
          Historical dataset; latest available matching record date:
          20 April 2026. Not a live market feed.
        </p>

        <Link href="/dashboard" style={{
          ...buttonStyle,
          display: "inline-block",
          marginTop: 28,
        }}>
          Enter Market Intelligence Dashboard →
        </Link>
      </section>

      <footer style={footerStyle}>
        © 2026 AgriMarket Intelligence. All rights reserved.
        <br />
        Agricultural Data Analytics & Market Intelligence
      </footer>
    </main>
  );
}

const navStyle = {
  display: "flex",
  justifyContent: "space-between",
  alignItems: "center",
  padding: "18px 5%",
  borderBottom: "1px solid #e5e7eb",
  flexWrap: "wrap" as const,
  gap: 16,
};

const brandStyle = {
  color: "#116b3b",
  fontWeight: 800,
  fontSize: 21,
  textDecoration: "none",
};

const navLink = {
  color: "#475569",
  textDecoration: "none",
};

const buttonStyle = {
  background: "#16834a",
  color: "#ffffff",
  padding: "12px 20px",
  borderRadius: 8,
  textDecoration: "none",
  fontWeight: 700,
};

const heroStyle = {
  background: "linear-gradient(120deg, #103d2a, #16834a)",
  padding: "100px 8%",
  color: "#ffffff",
};

const heroButton = {
  ...buttonStyle,
  background: "#ffffff",
  color: "#116b3b",
};

const outlineButton = {
  color: "#ffffff",
  border: "1px solid #bbf7d0",
  padding: "12px 20px",
  borderRadius: 8,
  textDecoration: "none",
};

const sectionStyle = {
  padding: "75px 6%",
  background: "#f8fafc",
};

const featureGrid = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
  gap: 22,
};

const featureCard = {
  background: "#ffffff",
  padding: 25,
  borderRadius: 14,
  border: "1px solid #e5e7eb",
};

const aboutStyle = {
  textAlign: "center" as const,
  padding: "75px 6%",
};

const statsGrid = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
  gap: 24,
  maxWidth: 850,
  margin: "45px auto 0",
};

const footerStyle = {
  background: "#102d20",
  color: "#d1d5db",
  padding: 28,
  textAlign: "center" as const,
  lineHeight: 2,
};
