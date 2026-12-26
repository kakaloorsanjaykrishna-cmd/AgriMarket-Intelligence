# 🌾 AgriMarket Intelligence

### AI-Powered Agricultural Market Intelligence & Price Forecasting Platform

<p align="center">
  <strong>Transforming Agricultural Market Data into Actionable Intelligence</strong>
</p>

<p align="center">
  <a href="https://github.com/kakaloorsanjaykrishna-cmd/AgriMarket-Intelligence">GitHub Repository</a>
</p>

---

## 📌 Overview

**AgriMarket Intelligence** is an AI-powered agricultural market intelligence platform designed to monitor commodity prices, analyze historical market trends, forecast agricultural prices, and identify unusual market behavior.

The platform integrates data engineering, machine learning, predictive analytics, and an interactive web dashboard to transform agricultural datasets into meaningful market insights.

## 🎯 Key Objectives

- Monitor agricultural commodity prices.
- Analyze historical commodity market trends.
- Develop predictive agricultural price forecasting capabilities.
- Detect unusual market movements using anomaly detection.
- Transform raw agricultural datasets into analytical insights.
- Present market intelligence through an interactive dashboard.

## ✨ Core Features

### 1. Commodity Market Intelligence
- Commodity price monitoring.
- Historical market data analysis.
- Market trend analysis.
- Commodity-level analytics.

### 2. AI-Based Price Forecasting
- Machine learning-based forecasting workflows.
- Historical price analysis.
- Predictive analytics.
- Forecast visualization.

### 3. Anomaly Detection
- Identify unusual commodity price patterns.
- Analyze classified anomalies.
- Process anomaly reports.
- Support market risk analysis.

### 4. Interactive Analytics Dashboard
- Dashboard statistics.
- Commodity summary cards.
- Price trend visualizations.
- Analytics-driven insights.

### 5. Data Engineering
- Agricultural data processing.
- Data preprocessing and transformation.
- Processed dataset management.
- Analytical data pipelines.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Frontend | Next.js, React.js |
| Programming Language | TypeScript |
| Styling | CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Data Processing | Pandas, NumPy |
| Machine Learning | Python ML ecosystem |
| API Integration | Axios, REST APIs |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| API Documentation | Swagger / OpenAPI |
| Version Control | Git, GitHub |

## 🏗️ System Architecture

```text
                 AGRIMARKET INTELLIGENCE
                           |
             +-------------+-------------+
             |                           |
        NEXT.JS FRONTEND             FASTAPI BACKEND
           PORT 3000                   PORT 8000
             |                           |
             |                       API ROUTERS
             |                           |
             |              +------------+------------+
             |              |            |            |
             |          Analytics    Market Data   Forecasting
             |              |            |            |
             |              +------------+------------+
             |                           |
             |                    DATA ENGINEERING
             |                           |
             |                    MACHINE LEARNING
             |                           |
             |                      POSTGRESQL
             |                           |
             +------- REST API ----------+
                           |
                   ANALYTICS DASHBOARD
```

## 📂 Repository Structure

```text
AgriMarket-Intelligence/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── main.py
│   └── alembic/
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── services/
│   └── public/
│
├── data/
│   └── processed/
│
├── data-engineering/
├── docs/
├── ml/
├── models/
│   └── xgboost/
├── reports/
│   └── model_evaluation/
├── scripts/
├── .gitignore
├── requirements.txt
└── README.md
```

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.11
- Node.js and npm
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/kakaloorsanjaykrishna-cmd/AgriMarket-Intelligence.git
cd AgriMarket-Intelligence
```

### 2. Backend Configuration

Create a virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Configure `backend/.env`:

```env
PROJECT_NAME=AgriMarket Intelligence
API_V1_PREFIX=/api/v1
DATABASE_URL=postgresql://USERNAME:PASSWORD@localhost:5432/DATABASE_NAME
```

Replace the database placeholders with your PostgreSQL configuration.

### 3. Run the Backend

```powershell
cd backend
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 4. Frontend Configuration

Open a separate terminal:

```powershell
cd frontend
npm install
```

Configure `.env.local`:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000/api/v1
```

### 5. Run the Frontend

```powershell
npm run dev -- --port 3000
```

Frontend:

`http://localhost:3000`

## 🔌 API Integration

The frontend communicates with the FastAPI backend using Axios and REST APIs.

API prefix:

`/api/v1`

Key analytics routes used by the frontend include:

| Method | Endpoint |
|---|---|
| GET | `/api/v1/analytics/dashboard` |
| GET | `/api/v1/analytics/commodity-summary` |
| GET | `/api/v1/analytics/price-trend` |

For the complete endpoint list, run the backend and visit `/docs`.

## 📊 Data Processing

The project includes a processed anomaly report:

```text
data/processed/anomaly_reports/
    classified_anomalies.parquet
```

The backend uses this processed dataset for anomaly-related functionality.

## 🔮 Future Enhancements

- Advanced commodity price forecasting.
- Real-time agricultural market data integration.
- Explainable AI for predictive analytics.
- Advanced anomaly detection.
- Geographical market intelligence.
- Automated market alerts.
- Advanced analytics and reporting.
- Production monitoring and optimization.

## 👨‍💻 Developer

**Sanjay Krishna**

B.Tech Computer Science and Engineering

GitHub: [kakaloorsanjaykrishna-cmd](https://github.com/kakaloorsanjaykrishna-cmd)

## 📜 License

This project is developed for educational, research, and portfolio purposes. Licensing terms can be added when the project is prepared for public distribution.

---

<p align="center">
  <strong>🌾 AgriMarket Intelligence</strong>
  <br/>
  Turning Agricultural Data into Market Intelligence.
</p>
