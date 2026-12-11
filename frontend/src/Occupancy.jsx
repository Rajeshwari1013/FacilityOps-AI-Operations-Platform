
import React, { useEffect, useRef, useState } from 'react';
import axios from 'axios';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  LineChart,
  Line
} from 'recharts';
import {
  Users,
  Activity,
  RefreshCw,
  CalendarCheck,
  FileUp
} from 'lucide-react';

const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
).replace(/\/$/, '');

const API = `${API_BASE}/api/occupancy`;

function Panel({ title, children }) {
  return (
    <section className="panel">
      <div className="panel-head">{title}</div>
      {children}
    </section>
  );
}

function Stat({ title, value, sub }) {
  return (
    <div className="metric">
      <div className="metric-top">
        <span>{title}</span>
        <Users size={17} />
      </div>
      <div className="metric-value">{value}</div>
      <div className="metric-foot">{sub}</div>
    </div>
  );
}

export default function Occupancy() {
  const fileInputRef = useRef(null);

  const [overview, setOverview] = useState({});
  const [rooms, setRooms] = useState([]);
  const [analytics, setAnalytics] = useState({ floors: [] });
  const [heat, setHeat] = useState([]);
  const [forecast, setForecast] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [allocations, setAllocations] = useState([]);
  const [access, setAccess] = useState({ events: [], summary: {} });
  const [visitors, setVisitors] = useState([]);

  const [badge, setBadge] = useState('DEMO-001');
  const [person, setPerson] = useState('Demo Visitor');
  const [accessRoom, setAccessRoom] = useState('');
  const [eventType, setEventType] = useState('Entry');
  const [decision, setDecision] = useState('Granted');
  const [reason, setReason] = useState('');

  const [name, setName] = useState('Team booking');
  const [people, setPeople] = useState(6);

  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [msg, setMsg] = useState('');

  const load = async () => {
    setBusy(true);

    try {
      const [
        o, r, a, h, f, al, aw, ae, vm
      ] = await Promise.all([
        axios.get(`${API}/overview`),
        axios.get(`${API}/rooms`),
        axios.get(`${API}/analytics`),
        axios.get(`${API}/heatmap`),
        axios.get(`${API}/forecast`),
        axios.get(`${API}/alerts`),
        axios.get(`${API}/allocations`),
        axios.get(`${API}/access/events`),
        axios.get(`${API}/visitor-movements`)
      ]);

      setOverview(o.data);
      setRooms(r.data);
      setAnalytics(a.data);
      setHeat(h.data);
      setForecast(f.data);
      setAlerts(al.data);
      setAllocations(aw.data);
      setAccess(ae.data);
      setVisitors(vm.data);

      if (!accessRoom && r.data.length) {
        setAccessRoom(String(r.data[0].id));
      }
    } catch (e) {
      setMsg(
        `Occupancy data could not load: ${
          e.response?.data?.detail || e.message ||
          'Check that the backend is running on port 8000.'
        }`
      );
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  // Upload occupancy CSV and refresh dashboard from saved database records.
  const uploadCSV = async (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    if (!file.name.toLowerCase().endsWith('.csv')) {
      setMsg('Please select a CSV file.');
      event.target.value = '';
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    setUploading(true);
    setMsg(`Uploading ${file.name}...`);

    try {
      const response = await axios.post(
        `${API}/upload-csv`,
        formData
      );

      const result = response.data;

      setMsg(
        `CSV imported successfully! ${result.imported_rows} rows saved. ` +
        `${result.overcrowded_readings} overcrowded readings found.`
      );

      await load();
    } catch (e) {
      const detail = e.response?.data?.detail;

      if (typeof detail === 'object' && detail !== null) {
        const errors = detail.errors?.join(' | ') || '';
        setMsg(
          `${detail.message || 'CSV upload failed.'} ${errors}`
        );
      } else {
        setMsg(detail || e.message || 'CSV upload failed.');
      }
    } finally {
      setUploading(false);
      event.target.value = '';
    }
  };

  const simulate = async () => {
    try {
      const x = await axios.post(`${API}/simulate`, {});
      setMsg(x.data.message + ' (dummy sensor data)');
      await load();
    } catch {
      setMsg('Simulation failed.');
    }
  };

  const allocate = async (e) => {
    e.preventDefault();

    try {
      const x = await axios.post(`${API}/allocations`, {
        request_name: name,
        people_count: Number(people)
      });

      setMsg(
        `Allocated ${x.data.people_count} people to ${x.data.room} · ${x.data.floor}`
      );

      await load();
    } catch (e) {
      setMsg(
        e.response?.data?.detail || 'No suitable workspace found.'
      );
    }
  };

  const recordAccess = async (e) => {
    e.preventDefault();

    try {
      const x = await axios.post(`${API}/access/events`, {
        badge_ref: badge,
        person_label: person,
        room_id: Number(accessRoom),
        event_type: eventType,
        decision,
        reason
      });

      setMsg(x.data.message + ' · ' + x.data.decision);
      setReason('');
      await load();
    } catch (e) {
      setMsg(
        e.response?.data?.detail || 'Could not record access event.'
      );
    }
  };

  const ack = async (id) => {
    try {
      await axios.patch(
        `${API}/alerts/${id}?status=Acknowledged`
      );

      await load();
    } catch {
      setMsg('Could not update alert.');
    }
  };

  return (
    <>
      <div className="section-title">
        <div>
          <h2>Occupancy intelligence</h2>
          <p>
            Building, floor and room utilization from simulated
            occupancy sensors and imported CSV data
          </p>
        </div>

        <div style={{
          display: 'flex',
          gap: '10px',
          flexWrap: 'wrap',
          alignItems: 'center'
        }}>
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            style={{ display: 'none' }}
            onChange={uploadCSV}
          />

          <button
            className="primary"
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading || busy}
          >
            <FileUp size={15} />
            {uploading ? 'Uploading CSV...' : 'Upload CSV'}
          </button>

          <button
            className="primary"
            type="button"
            onClick={simulate}
            disabled={busy || uploading}
          >
            <RefreshCw size={15} />
            Simulate sensor readings
          </button>
        </div>
      </div>

      <p className="muted" style={{ marginTop: '-8px', marginBottom: '14px' }}>
        CSV columns required: Date/Time, Room/Zone, Occupancy Count,
        Room Capacity. Supported room names and room codes are listed
        in the Room Occupancy table.
      </p>

      {msg && <p className="notice">{msg}</p>}

      <div className="metrics">
        <Stat
          title="People in building"
          value={overview.building_occupancy ?? '—'}
          sub="Latest room readings"
        />
        <Stat
          title="Building utilization"
          value={`${overview.utilization_pct ?? 0}%`}
          sub={`${overview.total_capacity ?? 0} total capacity`}
        />
        <Stat
          title="Rooms monitored"
          value={overview.rooms_monitored ?? 0}
          sub="Across all floors"
        />
        <Stat
          title="Overcrowded rooms"
          value={overview.overcrowded_rooms ?? 0}
          sub={`${overview.open_alerts ?? 0} open occupancy alerts`}
        />
      </div>

      <div className="grid-two">
        <Panel title="Room occupancy & capacity">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Room</th>
                  <th>Floor</th>
                  <th>Occupancy</th>
                  <th>Capacity</th>
                  <th>Utilization</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {rooms.map(r => (
                  <tr key={r.id}>
                    <td>
                      <b>{r.room_name}</b>
                      <br />
                      {r.room_code}
                    </td>
                    <td>{r.floor}</td>
                    <td>{r.occupancy}</td>
                    <td>{r.capacity}</td>
                    <td>{r.utilization_pct}%</td>
                    <td>
                      <span className={`severity ${
                        r.status === 'Overcrowded'
                          ? 'critical'
                          : r.status === 'High'
                          ? 'high'
                          : r.status === 'Moderate'
                          ? 'medium'
                          : 'healthy'
                      }`}>
                        {r.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <Panel title="Floor-wise space utilization">
          <div className="chart">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.floors}>
                <CartesianGrid stroke="#20394b" strokeDasharray="3 3" />
                <XAxis
                  dataKey="floor"
                  tick={{ fill: '#8199aa', fontSize: 11 }}
                />
                <YAxis tick={{ fill: '#8199aa', fontSize: 11 }} />
                <Tooltip />
                <Bar
                  dataKey="utilization_pct"
                  fill="#18b7a2"
                  name="Utilization %"
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>
      </div>

      <div className="grid-two">
        <Panel title="Occupancy heatmap">
          <div className="heat-grid">
            {heat.map(x => (
              <div
                key={x.room_id}
                className={`heat-cell ${x.level}`}
              >
                <b>{x.room_code}</b>
                <span>{x.room_name}</span>
                <strong>{x.utilization_pct}%</strong>
                <small>{x.occupancy}/{x.capacity} people</small>
              </div>
            ))}
          </div>
          <small className="muted">
            Low: below 50% · Medium: 50–84% · High: 85% and above
          </small>
        </Panel>

        <Panel title="7-day facility usage forecast">
          <div className="chart">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={forecast}>
                <CartesianGrid stroke="#20394b" strokeDasharray="3 3" />
                <XAxis
                  dataKey="day"
                  tick={{ fill: '#8199aa', fontSize: 10 }}
                />
                <YAxis tick={{ fill: '#8199aa', fontSize: 11 }} />
                <Tooltip />
                <Line
                  dataKey="predicted_occupancy"
                  stroke="#5798e8"
                  strokeWidth={3}
                  name="Predicted people"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <small className="muted">
            Moving-average trend estimate from stored occupancy history.
          </small>
        </Panel>
      </div>

      <div className="grid-two">
        <Panel title="Workspace allocation recommendation">
          <form className="work-form" onSubmit={allocate}>
            <label>
              Team / booking name
              <input
                value={name}
                onChange={e => setName(e.target.value)}
                required
                minLength="2"
              />
            </label>

            <label>
              Number of people
              <input
                type="number"
                min="1"
                max="500"
                value={people}
                onChange={e => setPeople(e.target.value)}
                required
              />
            </label>

            <button className="primary" type="submit">
              <CalendarCheck size={15} />
              Find and allocate suitable room
            </button>
          </form>

          <div className="work-orders">
            {allocations.slice(0, 5).map(a => (
              <div className="work-order" key={a.id}>
                <div>
                  <b>{a.request_name}</b>
                  <small>
                    {a.people_count} people · {a.room_name} · {a.floor}
                  </small>
                </div>
                <span className="severity healthy">{a.status}</span>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Occupancy alerts">
          <div className="work-orders">
            {alerts.slice(0, 8).map(a => (
              <div className="work-order" key={a.id}>
                <div>
                  <b>{a.room_name} · {a.severity}</b>
                  <small>
                    {a.message}
                    <br />
                    {new Date(a.created_at).toLocaleString()}
                  </small>
                  <span className={`severity ${
                    a.status === 'Open' ? 'high' : 'healthy'
                  }`}>
                    {a.status}
                  </span>
                </div>

                {a.status === 'Open' && (
                  <button
                    className="secondary"
                    onClick={() => ack(a.id)}
                  >
                    Acknowledge
                  </button>
                )}
              </div>
            ))}

            {!alerts.length && (
              <p className="empty">No occupancy alerts recorded.</p>
            )}
          </div>
        </Panel>
      </div>

      <div className="grid-two">
        <Panel title="Access-control monitoring workflow">
          <div className="metrics">
            <Stat
              title="Access events"
              value={access.summary?.total ?? 0}
              sub="Recorded events"
            />
            <Stat
              title="Granted"
              value={access.summary?.granted ?? 0}
              sub="Demo approvals"
            />
            <Stat
              title="Denied"
              value={access.summary?.denied ?? 0}
              sub="Demo denials"
            />
          </div>

          <form className="work-form" onSubmit={recordAccess}>
            <label>
              Badge reference
              <input
                value={badge}
                onChange={e => setBadge(e.target.value)}
                required
                minLength="2"
                maxLength="40"
              />
            </label>

            <label>
              Person / visitor label
              <input
                value={person}
                onChange={e => setPerson(e.target.value)}
                required
                minLength="2"
                maxLength="80"
              />
            </label>

            <label>
              Room
              <select
                value={accessRoom}
                onChange={e => setAccessRoom(e.target.value)}
                required
              >
                {rooms.map(r => (
                  <option key={r.id} value={r.id}>
                    {r.room_code} · {r.room_name}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Event type
              <select
                value={eventType}
                onChange={e => setEventType(e.target.value)}
              >
                <option>Entry</option>
                <option>Exit</option>
              </select>
            </label>

            <label>
              Access decision
              <select
                value={decision}
                onChange={e => setDecision(e.target.value)}
              >
                <option>Granted</option>
                <option>Denied</option>
              </select>
            </label>

            <label>
              Reason / note
              <input
                value={reason}
                onChange={e => setReason(e.target.value)}
                maxLength="200"
                placeholder="Optional reason for denial or audit note"
              />
            </label>

            <button className="primary" type="submit">
              Record access event
            </button>
          </form>
        </Panel>

        <Panel title="Recent access events">
          <div className="work-orders">
            {access.events?.slice(0, 10).map(ev => (
              <div className="work-order" key={ev.id}>
                <div>
                  <b>{ev.person_label} · {ev.event_type}</b>
                  <small>
                    {ev.badge_ref} · {ev.room_code} {ev.room_name} ·
                    {' '}{new Date(ev.occurred_at).toLocaleString()}
                    <br />
                    {ev.reason || 'No additional note'}
                  </small>
                </div>

                <span className={`severity ${
                  ev.decision === 'Denied' ? 'critical' : 'healthy'
                }`}>
                  {ev.decision}
                </span>
              </div>
            ))}

            {!access.events?.length && (
              <p className="empty">
                No access events yet. Record a demo event to begin the audit trail.
              </p>
            )}
          </div>
        </Panel>
      </div>

      <Panel title="Visitor movement history">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Visitor</th>
                <th>Badge</th>
                <th>Movement</th>
                <th>Location</th>
                <th>Decision</th>
                <th>Time</th>
              </tr>
            </thead>

            <tbody>
              {visitors.map(v => (
                <tr key={v.id}>
                  <td>{v.person_label}</td>
                  <td>{v.badge_ref}</td>
                  <td>{v.event_type}</td>
                  <td>{v.room_code} · {v.room_name}</td>
                  <td>
                    <span className={`severity ${
                      v.decision === 'Denied' ? 'critical' : 'healthy'
                    }`}>
                      {v.decision}
                    </span>
                  </td>
                  <td>{new Date(v.occurred_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>

          {!visitors.length && (
            <p className="empty">No visitor movement records yet.</p>
          )}
        </div>
      </Panel>

      <p className="muted">
        <Activity size={13} />
        {' '}Demo workflow only: access events are manually recorded and
        stored in SQLite. No real badge reader, door controller, CCTV
        or physical access decision is connected.
      </p>
    </>
  );
}
