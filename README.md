# Agentic FacilityOps AI Platform — Milestones 1–8

A single integrated FacilityOps demo application built with **React + Vite**, **FastAPI**, **SQLite**, **Axios**, **Recharts**, and **Lucide React**. It combines energy, maintenance, occupancy, security, cost optimization, facility intelligence, dashboards, and alert/automation workflows.

**Demo/integration boundary:** sensor readings, CCTV detections, occupancy readings, vendor/budget data, and external notifications are simulated or seeded sample data. No physical IoT devices, badge readers, CCTV streams, email/SMS gateways, Microsoft Teams, or Slack workspaces are connected. Forecasts, anomaly rules, facility-health scores, and ROI values are explainable demo heuristics—not validated production AI models.

## Modules

### 1. Energy Agent
- Monitor electricity, water and gas usage by zone
- Detect unusually high energy readings
- Analyze HVAC efficiency
- Manage and optimize lighting schedules
- Generate energy-saving recommendations
- Provide a seven-day demand trend estimate

### 2. Maintenance Agent
- Equipment registry and lifecycle fields
- Simulated temperature, vibration, load and runtime telemetry
- Rule-based equipment health score and abnormal behavior alerts
- Preventive maintenance schedule
- Create, assign and update maintenance work orders

### 3. Occupancy Agent
- Room/building occupancy monitoring and utilization analytics
- Floor and room heatmap, overcrowding alerts and seven-day building-level occupancy forecast
- Workspace allocation recommendations based on current available capacity
- Access-event audit workflow with granted/denied decisions
- Denied access creates an occupancy security alert
- Visitor movement history includes visitor labels (case-insensitive) and VIS- badge references
- Occupancy API router and database initialization are registered once during backend startup

### 4. Security Agent
- Access-control event logging and unauthorized access alerts
- Simulated CCTV event classification (motion, tailgating, loitering, restricted-zone presence, unattended object)
- Visitor/person movement history
- Security alert queue and incident investigation with assignment, notes and status

### 5. Cost Optimization Agent
- Operational expense register and category tracking
- Monthly budgets and budget compliance calculations
- Vendor register, service, monthly cost, rating and active status
- Cost-saving recommendations and resource-allocation suggestions
- Illustrative annual savings and ROI report

### 6. Facility Analytics & Intelligence Engine
- Cross-agent facility overview and facility-health score
- Aggregate energy, maintenance, occupancy, security and cost signals
- Rule-based anomaly queue
- Seven-day energy demand projection
- Decision-support recommendations

### 7. Dashboard & Reporting Module
- Energy dashboard
- Maintenance dashboard
- Occupancy dashboard
- Security dashboard
- Cost optimization dashboard
- Executive facility analytics dashboard

### 8. Alert & Automation Module
- Cross-agent anomaly queue
- Notification outbox with Email, SMS, Teams, Slack and in-app channel labels
- Escalation logging for security incidents
- Demo maintenance work-order creation endpoint
- External notifications are queued as simulated; no external delivery is performed

## Run on Windows

### Backend

```powershell
cd backend
python -m venv .venv
.\venv\Scripts\Activate.ps1    
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

API docs: `http://127.0.0.1:8000/docs`

Optional backend configuration: copy `backend/.env.example` as a reference and set `FACILITYOPS_CORS_ORIGINS` / `FACILITYOPS_DB_PATH` in your shell or deployment environment. The API defaults to local Vite origins and a SQLite file under `backend/`.

### Frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`).

Optional frontend configuration: copy `frontend/.env.example` to `frontend/.env` and set `VITE_API_BASE_URL` to the backend origin. Do not commit local `.env` files.

## API groups

- `/api/energy/*`
- `/api/maintenance/*`
- `/api/occupancy/*`
- `/api/security/*`
- `/api/cost/*`
- `/api/intelligence/*`
- `/api/automation/*`

Important new endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/occupancy/visitor-movements` | Visitor movement audit history |
| GET/POST | `/api/cost/expenses` | List and record operational expenses |
| GET/POST | `/api/cost/budgets` | Review and save monthly budgets |
| GET/POST | `/api/cost/vendors` | Vendor register |
| PATCH | `/api/cost/vendors/{vendor_id}` | Update vendor active state and cost |
| GET | `/api/cost/recommendations` | Cost-saving recommendations |
| GET | `/api/cost/roi` | Illustrative ROI estimate |
| GET | `/api/intelligence/overview` | Cross-agent facility overview and health score |
| GET | `/api/intelligence/anomalies` | Aggregated anomaly list |
| GET | `/api/intelligence/forecasts` | Seven-day energy trend projection |
| GET | `/api/intelligence/recommendations` | Cross-agent recommendations |
| GET/POST | `/api/automation/notifications` | Notification outbox |
| POST | `/api/automation/escalate` | Log security incident escalation |
| GET | `/api/automation/escalations` | Escalation history |
| POST | `/api/automation/maintenance-ticket/{asset_id}` | Create a demo maintenance work order |

## Quality checks

Backend API tests (from `backend/`):

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

Frontend production build (from `frontend/`):

```powershell
npm install
npm run build
```

GitHub Actions runs the backend tests and frontend build for pushes and pull requests to `main`. The CI workflow is a repeatable check; a green run should be obtained on GitHub before describing the repository as build-verified.

## Data and security notes

- SQLite database is created at `backend/app/energy_facility.db` on first backend startup.
- Seeded data is for demonstration; do not interpret it as live facility measurements.
- The demo currently has permissive development CORS and no user authentication/RBAC. Do not expose it publicly without adding authentication, authorization, input/audit hardening, secrets management, and production CORS settings.
- ROI recommendations and facility health score are illustrative heuristics. Validate costs, budgets, vendor contracts, and operational assumptions before making real decisions.

## Demo and production boundaries

Occupancy readings and access events are simulated/manual records. This module does not connect to physical occupancy sensors, badge readers, door controllers, or CCTV. Forecasts use a transparent moving-average trend and should not be treated as a validated predictive model.
