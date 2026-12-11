# 🏢 Agentic FacilityOps AI Platform

### AI-Powered Building Operations & Facility Intelligence System

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/React-149ECA?style=for-the-badge&logo=react&logoColor=white" />
  <img src="https://img.shields.io/badge/Vite-F59E0B?style=for-the-badge&logo=vite&logoColor=white" />
  <img src="https://img.shields.io/badge/SQLite-34495E?style=for-the-badge&logo=sqlite&logoColor=white" />
  <img src="https://img.shields.io/badge/GitHub-252525?style=for-the-badge&logo=github&logoColor=white" />
</p>

<p align="center">
  <b>An intelligent facility operations platform that brings multiple AI-inspired agents together to monitor, analyze and optimize building operations.</b>
</p>

---

## 📌 Project Overview

Large facilities such as corporate offices, IT parks, universities and hospitals generate significant operational data from utility meters, HVAC systems, access-control systems, maintenance logs and occupancy monitoring.

Facility managers often face challenges such as:

- Rising energy and operational costs
- Delayed equipment maintenance
- Inefficient space utilization
- Security incidents
- Limited operational visibility

**FacilityOps AI Platform** is designed to address these challenges through a centralized, multi-agent facility management application.

The platform combines operational monitoring, predictive analytics, rule-based anomaly detection, recommendations and cross-agent intelligence to support better facility management decisions.

## ✨ Key Features

- 🤖 Multi-agent facility operations management
- ⚡ Energy and utility consumption monitoring
- 🔧 Equipment health and maintenance tracking
- 👥 Occupancy and space utilization analytics
- 🔒 Security event and access monitoring
- 💰 Operational cost and vendor optimization
- 📊 Executive dashboards and facility intelligence
- 🚨 Alerts, notifications and escalation workflows
- 📈 Forecasts and operational recommendations

## 🧩 Platform Modules

### ⚡ 1. Energy Agent

- Monitor electricity, water and gas usage by zone
- Detect unusually high energy readings
- Analyze HVAC efficiency
- Manage lighting schedules
- Generate energy-saving recommendations
- Provide a seven-day demand trend estimate
- Import energy readings through CSV uploads

### 🔧 2. Maintenance Agent

- Equipment registry and lifecycle tracking
- Simulated temperature, vibration, load and runtime telemetry
- Equipment health scores and abnormal behavior alerts
- Preventive maintenance scheduling
- Maintenance work-order creation and updates

### 👥 3. Occupancy Agent

- Room and building occupancy monitoring
- Space utilization analytics
- Floor and room heatmaps
- Overcrowding alerts
- Seven-day occupancy forecasts
- Workspace allocation recommendations
- Access-event audit workflow and visitor movement history
- Occupancy data import through CSV uploads

### 🔒 4. Security Agent

- Access-control event logging
- Unauthorized access alerts
- Simulated CCTV event classification
- Visitor and person movement history
- Security alert management
- Incident investigation and status tracking

### 💰 5. Cost Optimization Agent

- Operational expense tracking
- Category-wise expenditure analysis
- Monthly budget monitoring
- Vendor management
- Cost-saving recommendations
- Resource allocation suggestions
- Illustrative ROI and annual savings reports

### 🧠 6. Facility Analytics & Intelligence Engine

- Cross-agent facility overview
- Facility health score
- Aggregated operational anomalies
- Seven-day energy demand projection
- Cross-agent recommendations
- Decision-support insights

### 📊 7. Dashboard & Reporting Module

- Energy dashboard
- Maintenance dashboard
- Occupancy dashboard
- Security dashboard
- Cost optimization dashboard
- Executive facility analytics dashboard

### 🚨 8. Alert & Automation Module

- Cross-agent anomaly queue
- Notification outbox
- Email, SMS, Teams, Slack and in-app channel labels
- Security incident escalation logging
- Demo maintenance work-order creation

## 🛠️ Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript |
| UI & Charts | CSS, Lucide React, Recharts |
| API Communication | Axios, REST APIs |
| Backend | Python, FastAPI |
| Database | SQLite |
| Testing | Pytest |
| Version Control | Git, GitHub |
| CI | GitHub Actions |

## 📁 Project Structure

```text
Agentic_FacilityOps_AI_Platform/
│
├── .github/
│   └── workflows/
│       └── quality-checks.yml
│
├── backend/
│   ├── app/
│   │   ├── automation.py
│   │   ├── cost.py
│   │   ├── db.py
│   │   ├── intelligence.py
│   │   ├── main.py
│   │   ├── occupancy.py
│   │   ├── security.py
│   │   └── simulator.py
│   │
│   ├── tests/
│   │   └── test_api.py
│   ├── requirements.txt
│   └── requirements-dev.txt
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── Occupancy.jsx
│   │   ├── OperationsHub.jsx
│   │   ├── Security.jsx
│   │   ├── main.jsx
│   │   └── styles.css
│   │
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
├── .gitignore
├── LICENSE
└── README.md
```

## 🚀 Getting Started

### Prerequisites

Install the following before running the project:

- Python 3.13 or compatible Python version
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/Rajeshwari1013/FacilityOps-AI-Operations-Platform.git
cd FacilityOps-AI-Operations-Platform
```

### 2. Start the Backend

Open a terminal:

```powershell
cd backend

python -m venv .venv

.\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt

python -m uvicorn app.main:app --reload --port 8000
```

Backend API:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

### 3. Start the Frontend

Open a second terminal from the project root:

```powershell
cd frontend

npm install

npm run dev
```

Open the Vite URL shown in the terminal, normally:

`http://localhost:5173`

### ⚙️ Environment Configuration

Backend and frontend example environment files are provided:

- `backend/.env.example`
- `frontend/.env.example`

Use these as references for local configuration. Do not commit actual `.env` files or secrets.

## 🔌 API Groups

| API Route | Module |
|---|---|
| `/api/energy/*` | Energy Agent |
| `/api/maintenance/*` | Maintenance Agent |
| `/api/occupancy/*` | Occupancy Agent |
| `/api/security/*` | Security Agent |
| `/api/cost/*` | Cost Optimization |
| `/api/intelligence/*` | Facility Intelligence |
| `/api/automation/*` | Alerts & Automation |

### Important API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/occupancy/visitor-movements` | Visitor movement history |
| GET/POST | `/api/cost/expenses` | Operational expenses |
| GET/POST | `/api/cost/budgets` | Monthly budgets |
| GET/POST | `/api/cost/vendors` | Vendor management |
| GET | `/api/cost/recommendations` | Cost-saving recommendations |
| GET | `/api/cost/roi` | Illustrative ROI estimate |
| GET | `/api/intelligence/overview` | Facility overview |
| GET | `/api/intelligence/anomalies` | Aggregated anomalies |
| GET | `/api/intelligence/forecasts` | Energy trend projection |
| GET | `/api/intelligence/recommendations` | Cross-agent recommendations |
| GET/POST | `/api/automation/notifications` | Notification outbox |
| POST | `/api/automation/escalate` | Record incident escalation |
| GET | `/api/automation/escalations` | Escalation history |
| POST | `/api/automation/maintenance-ticket/{asset_id}` | Demo maintenance work order |

## 🧪 Quality Checks

### Backend Tests

Run from the `backend/` directory:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

### Frontend Production Build

Run from the `frontend/` directory:

```bash
npm install
npm run build
```

### GitHub Actions

The repository includes a GitHub Actions workflow that runs backend tests and the frontend production build for pushes and pull requests to `main`.

Check the **Actions** tab to review workflow results.

## ⚠️ Demo & Production Limitations

This repository currently represents a demonstration application.

- Sensor readings and equipment telemetry are simulated or seeded sample data.
- Occupancy readings and access events are simulated or manually recorded.
- CCTV event classifications are simulated; no live CCTV stream is connected.
- No physical IoT devices, badge readers or door controllers are connected.
- Email, SMS, Microsoft Teams and Slack notifications are simulated; no external messages are delivered.
- Forecasts, anomaly rules, facility health scores and ROI values use explainable demo heuristics. They are not validated production AI models.
- The application currently has no production authentication or role-based access control.
- Development CORS settings and local SQLite storage must be reviewed before deployment.

**Before production deployment:** implement authentication and authorization, secure secret management, production CORS settings, audit controls, validated integrations, monitoring and deployment hardening.

## 🔮 Future Enhancements

- Live IoT sensor integrations
- Real-time building management system connectivity
- Production-grade predictive maintenance models
- Automated email and SMS notifications
- Microsoft Teams and Slack integrations
- Role-based access control
- Cloud database and deployment
- Advanced AI-powered facility recommendations

## 👩‍💻 Author

**Rajeshwari Handge**

GitHub: [@Rajeshwari1013](https://github.com/Rajeshwari1013)

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

<p align="center">
  🏢 <b>FacilityOps AI Platform</b><br/>
  <i>Smarter Facilities. Better Operations. Intelligent Decisions.</i>
</p>