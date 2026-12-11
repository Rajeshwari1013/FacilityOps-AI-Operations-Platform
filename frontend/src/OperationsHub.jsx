
import React, { useEffect, useState } from 'react';
import axios from 'axios';
import {
  RefreshCw,
  Send,
  ClipboardList,
  ArrowUpRight
} from 'lucide-react';

const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
).replace(/\/$/, '');

const ROOT = `${API_BASE}/api`;

const ALERT_STATUSES = [
  'Open',
  'In Progress',
  'Resolved',
  'Closed'
];

const money = n =>
  new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0
  }).format(n || 0);

function Panel({ title, children }) {
  return (
    <section className="panel">
      <div className="panel-head">{title}</div>
      {children}
    </section>
  );
}

function Metric({ label, value, foot }) {
  return (
    <div className="metric">
      <div className="metric-top">{label}</div>
      <div className="metric-value">{value}</div>
      <div className="metric-foot">{foot}</div>
    </div>
  );
}

function normalizeStatus(status) {
  return status === 'Dismissed' ? 'Closed' : (status || 'Open');
}

function statusClass(status) {
  return normalizeStatus(status).toLowerCase().replace(/\s+/g, '-');
}

export default function OperationsHub({ tab }) {
  const [data, setData] = useState({});
  const [expenses, setExpenses] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [vendors, setVendors] = useState([]);
  const [recs, setRecs] = useState([]);
  const [roi, setRoi] = useState({});
  const [alerts, setAlerts] = useState([]);
  const [alertStatuses, setAlertStatuses] = useState([]);
  const [notifications, setNotifications] = useState([]);
  const [escalations, setEscalations] = useState([]);
  const [forecast, setForecast] = useState({});

  const [incident, setIncident] = useState({
    channel: 'In-App',
    recipient: 'facility.manager@example.com',
    subject: 'FacilityOps alert',
    message: 'Please review the latest facility alert.'
  });

  const [expense, setExpense] = useState({
    category: 'Utilities',
    description: 'Monthly utility invoice',
    amount: 0,
    vendor_id: '',
    expense_date: new Date().toISOString().slice(0, 10),
    cost_center: 'Facilities'
  });

  const [msg, setMsg] = useState('');
  const [busy, setBusy] = useState(false);
  const [escalatingKey, setEscalatingKey] = useState('');

  // LOAD PAGE DATA
  const load = async () => {
    setBusy(true);

    try {
      if (tab === 'Cost Optimization') {
        const [o, e, b, v, r, rr] = await Promise.all([
          axios.get(ROOT + '/cost/overview'),
          axios.get(ROOT + '/cost/expenses'),
          axios.get(ROOT + '/cost/budgets'),
          axios.get(ROOT + '/cost/vendors'),
          axios.get(ROOT + '/cost/recommendations'),
          axios.get(ROOT + '/cost/roi')
        ]);

        setData(o.data);
        setExpenses(e.data);
        setBudgets(b.data);
        setVendors(v.data);
        setRecs(r.data);
        setRoi(rr.data);

      } else if (tab === 'Executive Reports') {
        const [o, a, f, r, c] = await Promise.all([
          axios.get(ROOT + '/intelligence/overview'),
          axios.get(ROOT + '/intelligence/anomalies'),
          axios.get(ROOT + '/intelligence/forecasts'),
          axios.get(ROOT + '/intelligence/recommendations'),
          axios.get(ROOT + '/cost/roi')
        ]);

        setData(o.data);
        setAlerts(a.data);
        setForecast(f.data);
        setRecs(r.data);
        setRoi(c.data);

      } else {
        const [a, n, e, st] = await Promise.all([
          axios.get(ROOT + '/intelligence/anomalies'),
          axios.get(ROOT + '/automation/notifications'),
          axios.get(ROOT + '/automation/escalations'),
          axios.get(ROOT + '/automation/alert-statuses')
        ]);

        setAlerts(a.data);
        setNotifications(n.data);
        setEscalations(e.data);
        setAlertStatuses(st.data);
      }

    } catch (e) {
      setMsg(
        e.response?.data?.detail ||
        'Could not load this module. Check that the backend is running.'
      );
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    load();
  }, [tab]);

  // COST OPTIMIZATION
  const addExpense = async e => {
    e.preventDefault();

    try {
      await axios.post(ROOT + '/cost/expenses', {
        ...expense,
        amount: Number(expense.amount),
        vendor_id: expense.vendor_id
          ? Number(expense.vendor_id)
          : null
      });

      setMsg('Expense recorded.');
      load();

    } catch (e) {
      setMsg(e.response?.data?.detail || 'Expense could not be saved.');
    }
  };

  // NOTIFICATION
  const send = async e => {
    e.preventDefault();

    try {
      const r = await axios.post(
        ROOT + '/automation/notifications',
        incident
      );

      setMsg(r.data.message);
      load();

    } catch (e) {
      setMsg(
        e.response?.data?.detail ||
        'Notification could not be queued.'
      );
    }
  };

  // ESCALATE ALERT
  const escalate = async alert => {
    const alertKey = [
      alert.source,
      alert.title,
      alert.occurred_at
    ].join('|');

    const target = window.prompt(
      `Escalate this ${alert.source || 'Facility'} alert to which team/person?`,
      'Facility Manager'
    );

    if (!target || !target.trim()) return;

    if (escalatingKey) return;

    setEscalatingKey(alertKey);

    try {
      const response = await axios.post(
        ROOT + '/automation/escalate',
        {
          alert_id: alert.id || 0,
          source: alert.source || 'Facility',
          title: alert.title || 'Facility alert',
          detail: alert.detail || '',
          occurred_at: alert.occurred_at || '',
          escalate_to: target.trim(),
          channel: 'In-App'
        }
      );

      setMsg(response.data.message);

      const [history, outbox] = await Promise.all([
        axios.get(ROOT + '/automation/escalations'),
        axios.get(ROOT + '/automation/notifications')
      ]);

      setEscalations(history.data);
      setNotifications(outbox.data);

    } catch (e) {
      setMsg(
        e.response?.data?.detail ||
        'Could not escalate this alert.'
      );
    } finally {
      setEscalatingKey('');
    }
  };

  // MAINTENANCE TICKET
  const ticket = async id => {
    try {
      const r = await axios.post(
        ROOT + `/automation/maintenance-ticket/${id}`
      );

      setMsg(`Created ${r.data.order_code}`);

    } catch (e) {
      setMsg(
        e.response?.data?.detail ||
        'Ticket creation failed.'
      );
    }
  };

  // ALERT STATUS
  const getAlertStatus = alert => {
    const saved = alertStatuses.find(s =>
      s.source === alert.source &&
      s.title === alert.title &&
      s.detail === alert.detail &&
      s.occurred_at === alert.occurred_at
    );

    return normalizeStatus(saved?.status || 'Open');
  };

  const updateAlert = async (alert, status) => {
    try {
      await axios.put(ROOT + '/automation/alert-status', {
        source: alert.source,
        title: alert.title,
        detail: alert.detail,
        occurred_at: alert.occurred_at,
        status
      });

      setAlertStatuses(old => {
        const found = old.some(s =>
          s.source === alert.source &&
          s.title === alert.title &&
          s.detail === alert.detail &&
          s.occurred_at === alert.occurred_at
        );

        const row = {
          source: alert.source,
          title: alert.title,
          detail: alert.detail,
          occurred_at: alert.occurred_at,
          status,
          updated_at: new Date().toISOString()
        };

        return found
          ? old.map(s =>
              s.source === alert.source &&
              s.title === alert.title &&
              s.detail === alert.detail &&
              s.occurred_at === alert.occurred_at
                ? { ...s, ...row }
                : s
            )
          : [row, ...old];
      });

      setMsg(`Alert status changed to ${status}.`);

    } catch (e) {
      setMsg(
        e.response?.data?.detail ||
        'Could not update alert status.'
      );
    }
  };

  const statusCount = status =>
    alerts.filter(a => getAlertStatus(a) === status).length;

  return (
    <>
      <style>{`
        .fo-alert-table-wrap {
          width: 100%;
          overflow-x: auto;
        }

        .fo-alert-table {
          width: 100%;
          min-width: 1120px;
          table-layout: fixed;
          border-collapse: separate;
          border-spacing: 0;
        }

        .fo-alert-table th {
          padding: 14px 12px;
          background: #f4f7fb;
          color: #52657c;
          font-size: 11px;
          font-weight: 750;
          letter-spacing: .05em;
          text-transform: uppercase;
          text-align: left;
          border-bottom: 1px solid #e4ebf3;
          white-space: nowrap;
        }

        .fo-alert-table td {
          padding: 15px 12px;
          color: #263b53;
          font-size: 13px;
          line-height: 1.5;
          vertical-align: middle;
          border-bottom: 1px solid #edf1f6;
          overflow-wrap: anywhere;
        }

        .fo-alert-table tbody tr:hover {
          background: #f8fbff;
        }

        .fo-status-select {
          width: 100%;
          max-width: 155px;
          min-height: 42px;
          padding: 9px 12px;
          border-radius: 22px;
          outline: none;
          font-size: 13px;
          font-weight: 750;
          cursor: pointer;
          transition: all .2s ease;
        }

        .fo-status-select:focus {
          box-shadow: 0 0 0 3px rgba(21,155,145,.15);
        }

        .fo-status-select.fo-status-open {
          color: #b42318;
          background: #fff0ee;
          border: 1px solid #f2b8b2;
        }

        .fo-status-select.fo-status-in-progress {
          color: #946200;
          background: #fff6df;
          border: 1px solid #efd48b;
        }

        .fo-status-select.fo-status-resolved {
          color: #167044;
          background: #eaf8ef;
          border: 1px solid #a9dfbd;
        }

        .fo-status-select.fo-status-closed {
          color: #526174;
          background: #edf1f5;
          border: 1px solid #cbd5df;
        }

        .fo-alert-actions {
          display: flex;
          align-items: center;
          justify-content: flex-start;
          flex-wrap: wrap;
          gap: 7px;
        }

        .fo-alert-actions button {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 6px;
          min-height: 34px;
          padding: 7px 10px;
          border: 1px solid #cbd9e8;
          border-radius: 8px;
          background: #f3f7fb;
          color: #183b5b;
          font-size: 11px;
          font-weight: 700;
          white-space: nowrap;
          cursor: pointer;
        }

        .fo-alert-actions button:hover {
          background: #e6f1f8;
          border-color: #8eabc5;
        }

        .fo-alert-actions button:disabled {
          opacity: .55;
          cursor: not-allowed;
        }

        .fo-alert-actions .fo-escalate-button {
          color: #087e76;
          background: #eaf6f5;
          border-color: #b9e3df;
        }

        .fo-alert-actions .fo-escalate-button:hover {
          background: #d8efec;
        }

        .fo-status-summary .metric {
          border-top: 3px solid #d5dee8;
        }

        .fo-status-summary .metric:nth-child(1) {
          border-top-color: #dc625a;
        }

        .fo-status-summary .metric:nth-child(2) {
          border-top-color: #e2a333;
        }

        .fo-status-summary .metric:nth-child(3) {
          border-top-color: #35a66d;
        }

        .fo-status-summary .metric:nth-child(4) {
          border-top-color: #8391a2;
        }

        .fo-escalation-table th,
        .fo-escalation-table td {
          vertical-align: middle;
        }
      `}</style>

      <div className="section-title">
        <div>
          <h2>
            {tab === 'Cost Optimization'
              ? 'Cost optimization & budget control'
              : tab === 'Executive Reports'
                ? 'Facility analytics & intelligence'
                : 'Alerts & automation center'}
          </h2>

          <p>
            {tab === 'Cost Optimization'
              ? 'Operational expenditures, vendor utilization, budget compliance and ROI estimates'
              : tab === 'Executive Reports'
                ? 'Aggregated signals across energy, maintenance, occupancy, security and cost'
                : 'Notification outbox, anomaly triage, escalations and maintenance ticket automation'}
          </p>
        </div>

        <button className="primary" onClick={load} disabled={busy}>
          <RefreshCw size={15} /> Refresh data
        </button>
      </div>

      {msg && (
        <p className="notice" onClick={() => setMsg('')}>
          {msg}　×
        </p>
      )}

      {/* COST OPTIMIZATION */}
      {tab === 'Cost Optimization' && (
        <>
          <div className="metrics">
            <Metric label="Monthly actual spend" value={money(data.actual_spend)} foot={data.period} />
            <Metric label="Approved budget" value={money(data.budget)} foot={`${data.budget_utilization_pct || 0}% utilized`} />
            <Metric label="Budget remaining" value={money(data.remaining_budget)} foot={`${data.over_budget_categories || 0} categories over budget`} />
            <Metric label="Active vendors" value={data.active_vendors || 0} foot="Registered service providers" />
          </div>

          <div className="grid-two">
            <Panel title="Record operational expense">
              <form className="work-form" onSubmit={addExpense}>
                <label>Category
                  <select value={expense.category} onChange={e => setExpense({ ...expense, category: e.target.value })}>
                    {['Utilities', 'Maintenance', 'Cleaning', 'HVAC', 'Security', 'Lighting', 'Other'].map(x => <option key={x}>{x}</option>)}
                  </select>
                </label>

                <label>Description
                  <input required value={expense.description} onChange={e => setExpense({ ...expense, description: e.target.value })} />
                </label>

                <label>Amount (INR)
                  <input type="number" min="1" required value={expense.amount} onChange={e => setExpense({ ...expense, amount: e.target.value })} />
                </label>

                <label>Vendor
                  <select value={expense.vendor_id} onChange={e => setExpense({ ...expense, vendor_id: e.target.value })}>
                    <option value="">No vendor linked</option>
                    {vendors.map(v => <option key={v.id} value={v.id}>{v.name}</option>)}
                  </select>
                </label>

                <label>Expense date
                  <input type="date" value={expense.expense_date} onChange={e => setExpense({ ...expense, expense_date: e.target.value })} />
                </label>

                <button className="primary">Save expense</button>
              </form>
            </Panel>

            <Panel title="ROI estimate">
              <div className="metrics roi-metrics">
                <Metric label="Estimated annual savings" value={money(roi.estimated_annual_savings)} foot="Illustrative opportunity" />
                <Metric label="Estimated annual ROI" value={`${roi.estimated_annual_roi_pct || 0}%`} foot="Based on demo assumptions" />
              </div>
              <p className="muted">{roi.assumptions}</p>
            </Panel>
          </div>

          <div className="grid-two">
            <Panel title="Budget compliance">
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr><th>Category</th><th>Budget</th><th>Actual</th><th>Utilization</th><th>Status</th></tr>
                  </thead>
                  <tbody>
                    {budgets.map(b => (
                      <tr key={b.id}>
                        <td>{b.category}</td>
                        <td>{money(b.budget_amount)}</td>
                        <td>{money(b.actual)}</td>
                        <td>{b.utilization_pct}%</td>
                        <td>
                          <span className={`severity ${b.utilization_pct > 100 ? 'critical' : b.utilization_pct >= 90 ? 'high' : 'healthy'}`}>
                            {b.utilization_pct > 100 ? 'Over budget' : b.utilization_pct >= 90 ? 'Near limit' : 'Within budget'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>

            <Panel title="Vendor utilization & performance">
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr><th>Vendor</th><th>Service</th><th>Monthly cost</th><th>Rating</th><th>Status</th></tr>
                  </thead>
                  <tbody>
                    {vendors.map(v => (
                      <tr key={v.id}>
                        <td>{v.name}</td>
                        <td>{v.service}</td>
                        <td>{money(v.monthly_cost)}</td>
                        <td>{v.rating}/5</td>
                        <td>{v.active ? 'Active' : 'Inactive'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>
          </div>

          <Panel title="Cost-saving recommendations">
            <div className="recommendations">
              {recs.map((r, i) => (
                <div className="recommendation" key={i}>
                  <span className={`severity ${r.priority.toLowerCase()}`}>{r.priority}</span>
                  <h3>{r.title}</h3>
                  <p>{r.detail}</p>
                  <b>{money(r.estimated_savings)} potential monthly savings</b>
                </div>
              ))}
            </div>
          </Panel>

          <Panel title="Recent operational expenses">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Date</th><th>Category</th><th>Description</th><th>Vendor</th><th>Amount</th></tr>
                </thead>
                <tbody>
                  {expenses.map(x => (
                    <tr key={x.id}>
                      <td>{x.expense_date}</td>
                      <td>{x.category}</td>
                      <td>{x.description}</td>
                      <td>{x.vendor_name || '—'}</td>
                      <td>{money(x.amount)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </>
      )}

      {/* EXECUTIVE REPORTS */}
      {tab === 'Executive Reports' && (
        <>
          <div className="metrics">
            <Metric label="Facility health score" value={`${data.facility_health_score ?? '—'}/100`} foot={data.status || 'Aggregated status'} />
            <Metric label="Open work orders" value={data.open_work_orders || 0} foot={`${data.assets_monitored || 0} assets monitored`} />
            <Metric label="Open security alerts" value={data.open_security_alerts || 0} foot="Security risk indicator" />
            <Metric label="Current-month spend" value={money(data.current_month_spend)} foot={`${data.over_budget_categories || 0} categories over budget`} />
          </div>

          <div className="grid-two">
            <Panel title="Cross-agent facility snapshot">
              <div className="asset-health-list">
                {[
                  ['Energy readings', data.energy_readings],
                  ['Average energy demand', `${data.average_energy_kwh} kWh`],
                  ['Rooms monitored', data.rooms_monitored],
                  ['Latest occupancy', data.latest_occupancy],
                  ['Overcrowded rooms', data.overcrowded_rooms],
                  ['Open occupancy alerts', data.open_occupancy_alerts],
                  ['Maintenance work orders', data.open_work_orders],
                  ['Security alerts', data.open_security_alerts]
                ].map(([k, v]) => (
                  <div className="asset-health" key={k}>
                    <b>{k}</b>
                    <strong>{v ?? 0}</strong>
                  </div>
                ))}
              </div>
            </Panel>

            <Panel title="Executive recommendations">
              <div className="work-orders">
                {recs.map((r, i) => (
                  <div className="work-order" key={i}>
                    <div>
                      <b>{r.agent} · {r.priority}</b>
                      <small>{r.recommendation}</small>
                    </div>
                  </div>
                ))}
              </div>
            </Panel>
          </div>

          <Panel title="Operational anomalies">
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Source agent</th><th>Severity</th><th>Finding</th><th>Detail</th><th>Detected</th></tr>
                </thead>
                <tbody>
                  {alerts.map((a, i) => (
                    <tr key={i}>
                      <td>{a.source}</td>
                      <td><span className={`severity ${(a.severity || 'medium').toLowerCase()}`}>{a.severity}</span></td>
                      <td>{a.title}</td>
                      <td>{a.detail}</td>
                      <td>{a.occurred_at}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {!alerts.length && <p className="empty">No cross-agent anomalies found.</p>}
            </div>
          </Panel>

          <Panel title="Operational forecast">
            <p className="muted">{forecast.method} · {forecast.confidence}</p>
            <div className="forecast-cards">
              {(forecast.energy || []).map(x => (
                <div className="forecast-day" key={x.date}>
                  <small>{x.date}</small>
                  <b>{x.predicted_kwh} kWh</b>
                  <span>Estimated demand</span>
                </div>
              ))}
            </div>
          </Panel>
        </>
      )}

      {/* ALERTS & AUTOMATION */}
      {tab === 'Alerts' && (
        <>
          <div className="section-title">
            <div>
              <h3>Cross-agent anomaly queue</h3>
              <p>Review and escalate Energy, Maintenance, Occupancy and Security findings.</p>
            </div>
          </div>

          <div className="metrics alert-status-summary fo-status-summary">
            {ALERT_STATUSES.map(status => (
              <Metric
                key={status}
                label={status}
                value={statusCount(status)}
                foot="Current findings"
              />
            ))}
          </div>

          <Panel title="Alert triage & status tracking">
            <div className="fo-alert-table-wrap">
              <table className="fo-alert-table">
                <colgroup>
                  <col style={{ width: '9%' }} />
                  <col style={{ width: '8%' }} />
                  <col style={{ width: '15%' }} />
                  <col style={{ width: '21%' }} />
                  <col style={{ width: '12%' }} />
                  <col style={{ width: '15%' }} />
                  <col style={{ width: '20%' }} />
                </colgroup>

                <thead>
                  <tr>
                    <th>Source</th>
                    <th>Severity</th>
                    <th>Finding</th>
                    <th>Details</th>
                    <th>Time</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>

                <tbody>
                  {alerts.map((a, i) => {
                    const currentStatus = getAlertStatus(a);
                    const rowKey = [
                      a.source,
                      a.title,
                      a.occurred_at
                    ].join('|');

                    return (
                      <tr key={`${a.source}-${a.title}-${a.occurred_at}-${i}`}>
                        <td><strong>{a.source}</strong></td>

                        <td>
                          <span className={`severity ${(a.severity || 'medium').toLowerCase()}`}>
                            {a.severity || 'Medium'}
                          </span>
                        </td>

                        <td>{a.title}</td>
                        <td>{a.detail}</td>

                        <td>
                          <span className="fo-alert-time">
                            {String(a.occurred_at || '').replace('T', ' ')}
                          </span>
                        </td>

                        <td>
                          <select
                            className={`fo-status-select fo-status-${statusClass(currentStatus)}`}
                            aria-label={`Change status for ${a.title}`}
                            value={currentStatus}
                            onChange={e => updateAlert(a, e.target.value)}
                          >
                            {ALERT_STATUSES.map(status => (
                              <option key={status} value={status}>
                                {status}
                              </option>
                            ))}
                          </select>
                        </td>

                        <td>
                          <div className="fo-alert-actions">
                            <button
                              type="button"
                              className="fo-escalate-button"
                              disabled={Boolean(escalatingKey)}
                              onClick={() => escalate(a)}
                            >
                              <ArrowUpRight size={14} />
                              {escalatingKey === rowKey ? 'Escalating...' : 'Escalate'}
                            </button>

                            {a.source === 'Maintenance' && a.asset_id && (
                              <button
                                type="button"
                                onClick={() => ticket(a.asset_id)}
                              >
                                <ClipboardList size={14} />
                                Create ticket
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>

              {!alerts.length && (
                <p className="empty">No findings are currently available.</p>
              )}
            </div>
          </Panel>

          <div className="grid-two">
            <Panel title="Queue notification (demo)">
              <form className="work-form" onSubmit={send}>
                <label>Channel
                  <select
                    value={incident.channel}
                    onChange={e => setIncident({ ...incident, channel: e.target.value })}
                  >
                    {['In-App', 'Email', 'SMS', 'Teams', 'Slack'].map(x => (
                      <option key={x}>{x}</option>
                    ))}
                  </select>
                </label>

                <label>Recipient
                  <input
                    required
                    value={incident.recipient}
                    onChange={e => setIncident({ ...incident, recipient: e.target.value })}
                  />
                </label>

                <label>Subject
                  <input
                    required
                    value={incident.subject}
                    onChange={e => setIncident({ ...incident, subject: e.target.value })}
                  />
                </label>

                <label>Message
                  <textarea
                    required
                    value={incident.message}
                    onChange={e => setIncident({ ...incident, message: e.target.value })}
                  />
                </label>

                <button className="primary">
                  <Send size={15} /> Queue notification
                </button>
              </form>

              <p className="muted">
                Email, SMS, Teams and Slack are simulated outbox adapters. No external messages are sent.
              </p>
            </Panel>

            <Panel title="Latest notification">
              <div className="work-orders">
                {notifications.length > 0 ? (
                  notifications.slice(0, 1).map(n => (
                    <div className="work-order" key={n.id}>
                      <div>
                        <b>{n.channel} · {n.subject}</b>
                        <small>{n.recipient} · {n.created_at}</small>
                      </div>
                      <span className="severity medium">{n.status}</span>
                    </div>
                  ))
                ) : (
                  <p className="empty">No notifications yet.</p>
                )}
              </div>
            </Panel>
          </div>

          <Panel title="Escalation history">
            <div className="table-wrap">
              <table className="fo-escalation-table">
                <thead>
                  <tr>
                    <th>Source</th>
                    <th>Alert</th>
                    <th>Escalated to</th>
                    <th>Channel</th>
                    <th>Status</th>
                    <th>Created</th>
                  </tr>
                </thead>

                <tbody>
                  {escalations.map(x => (
                    <tr key={x.id}>
                      <td>{x.source || 'Security'}</td>
                      <td>{x.alert_title || `Alert #${x.alert_id}`}</td>
                      <td>{x.escalate_to}</td>
                      <td>{x.channel}</td>
                      <td>
                        <span className="severity medium">{x.status}</span>
                      </td>
                      <td>{x.created_at}</td>
                    </tr>
                  ))}
                </tbody>
              </table>

              {!escalations.length && (
                <p className="empty">
                  No escalations yet. Use the Escalate button on an alert above.
                </p>
              )}
            </div>
          </Panel>
        </>
      )}
    </>
  );
}
