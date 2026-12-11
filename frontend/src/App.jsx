
import React, { useEffect, useRef, useState } from "react";
import Occupancy from "./Occupancy";
import Security from "./Security";
import OperationsHub from "./OperationsHub";
import axios from "axios";

import {
  Activity,
  Zap,
  Droplets,
  Wind,
  Lightbulb,
  LayoutDashboard,
  Wrench,
  Users,
  Shield,
  Wallet,
  Bell,
  RefreshCw,
  Leaf,
  TrendingUp,
  AlertTriangle,
  CheckCircle2,
  Clock3,
  FileUp
} from "lucide-react";

import {
  ResponsiveContainer,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  BarChart,
  Bar,
  LineChart,
  Line
} from "recharts";

const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

const API = `${API_BASE}/api/energy`;

const nav = [
  ["Energy Agent", Zap],
  ["Maintenance Agent", Wrench],
  ["Occupancy Agent", Users],
  ["Security Agent", Shield],
  ["Cost Optimization", Wallet],
  ["Executive Reports", LayoutDashboard],
  ["Alerts", Bell]
];

const energyTabs = [
  "Overview",
  "Consumption",
  "Anomalies",
  "HVAC Analysis",
  "Lighting Schedules",
  "Recommendations",
  "Forecast"
];

const maintenanceTabs = [
  "Maintenance Overview",
  "Assets & Health",
  "Maintenance Alerts",
  "Maintenance Schedule",
  "Work Orders"
];

const money = (n) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0
  }).format(n || 0);

function Card({ title, icon: Icon, children, sub }) {
  return (
    <section className="panel">
      <div className="panel-head">
        <span>{title}</span>
        {Icon && <Icon size={17} />}
      </div>
      {children}
      {sub && <small className="muted">{sub}</small>}
    </section>
  );
}

function Metric({ label, value, unit, icon: Icon, tone, foot }) {
  return (
    <div className={`metric ${tone || ""}`}>
      <div className="metric-top">
        <span>{label}</span>
        <Icon size={18} />
      </div>
      <div className="metric-value">
        {value}
        <small>{unit}</small>
      </div>
      <div className="metric-foot">{foot}</div>
    </div>
  );
}

export default function App() {
  const [tab, setTab] = useState("Overview");

  const [overview, setOverview] = useState({});
  const [readings, setReadings] = useState([]);
  const [anomalies, setAnomalies] = useState([]);
  const [hvac, setHvac] = useState([]);
  const [lighting, setLighting] = useState([]);
  const [recs, setRecs] = useState([]);
  const [forecast, setForecast] = useState([]);

  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState("");
  const [zone, setZone] = useState("All zones");

  // Energy CSV upload state.
  const energyFileInputRef = useRef(null);
  const [uploadingEnergyCSV, setUploadingEnergyCSV] = useState(false);

  const [maintOverview, setMaintOverview] = useState({});
  const [assets, setAssets] = useState([]);
  const [maintAlerts, setMaintAlerts] = useState([]);
  const [schedule, setSchedule] = useState([]);
  const [workOrders, setWorkOrders] = useState([]);

  const [newOrder, setNewOrder] = useState({
    asset_id: 1,
    title: "",
    description: "",
    priority: "Medium",
    assigned_to: "Maintenance Team A",
    due_date: new Date().toISOString().slice(0, 10)
  });

  // Identify the currently selected module.
  const isEnergy = energyTabs.includes(tab);
  const isMaintenance = maintenanceTabs.includes(tab);

  const isOccupancy = tab === "Occupancy Agent";
  const isSecurity = tab === "Security Agent";
  const isCost = tab === "Cost Optimization";
  const isExecutive = tab === "Executive Reports";
  const isAlerts = tab === "Alerts";

  // Only show tabs belonging to the selected module.
  const visibleTabs = isEnergy
    ? energyTabs
    : isMaintenance
      ? maintenanceTabs
      : [];

  // Module heading and description.
  const pageInfo = isEnergy
    ? {
        breadcrumb: "ENERGY AGENT",
        title: "Energy Intelligence",
        description:
          "Monitor utilities, detect wastage and optimize building performance."
      }
    : isMaintenance
      ? {
          breadcrumb: "MAINTENANCE AGENT",
          title: "Predictive Maintenance",
          description:
            "Monitor asset condition, predict service needs and prevent equipment downtime."
        }
      : isOccupancy
        ? {
            breadcrumb: "OCCUPANCY AGENT",
            title: "Occupancy Analytics",
            description:
              "Monitor room occupancy, space utilization, workspace allocation and facility usage."
          }
        : isSecurity
          ? {
              breadcrumb: "SECURITY AGENT",
              title: "Security Operations",
              description:
                "Monitor access events, analyze simulated CCTV activity and investigate security incidents."
            }
          : isCost
            ? {
                breadcrumb: "COST OPTIMIZATION",
                title: "Cost Optimization",
                description:
                  "Track expenditure, vendors, budgets and return on investment."
              }
            : isExecutive
              ? {
                  breadcrumb: "FACILITY INTELLIGENCE",
                  title: "Facility Analytics & Intelligence",
                  description:
                    "Combine facility-wide agent insights, anomalies, forecasts and recommendations."
                }
              : {
                  breadcrumb: "ALERT AUTOMATION",
                  title: "Alerts & Automation",
                  description:
                    "Manage anomaly queues, notification workflows and escalations."
                };

  // Load Energy and Maintenance data.
  const load = async () => {
    setLoading(true);

    try {
      const [
        o,
        r,
        a,
        h,
        l,
        rec,
        f,
        mo,
        ma,
        mal,
        ms,
        mw
      ] = await Promise.all([
        axios.get(API + "/overview"),
        axios.get(API + "/readings?limit=100"),
        axios.get(API + "/anomalies"),
        axios.get(API + "/hvac"),
        axios.get(API + "/lighting"),
        axios.get(API + "/recommendations"),
        axios.get(API + "/forecast"),

        axios.get(`${API_BASE}/api/maintenance/overview`),
        axios.get(`${API_BASE}/api/maintenance/assets`),
        axios.get(`${API_BASE}/api/maintenance/alerts`),
        axios.get(`${API_BASE}/api/maintenance/schedule`),
        axios.get(`${API_BASE}/api/maintenance/work-orders`)
      ]);

      setOverview(o.data);
      setReadings(r.data);
      setAnomalies(a.data);
      setHvac(h.data);
      setLighting(l.data);
      setRecs(rec.data);
      setForecast(f.data);

      setMaintOverview(mo.data);
      setAssets(ma.data);
      setMaintAlerts(mal.data);
      setSchedule(ms.data);
      setWorkOrders(mw.data);
    } catch (e) {
      setNotice(
        "Cannot reach API. Start the FastAPI backend on port 8000."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  // Upload Energy Agent CSV.
  const uploadEnergyCSV = async (file) => {
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".csv")) {
      setNotice("Please select a valid .csv file.");
      if (energyFileInputRef.current) {
        energyFileInputRef.current.value = "";
      }
      return;
    }

    if (file.size === 0) {
      setNotice("The selected CSV file is empty.");
      if (energyFileInputRef.current) {
        energyFileInputRef.current.value = "";
      }
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setNotice("CSV file is too large. Maximum allowed size is 10 MB.");
      if (energyFileInputRef.current) {
        energyFileInputRef.current.value = "";
      }
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    setUploadingEnergyCSV(true);
    setNotice("");

    try {
      const response = await axios.post(
        `${API}/upload-csv`,
        formData
      );

      const importedCount = response.data.records_imported || 0;

      setNotice(
        `Energy CSV uploaded successfully! ${importedCount} records imported. Dashboard data has been refreshed.`
      );

      await load();
    } catch (e) {
      const detail = e.response?.data?.detail;

      let errorMessage = "Energy CSV upload failed. Please check your file.";

      if (typeof detail === "string") {
        errorMessage = detail;
      } else if (detail && typeof detail === "object") {
        if (Array.isArray(detail.errors) && detail.errors.length > 0) {
          errorMessage = detail.errors.join(" ");
        } else if (detail.message) {
          errorMessage = detail.message;
        }
      }

      setNotice(errorMessage);
    } finally {
      setUploadingEnergyCSV(false);

      if (energyFileInputRef.current) {
        energyFileInputRef.current.value = "";
      }
    }
  };

  // Energy simulation.
  const simulate = async () => {
    try {
      await axios.post(API + "/simulate", {
        zone: zone === "All zones" ? null : zone
      });

      setNotice("New simulated IoT meter reading saved.");
      load();
    } catch {
      setNotice("Could not create simulated reading.");
    }
  };

  // Maintenance simulation.
  const simulateAsset = async (id) => {
    try {
      await axios.post(`${API_BASE}/api/maintenance/simulate`, {
        asset_id: id
      });

      setNotice("Simulated asset telemetry saved.");
      load();
    } catch {
      setNotice("Asset telemetry simulation failed.");
    }
  };

  // Create maintenance work order.
  const createOrder = async (e) => {
    e.preventDefault();

    try {
      await axios.post(
        `${API_BASE}/api/maintenance/work-orders`,
        {
          ...newOrder,
          asset_id: Number(newOrder.asset_id)
        }
      );

      setNewOrder((v) => ({
        ...v,
        title: "",
        description: ""
      }));

      setNotice("Maintenance work order created.");
      load();
    } catch {
      setNotice("Could not create work order.");
    }
  };

  // Update work order status.
  const changeOrder = async (id, status) => {
    try {
      await axios.patch(
        `${API_BASE}/api/maintenance/work-orders/${id}?status=${encodeURIComponent(status)}`
      );

      setNotice("Work order updated.");
      load();
    } catch {
      setNotice("Work order update failed.");
    }
  };

  // Optimize lighting.
  const optimize = async () => {
    try {
      const r = await axios.post(API + "/lighting/optimize");

      setNotice(r.data.message);
      load();
    } catch {
      setNotice("Lighting optimization failed.");
    }
  };

  // Save lighting schedule.
  const saveSchedule = async (s) => {
    try {
      await axios.put(`${API}/lighting/${s.id}`, {
        start_time: s.start_time,
        end_time: s.end_time,
        enabled: !!s.enabled,
        occupancy_based: !!s.occupancy_based
      });

      setNotice(`${s.zone} schedule saved.`);
      load();
    } catch {
      setNotice("Schedule update failed.");
    }
  };

  const chartData = [...readings]
    .reverse()
    .slice(-32)
    .map((r) => ({
      time: r.recorded_at.slice(5, 16),
      electricity: r.electricity_kwh,
      water: r.water_l
    }));

  const filtered =
    zone === "All zones"
      ? readings
      : readings.filter((r) => r.zone === zone);

  // Sidebar navigation.
  const navigate = (name) => {
    if (name === "Energy Agent") {
      setTab("Overview");
    } else if (name === "Maintenance Agent") {
      setTab("Maintenance Overview");
    } else {
      setTab(name);
    }
  };

  const isNavSelected = (name) => {
    if (name === "Energy Agent") return isEnergy;
    if (name === "Maintenance Agent") return isMaintenance;
    if (name === "Occupancy Agent") return isOccupancy;
    if (name === "Security Agent") return isSecurity;
    if (name === "Cost Optimization") return isCost;
    if (name === "Executive Reports") return isExecutive;
    if (name === "Alerts") return isAlerts;

    return false;
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Activity size={22} />
          </div>

          <div>
            <b>FacilityOps</b>
            <small>AI OPERATIONS PLATFORM</small>
          </div>
        </div>

        <div className="facility-switch">
          <span className="dot" />
          Smart Facility HQ
          <span className="chevron">⌄</span>
        </div>

        <div className="nav-label">WORKSPACE</div>

        {nav.map(([name, Icon]) => (
          <button
            key={name}
            onClick={() => navigate(name)}
            className={`nav-item ${isNavSelected(name) ? "selected" : ""}`}
          >
            <Icon size={18} />

            {name}

            {name === "Energy Agent" && (
              <span className="nav-live">LIVE</span>
            )}
          </button>
        ))}

        <div className="sidebar-bottom">
          <div className="avatar">FM</div>

          <div>
            <b>Facility Manager</b>
            <small>Operations Admin</small>
          </div>

          <span className="online-dot" />
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <div className="crumb">
              WORKSPACE / <b>{pageInfo.breadcrumb}</b>
            </div>

            <h1>{pageInfo.title}</h1>

            <p>{pageInfo.description}</p>
          </div>

          <div className="top-actions">
            <span className="live-pill">
              <i />
              Live monitoring
            </span>

            <button
              className="icon-btn"
              onClick={load}
              title="Refresh"
            >
              <RefreshCw size={17} />
            </button>

            {isEnergy && (
              <>
                <input
                  ref={energyFileInputRef}
                  type="file"
                  accept=".csv,text/csv"
                  hidden
                  onChange={(e) =>
                    uploadEnergyCSV(e.target.files?.[0])
                  }
                />

                <button
                  className="secondary"
                  type="button"
                  disabled={uploadingEnergyCSV}
                  onClick={() => energyFileInputRef.current?.click()}
                >
                  <FileUp size={16} />
                  {uploadingEnergyCSV ? "Uploading CSV..." : "Upload CSV"}
                </button>

                <button className="primary" onClick={simulate}>
                  <Zap size={16} />
                  Simulate new reading
                </button>
              </>
            )}

            {isMaintenance && (
              <button
                className="primary"
                onClick={() =>
                  assets[0] && simulateAsset(assets[0].id)
                }
              >
                <Activity size={16} />
                Simulate asset data
              </button>
            )}
          </div>
        </header>

        {notice && (
          <div
            className="notice"
            onClick={() => setNotice("")}
          >
            {notice}
            <span>×</span>
          </div>
        )}

        {/* Agent-specific navigation tabs */}
        {visibleTabs.length > 0 && (
          <div className="tabs">
            {visibleTabs.map((t) => (
              <button
                onClick={() => setTab(t)}
                className={tab === t ? "active" : ""}
                key={t}
              >
                {t}
              </button>
            ))}
          </div>
        )}

        {loading ? (
          <div className="loading">
            Loading facility intelligence…
          </div>
        ) : (
          <>
            {/* ENERGY AGENT */}

            {tab === "Overview" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Facility energy overview</h2>
                    <p>
                      Live utility performance across monitored zones
                    </p>
                  </div>

                  <span className="date-tag">
                    <Clock3 size={14} />
                    Updated just now
                  </span>
                </div>

                <div className="metrics">
                  <Metric
                    label="Electricity consumption"
                    value={(overview.electricity_kwh || 0).toLocaleString(
                      "en-IN",
                      { maximumFractionDigits: 0 }
                    )}
                    unit=" kWh"
                    icon={Zap}
                    tone="mint"
                    foot="Current monitoring window"
                  />

                  <Metric
                    label="Water consumption"
                    value={(overview.water_l || 0).toLocaleString(
                      "en-IN",
                      { maximumFractionDigits: 0 }
                    )}
                    unit=" L"
                    icon={Droplets}
                    tone="blue"
                    foot="Current monitoring window"
                  />

                  <Metric
                    label="Estimated cost savings"
                    value={money(overview.estimated_savings_inr)}
                    unit=""
                    icon={TrendingUp}
                    tone="purple"
                    foot="Demo estimate · 8% opportunity"
                  />

                  <Metric
                    label="Energy efficiency score"
                    value={overview.efficiency_score || 0}
                    unit="/100"
                    icon={Leaf}
                    tone="green"
                    foot={`${overview.anomaly_count || 0} high-load readings detected`}
                  />
                </div>

                <div className="grid-two">
                  <Card
                    title="Utility consumption trend"
                    icon={Activity}
                    sub="Meter readings · latest sample"
                  >
                    <div className="chart-legend">
                      <span>
                        <i className="legend-dot teal" />
                        Electricity (kWh)
                      </span>

                      <span>
                        <i className="legend-dot blue" />
                        Water (L)
                      </span>
                    </div>

                    <div className="chart">
                      <ResponsiveContainer width="100%" height="100%">
                        <AreaChart data={chartData}>
                          <defs>
                            <linearGradient
                              id="elec"
                              x1="0"
                              y1="0"
                              x2="0"
                              y2="1"
                            >
                              <stop
                                offset="0%"
                                stopColor="#18b7a2"
                                stopOpacity={0.3}
                              />
                              <stop
                                offset="100%"
                                stopColor="#18b7a2"
                                stopOpacity={0}
                              />
                            </linearGradient>
                          </defs>

                          <CartesianGrid
                            strokeDasharray="3 3"
                            stroke="#20394b"
                          />

                          <XAxis
                            dataKey="time"
                            tick={{ fill: "#8199aa", fontSize: 10 }}
                            axisLine={false}
                            tickLine={false}
                          />

                          <YAxis
                            tick={{ fill: "#8199aa", fontSize: 10 }}
                            axisLine={false}
                            tickLine={false}
                          />

                          <Tooltip
                            contentStyle={{
                              background: "#10283a",
                              border: "1px solid #29465a",
                              borderRadius: 10,
                              color: "#eaf4fa"
                            }}
                          />

                          <Area
                            type="monotone"
                            dataKey="electricity"
                            stroke="#18b7a2"
                            fill="url(#elec)"
                            strokeWidth={2}
                            name="Electricity"
                          />

                          <Line
                            type="monotone"
                            dataKey="water"
                            stroke="#5798e8"
                            strokeWidth={2}
                            dot={false}
                            name="Water"
                          />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>

                  <Card
                    title="Energy distribution by zone"
                    icon={Zap}
                    sub="Average electricity consumption per reading"
                  >
                    <div className="chart">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart
                          layout="vertical"
                          data={[
                            "Office Floors",
                            "Meeting Rooms",
                            "Server Room",
                            "Common Areas"
                          ].map((z) => ({
                            zone: z,
                            value:
                              readings
                                .filter((r) => r.zone === z)
                                .reduce(
                                  (s, r) => s + r.electricity_kwh,
                                  0
                                ) /
                              Math.max(
                                1,
                                readings.filter((r) => r.zone === z).length
                              )
                          }))}
                          margin={{ left: 12, right: 18 }}
                        >
                          <CartesianGrid
                            stroke="#20394b"
                            strokeDasharray="3 3"
                            horizontal={false}
                          />

                          <XAxis
                            type="number"
                            tick={{ fill: "#8199aa", fontSize: 10 }}
                            axisLine={false}
                          />

                          <YAxis
                            type="category"
                            dataKey="zone"
                            width={105}
                            tick={{ fill: "#b7c9d5", fontSize: 11 }}
                            axisLine={false}
                          />

                          <Tooltip
                            contentStyle={{
                              background: "#10283a",
                              border: "1px solid #29465a",
                              borderRadius: 10
                            }}
                          />

                          <Bar
                            dataKey="value"
                            fill="#18b7a2"
                            radius={[0, 6, 6, 0]}
                            name="Avg kWh"
                          />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </Card>
                </div>

                <div className="grid-two lower">
                  <Card
                    title="Energy intelligence features"
                    icon={Leaf}
                  >
                    <div className="feature-grid">
                      {[
                        "Real-time energy monitoring",
                        "Electricity usage analytics",
                        "Water consumption analytics",
                        "HVAC performance monitoring",
                        "Energy wastage detection",
                        "Lighting schedule optimization",
                        "Energy demand forecasting",
                        "Carbon impact tracking"
                      ].map((x) => (
                        <div className="feature" key={x}>
                          <CheckCircle2 size={15} />
                          {x}
                        </div>
                      ))}
                    </div>
                  </Card>

                  <Card
                    title="Priority attention"
                    icon={AlertTriangle}
                  >
                    <div className="attention">
                      <div className="attention-icon">
                        <AlertTriangle size={18} />
                      </div>

                      <div>
                        <b>{anomalies.length} high-load events</b>
                        <p>
                          Review readings that exceed the monitored
                          electricity baseline.
                        </p>

                        <button
                          className="text-btn"
                          onClick={() => setTab("Anomalies")}
                        >
                          Review anomalies →
                        </button>
                      </div>
                    </div>

                    <div className="attention">
                      <div className="attention-icon green-icon">
                        <Lightbulb size={18} />
                      </div>

                      <div>
                        <b>
                          {recs.length} optimization recommendations
                        </b>

                        <p>
                          Actionable opportunities across HVAC,
                          lighting and utilities.
                        </p>

                        <button
                          className="text-btn"
                          onClick={() => setTab("Recommendations")}
                        >
                          View recommendations →
                        </button>
                      </div>
                    </div>
                  </Card>
                </div>
              </>
            )}

            {tab === "Consumption" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Utility consumption</h2>
                    <p>
                      Explore electricity, water and gas meter data
                    </p>
                  </div>

                  <select
                    value={zone}
                    onChange={(e) => setZone(e.target.value)}
                  >
                    <option>All zones</option>

                    {[
                      "Office Floors",
                      "Meeting Rooms",
                      "Server Room",
                      "Common Areas"
                    ].map((z) => (
                      <option key={z}>{z}</option>
                    ))}
                  </select>
                </div>

                <Card title="Meter readings" icon={Activity}>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Timestamp</th>
                          <th>Zone</th>
                          <th>Electricity</th>
                          <th>Water</th>
                          <th>Gas</th>
                          <th>Temperature</th>
                          <th>Occupancy</th>
                        </tr>
                      </thead>

                      <tbody>
                        {filtered.slice(0, 40).map((r) => (
                          <tr key={r.id}>
                            <td>{r.recorded_at}</td>
                            <td>{r.zone}</td>
                            <td>{r.electricity_kwh} kWh</td>
                            <td>{r.water_l} L</td>
                            <td>{r.gas_m3} m³</td>
                            <td>{r.temperature_c}°C</td>
                            <td>{r.occupancy}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              </>
            )}

            {tab === "Anomalies" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Energy wastage & anomaly detection</h2>
                    <p>
                      Events above 1.55× the observed electricity baseline
                    </p>
                  </div>

                  <span className="count-pill">
                    {anomalies.length} events
                  </span>
                </div>

                <Card
                  title="Detected high-load readings"
                  icon={AlertTriangle}
                >
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Timestamp</th>
                          <th>Zone</th>
                          <th>Electricity</th>
                          <th>Severity</th>
                          <th>Finding</th>
                        </tr>
                      </thead>

                      <tbody>
                        {anomalies.map((r) => (
                          <tr key={r.id}>
                            <td>{r.recorded_at}</td>
                            <td>{r.zone}</td>
                            <td>{r.electricity_kwh} kWh</td>
                            <td>
                              <span
                                className={`severity ${r.severity.toLowerCase()}`}
                              >
                                {r.severity}
                              </span>
                            </td>
                            <td>{r.reason}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>

                    {!anomalies.length && (
                      <p className="empty">
                        No high-load events detected in the current sample.
                      </p>
                    )}
                  </div>
                </Card>
              </>
            )}

            {tab === "HVAC Analysis" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>HVAC efficiency analysis</h2>
                    <p>
                      Zone-level temperature and electricity performance
                      indicators
                    </p>
                  </div>
                </div>

                <div className="hvac-grid">
                  {hvac.map((h) => (
                    <Card
                      key={h.zone}
                      title={h.zone}
                      icon={Wind}
                    >
                      <div className="score-row">
                        <strong>{h.efficiency_score}</strong>
                        <span>/ 100</span>

                        <span
                          className={`severity ${
                            h.efficiency_score >= 80
                              ? "low"
                              : h.efficiency_score >= 65
                                ? "medium"
                                : "high"
                          }`}
                        >
                          {h.status}
                        </span>
                      </div>

                      <div className="progress">
                        <i
                          style={{
                            width: `${h.efficiency_score}%`
                          }}
                        />
                      </div>

                      <div className="stat-pair">
                        <span>
                          Avg. temperature{" "}
                          <b>{Number(h.avg_temp).toFixed(1)}°C</b>
                        </span>

                        <span>
                          Avg. electricity{" "}
                          <b>{Number(h.avg_kwh).toFixed(1)} kWh</b>
                        </span>

                        <span>
                          Avg. occupancy{" "}
                          <b>{Number(h.avg_occupancy).toFixed(0)}</b>
                        </span>
                      </div>
                    </Card>
                  ))}
                </div>
              </>
            )}

            {tab === "Lighting Schedules" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Lighting schedule optimization</h2>
                    <p>
                      Configure operating windows and occupancy-aware
                      controls
                    </p>
                  </div>

                  <button className="primary" onClick={optimize}>
                    <Lightbulb size={16} />
                    Apply recommended schedules
                  </button>
                </div>

                <div className="schedule-list">
                  {lighting.map((s) => (
                    <div className="schedule-row" key={s.id}>
                      <div className="schedule-name">
                        <div className="schedule-icon">
                          <Lightbulb size={18} />
                        </div>

                        <div>
                          <b>{s.zone}</b>
                          <small>Lighting control policy</small>
                        </div>
                      </div>

                      <label>
                        Start
                        <input
                          type="time"
                          value={s.start_time}
                          onChange={(e) =>
                            setLighting((old) =>
                              old.map((x) =>
                                x.id === s.id
                                  ? {
                                      ...x,
                                      start_time: e.target.value
                                    }
                                  : x
                              )
                            )
                          }
                        />
                      </label>

                      <label>
                        End
                        <input
                          type="time"
                          value={s.end_time}
                          onChange={(e) =>
                            setLighting((old) =>
                              old.map((x) =>
                                x.id === s.id
                                  ? {
                                      ...x,
                                      end_time: e.target.value
                                    }
                                  : x
                              )
                            )
                          }
                        />
                      </label>

                      <label className="check-label">
                        <input
                          type="checkbox"
                          checked={!!s.occupancy_based}
                          onChange={(e) =>
                            setLighting((old) =>
                              old.map((x) =>
                                x.id === s.id
                                  ? {
                                      ...x,
                                      occupancy_based: e.target.checked
                                    }
                                  : x
                              )
                            )
                          }
                        />
                        Occupancy based
                      </label>

                      <label className="check-label">
                        <input
                          type="checkbox"
                          checked={!!s.enabled}
                          onChange={(e) =>
                            setLighting((old) =>
                              old.map((x) =>
                                x.id === s.id
                                  ? {
                                      ...x,
                                      enabled: e.target.checked
                                    }
                                  : x
                              )
                            )
                          }
                        />
                        Enabled
                      </label>

                      <button
                        className="secondary"
                        onClick={() => saveSchedule(s)}
                      >
                        Save
                      </button>
                    </div>
                  ))}
                </div>
              </>
            )}

            {tab === "Recommendations" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Energy-saving recommendations</h2>
                    <p>
                      Generated from utility, HVAC and occupancy patterns
                    </p>
                  </div>
                </div>

                <div className="recommendations">
                  {recs.map((r) => (
                    <div className="recommendation" key={r.id}>
                      <div className="rec-top">
                        <span className="rec-category">
                          {r.category}
                        </span>

                        <span
                          className={`severity ${r.priority.toLowerCase()}`}
                        >
                          {r.priority} priority
                        </span>
                      </div>

                      <h3>{r.title}</h3>
                      <p>{r.detail}</p>

                      <div className="rec-impact">
                        <TrendingUp size={15} />
                        {r.impact}
                      </div>

                      <small>{r.id}</small>
                    </div>
                  ))}
                </div>
              </>
            )}

            {tab === "Forecast" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Energy demand forecast</h2>
                    <p>
                      Seven-day baseline projection using recent daily
                      meter trends
                    </p>
                  </div>

                  <span className="count-pill">7-day outlook</span>
                </div>

                <Card
                  title="Predicted electricity demand"
                  icon={TrendingUp}
                  sub="Forecast is a transparent demo trend model; values are estimates."
                >
                  <div className="chart forecast-chart">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart data={forecast}>
                        <CartesianGrid
                          stroke="#20394b"
                          strokeDasharray="3 3"
                        />

                        <XAxis
                          dataKey="date"
                          tick={{ fill: "#8199aa", fontSize: 11 }}
                        />

                        <YAxis
                          tick={{ fill: "#8199aa", fontSize: 11 }}
                        />

                        <Tooltip
                          contentStyle={{
                            background: "#10283a",
                            border: "1px solid #29465a",
                            borderRadius: 10
                          }}
                        />

                        <Area
                          dataKey="upper"
                          stroke="none"
                          fill="#18b7a2"
                          fillOpacity={0.12}
                          name="Upper range"
                        />

                        <Line
                          dataKey="predicted_kwh"
                          stroke="#18b7a2"
                          strokeWidth={3}
                          dot={{ r: 4 }}
                          name="Predicted kWh"
                        />

                        <Line
                          dataKey="lower"
                          stroke="#5798e8"
                          strokeDasharray="5 5"
                          dot={false}
                          name="Lower range"
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                </Card>

                <div className="forecast-cards">
                  {forecast.map((f) => (
                    <div className="forecast-day" key={f.date}>
                      <small>
                        {new Date(f.date).toLocaleDateString("en-IN", {
                          weekday: "short",
                          day: "numeric",
                          month: "short"
                        })}
                      </small>

                      <b>{f.predicted_kwh} kWh</b>

                      <span>
                        {f.lower}–{f.upper} range
                      </span>
                    </div>
                  ))}
                </div>
              </>
            )}

            {/* MAINTENANCE AGENT */}

            {tab === "Maintenance Overview" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Predictive maintenance overview</h2>
                    <p>
                      Asset condition, maintenance risk and downtime
                      prevention
                    </p>
                  </div>

                  <button
                    className="primary"
                    onClick={() =>
                      assets[0] && simulateAsset(assets[0].id)
                    }
                  >
                    <Activity size={15} />
                    Simulate asset telemetry
                  </button>
                </div>

                <div className="metrics">
                  <Metric
                    label="Assets monitored"
                    value={maintOverview.assets_monitored || 0}
                    icon={Wrench}
                    tone="blue"
                    foot="Registered facility assets"
                  />

                  <Metric
                    label="Average asset health"
                    value={maintOverview.average_health || 0}
                    unit="/100"
                    icon={CheckCircle2}
                    tone="mint"
                    foot="Rule-based condition score"
                  />

                  <Metric
                    label="Critical assets"
                    value={maintOverview.critical_assets || 0}
                    icon={AlertTriangle}
                    tone="purple"
                    foot="Require priority inspection"
                  />

                  <Metric
                    label="Open work orders"
                    value={maintOverview.open_work_orders || 0}
                    icon={Clock3}
                    tone="green"
                    foot="Open or in progress"
                  />
                </div>

                <div className="grid-two">
                  <Card title="Asset health status" icon={Activity}>
                    <div className="asset-health-list">
                      {assets.map((a) => (
                        <div className="asset-health" key={a.id}>
                          <div>
                            <b>{a.name}</b>
                            <small>
                              {a.asset_code} · {a.location}
                            </small>
                          </div>

                          <strong>{a.health_score}/100</strong>

                          <span
                            className={`severity ${a.health_status.toLowerCase()}`}
                          >
                            {a.health_status}
                          </span>
                        </div>
                      ))}
                    </div>
                  </Card>

                  <Card
                    title="Maintenance attention"
                    icon={AlertTriangle}
                  >
                    <div className="attention">
                      <div className="attention-icon">
                        <AlertTriangle size={18} />
                      </div>

                      <div>
                        <b>{maintAlerts.length} asset alerts</b>
                        <p>
                          Temperature, vibration and load rules are checked
                          against latest simulated telemetry.
                        </p>

                        <button
                          className="text-btn"
                          onClick={() => setTab("Maintenance Alerts")}
                        >
                          Review alerts →
                        </button>
                      </div>
                    </div>

                    <div className="attention">
                      <div className="attention-icon green-icon">
                        <Wrench size={18} />
                      </div>

                      <div>
                        <b>
                          {schedule.length} upcoming maintenance tasks
                        </b>
                        <p>
                          Recommended service dates based on current
                          condition score.
                        </p>

                        <button
                          className="text-btn"
                          onClick={() => setTab("Maintenance Schedule")}
                        >
                          View schedule →
                        </button>
                      </div>
                    </div>
                  </Card>
                </div>
              </>
            )}

            {tab === "Assets & Health" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Asset health & lifecycle</h2>
                    <p>
                      Equipment registry, condition score, operating hours
                      and latest sensor values
                    </p>
                  </div>
                </div>

                <Card title="Registered equipment" icon={Wrench}>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Asset</th>
                          <th>Category / Location</th>
                          <th>Installed</th>
                          <th>Operating hours</th>
                          <th>Temperature</th>
                          <th>Vibration</th>
                          <th>Health</th>
                          <th>Action</th>
                        </tr>
                      </thead>

                      <tbody>
                        {assets.map((a) => (
                          <tr key={a.id}>
                            <td>
                              <b>{a.name}</b>
                              <br />
                              {a.asset_code}
                            </td>

                            <td>
                              {a.category} / {a.location}
                            </td>

                            <td>{a.installed_on}</td>

                            <td>
                              {Math.round(a.operating_hours).toLocaleString()}
                            </td>

                            <td>
                              {a.latest_telemetry.temperature_c}°C
                            </td>

                            <td>
                              {a.latest_telemetry.vibration_mm_s} mm/s
                            </td>

                            <td>
                              <span
                                className={`severity ${a.health_status.toLowerCase()}`}
                              >
                                {a.health_score} · {a.health_status}
                              </span>
                            </td>

                            <td>
                              <button
                                className="secondary"
                                onClick={() => simulateAsset(a.id)}
                              >
                                Simulate sensor
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              </>
            )}

            {tab === "Maintenance Alerts" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Abnormal equipment behavior</h2>
                    <p>
                      Automated alerts from temperature, vibration and
                      load thresholds
                    </p>
                  </div>

                  <span className="count-pill">
                    {maintAlerts.length} alerts
                  </span>
                </div>

                <Card title="Maintenance alerts" icon={AlertTriangle}>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Asset</th>
                          <th>Severity</th>
                          <th>Health score</th>
                          <th>Detected behavior</th>
                          <th>Latest telemetry</th>
                        </tr>
                      </thead>

                      <tbody>
                        {maintAlerts.map((a) => (
                          <tr key={a.asset_id}>
                            <td>
                              {a.asset_name}
                              <br />
                              {a.asset_code}
                            </td>

                            <td>
                              <span
                                className={`severity ${a.severity.toLowerCase()}`}
                              >
                                {a.severity}
                              </span>
                            </td>

                            <td>{a.health_score}/100</td>
                            <td>{a.reasons.join(", ")}</td>
                            <td>{a.recorded_at || "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>

                    {!maintAlerts.length && (
                      <p className="empty">
                        No equipment alerts detected.
                      </p>
                    )}
                  </div>
                </Card>
              </>
            )}

            {tab === "Maintenance Schedule" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Predictive maintenance schedule</h2>
                    <p>
                      Recommended preventive maintenance windows based on
                      equipment condition
                    </p>
                  </div>
                </div>

                <Card title="Upcoming maintenance" icon={Clock3}>
                  <div className="table-wrap">
                    <table>
                      <thead>
                        <tr>
                          <th>Asset</th>
                          <th>Health</th>
                          <th>Priority</th>
                          <th>Due in</th>
                          <th>Recommended date</th>
                          <th>Action</th>
                        </tr>
                      </thead>

                      <tbody>
                        {schedule.map((a) => (
                          <tr key={a.asset_id}>
                            <td>
                              {a.asset_name} · {a.asset_code}
                            </td>

                            <td>{a.health_score}/100</td>

                            <td>
                              <span
                                className={`severity ${a.priority.toLowerCase()}`}
                              >
                                {a.priority}
                              </span>
                            </td>

                            <td>{a.due_in_days} days</td>
                            <td>{a.recommended_date}</td>

                            <td>
                              <button
                                className="secondary"
                                onClick={() => {
                                  setNewOrder((v) => ({
                                    ...v,
                                    asset_id: a.asset_id,
                                    title: `Preventive maintenance – ${a.asset_name}`
                                  }));

                                  setTab("Work Orders");
                                }}
                              >
                                Create work order
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>

                    {!schedule.length && (
                      <p className="empty">
                        No maintenance due in the next 30 days.
                      </p>
                    )}
                  </div>
                </Card>
              </>
            )}

            {tab === "Work Orders" && (
              <>
                <div className="section-title">
                  <div>
                    <h2>Maintenance work orders</h2>
                    <p>
                      Create, assign and track maintenance activities
                    </p>
                  </div>
                </div>

                <div className="grid-two">
                  <Card title="Create work order" icon={Wrench}>
                    <form
                      className="work-form"
                      onSubmit={createOrder}
                    >
                      <label>
                        Asset

                        <select
                          value={newOrder.asset_id}
                          onChange={(e) =>
                            setNewOrder((v) => ({
                              ...v,
                              asset_id: e.target.value
                            }))
                          }
                        >
                          {assets.map((a) => (
                            <option value={a.id} key={a.id}>
                              {a.asset_code} – {a.name}
                            </option>
                          ))}
                        </select>
                      </label>

                      <label>
                        Work order title

                        <input
                          required
                          value={newOrder.title}
                          onChange={(e) =>
                            setNewOrder((v) => ({
                              ...v,
                              title: e.target.value
                            }))
                          }
                          placeholder="e.g. Inspect pump bearing"
                        />
                      </label>

                      <label>
                        Description

                        <textarea
                          value={newOrder.description}
                          onChange={(e) =>
                            setNewOrder((v) => ({
                              ...v,
                              description: e.target.value
                            }))
                          }
                          placeholder="Describe the maintenance task"
                        />
                      </label>

                      <div className="form-row">
                        <label>
                          Priority

                          <select
                            value={newOrder.priority}
                            onChange={(e) =>
                              setNewOrder((v) => ({
                                ...v,
                                priority: e.target.value
                              }))
                            }
                          >
                            <option>Low</option>
                            <option>Medium</option>
                            <option>High</option>
                            <option>Critical</option>
                          </select>
                        </label>

                        <label>
                          Due date

                          <input
                            type="date"
                            required
                            value={newOrder.due_date}
                            onChange={(e) =>
                              setNewOrder((v) => ({
                                ...v,
                                due_date: e.target.value
                              }))
                            }
                          />
                        </label>
                      </div>

                      <label>
                        Assigned to

                        <input
                          value={newOrder.assigned_to}
                          onChange={(e) =>
                            setNewOrder((v) => ({
                              ...v,
                              assigned_to: e.target.value
                            }))
                          }
                        />
                      </label>

                      <button className="primary" type="submit">
                        Create maintenance work order
                      </button>
                    </form>
                  </Card>

                  <Card title="Work order register" icon={Clock3}>
                    <div className="work-orders">
                      {workOrders.map((w) => (
                        <div className="work-order" key={w.id}>
                          <div>
                            <b>
                              {w.order_code} · {w.title}
                            </b>

                            <small>
                              {w.asset_name} · {w.assigned_to} · Due{" "}
                              {w.due_date}
                            </small>

                            <span
                              className={`severity ${w.priority.toLowerCase()}`}
                            >
                              {w.priority}
                            </span>
                          </div>

                          <select
                            value={w.status}
                            onChange={(e) =>
                              changeOrder(w.id, e.target.value)
                            }
                          >
                            <option>Open</option>
                            <option>In Progress</option>
                            <option>Completed</option>
                            <option>Cancelled</option>
                          </select>
                        </div>
                      ))}
                    </div>
                  </Card>
                </div>
              </>
            )}

            {/* OTHER AGENTS */}

            {isOccupancy && <Occupancy />}

            {isSecurity && <Security />}

            {(isCost || isExecutive || isAlerts) && (
              <OperationsHub tab={tab} />
            )}
          </>
        )}

        <footer>
          FacilityOps AI Platform
          <span>
            {isEnergy
              ? "Energy Agent · Simulated IoT integration · v1.0.0"
              : isMaintenance
                ? "Maintenance Agent · Simulated asset telemetry · v1.0.0"
                : isOccupancy
                  ? "Occupancy Agent · Facility space analytics · v1.0.0"
                  : isSecurity
                    ? "Security Agent · Security monitoring · v1.0.0"
                    : isCost
                      ? "Cost Optimization · v1.0.0"
                      : isExecutive
                        ? "Executive Reports · v1.0.0"
                        : "Alerts & Automation · v1.0.0"}
          </span>
        </footer>
      </main>
    </div>
  );
}
