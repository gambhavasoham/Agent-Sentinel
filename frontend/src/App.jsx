
import { useEffect, useState } from "react";
import axios from "axios";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  Cell
} from "recharts";
import {
  ShieldCheck,
  LayoutDashboard,
  Activity,
  AlertTriangle,
  Search,
  Settings,
  Bell,
  X
} from "lucide-react";

const API = "http://localhost:8000";

const severityColors = {
  Low: "#22c55e",
  Medium: "#f59e0b",
  High: "#ef4444"
};

function App() {
  const [summary, setSummary] = useState({});
  const [activities, setActivities] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [backendOnline, setBackendOnline] = useState(false);

  const [alertSearch, setAlertSearch] = useState("");
  const [alertSeverity, setAlertSeverity] = useState("");

  const [selectedAlert, setSelectedAlert] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");

  const [visibleActivityCount, setVisibleActivityCount] = useState(10);

  const [form, setForm] = useState({
    agent_id: "agent_test",
    requests_per_minute: 20,
    error_rate: 0.05,
    response_time_ms: 250,
    token_usage: 500,
    external_calls: 3
  });

  async function loadDashboard() {
    const [s, a, al] = await Promise.all([
      axios.get(`${API}/api/summary`),
      axios.get(`${API}/api/activities`),
      axios.get(`${API}/api/alerts`, {
        params: {
          search: alertSearch,
          severity: alertSeverity,
          limit: 100
        }
      })
    ]);

    setSummary(s.data);
    setActivities(a.data);
    setAlerts(al.data);
  }

  useEffect(() => {
    const refreshDashboard = () => {
      loadDashboard()
        .then(() => {
          setError("");
          setBackendOnline(true);
        })
        .catch(() => {
          setError("Backend connection failed");
          setBackendOnline(false);
        });
    };

    refreshDashboard();

    const timer = setInterval(refreshDashboard, 5000);
    return () => clearInterval(timer);
  }, [alertSearch, alertSeverity]);

  async function openAlert(alertId) {
    setSelectedAlert(null);
    setDetailError("");
    setDetailLoading(true);

    try {
      const response = await axios.get(
        `${API}/api/alerts/${alertId}`
      );
      setSelectedAlert(response.data);
    } catch {
      setDetailError("Could not load alert details.");
    }

    setDetailLoading(false);
  }

  function closeAlert() {
    setSelectedAlert(null);
    setDetailError("");
  }

  // Activity statistics
  const normal = activities.filter(
    x => x.is_anomaly === 0
  ).length;

  const unusual = activities.filter(
    x => x.is_anomaly === 1
  ).length;

  const displayedActivities = activities.slice(
    0,
    visibleActivityCount
  );

  // Activity trend
  const trendData = (() => {
    const groups = {};

    activities.forEach(item => {
      if (!item.created_at) return;

      const date = new Date(item.created_at);
      if (isNaN(date.getTime())) return;

      date.setSeconds(0, 0);
      const key = date.toISOString();

      if (!groups[key]) {
        groups[key] = {
          time: date.toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit"
          }),
          normal: 0,
          unusual: 0
        };
      }

      if (item.is_anomaly === 1) {
        groups[key].unusual++;
      } else {
        groups[key].normal++;
      }
    });

    return Object.entries(groups)
      .sort(([a], [b]) => new Date(a) - new Date(b))
      .slice(-10)
      .map(([, value]) => value);
  })();

  // Severity chart data
  const severityData = ["Low", "Medium", "High"].map(level => ({
    severity: level,
    count: alerts.filter(
      alert =>
        alert.severity?.toLowerCase() === level.toLowerCase()
    ).length
  }));

  function handleChange(e) {
    setForm({
      ...form,
      [e.target.name]: e.target.value
    });
  }

  async function handleAnalyse(e) {
    e.preventDefault();
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await axios.post(
        `${API}/api/analyse`,
        {
          agent_id: form.agent_id,
          requests_per_minute: Number(form.requests_per_minute),
          error_rate: Number(form.error_rate),
          response_time_ms: Number(form.response_time_ms),
          token_usage: Number(form.token_usage),
          external_calls: Number(form.external_calls)
        }
      );

      setResult(response.data);
      await loadDashboard();
    } catch (err) {
      setError(
        err.response?.data?.detail
          ? JSON.stringify(err.response.data.detail)
          : "Analysis failed. Check backend connection."
      );
    }

    setLoading(false);
  }

  function clearAlertFilters() {
    setAlertSearch("");
    setAlertSeverity("");
  }

  return (
    <div className="app-layout">

      <aside className="sidebar">
        <h2 className="logo">
          <ShieldCheck /> AgentSentinel
        </h2>

        <p className="menu-title">MONITORING</p>
        <a className="active"><LayoutDashboard /> Overview</a>
        <a><Activity /> Activities</a>
        <a><AlertTriangle /> Security Alerts</a>
        <a><Search /> Agent Analysis</a>

        <p className="menu-title">SYSTEM</p>
        <a><Settings /> Settings</a>

        <div className="sidebar-status">
          ● Monitoring Active
        </div>
      </aside>

      <main className="main-content">

        <header className="navbar">
          <strong>AgentSentinel Monitoring</strong>

          <span>
            <span className={backendOnline ? "online" : "offline"}>
              ● {backendOnline ? "Backend Online" : "Backend Offline"}
            </span>
            <Bell /> Admin
          </span>
        </header>

        <section className="welcome">
          <h2>Security Overview</h2>
          <p>Observe. Detect. Understand.</p>
        </section>

        <h3>Overview Statistics</h3>

        {error && <p className="error">{error}</p>}

        <section className="cards">
          <div className="card">
            <p>Total Activities</p>
            <h2>{summary.total_activities ?? 0}</h2>
          </div>

          <div className="card">
            <p>Security Alerts</p>
            <h2>{summary.total_alerts ?? 0}</h2>
          </div>

          <div className="card">
            <p>Normal Activities</p>
            <h2>{summary.normal_activities ?? 0}</h2>
          </div>
        </section>

        {/* DASHBOARD CHARTS */}

        <section className="dashboard-grid">

          <div className="chart-card">
            <h3>Activity Distribution</h3>
            <p>Latest loaded activities</p>

            <div className="chart">
              <div
                className="normal-bar"
                style={{
                  width: `${
                    normal + unusual
                      ? normal / (normal + unusual) * 100
                      : 0
                  }%`
                }}
              />

              <div
                className="unusual-bar"
                style={{
                  width: `${
                    normal + unusual
                      ? unusual / (normal + unusual) * 100
                      : 0
                  }%`
                }}
              />
            </div>

            <p>🟢 Normal: {normal}</p>
            <p>🔴 Anomalous: {unusual}</p>
          </div>

          <div className="chart-card">
            <h3>Activity Trend</h3>
            <p>Activities recorded per minute</p>

            {trendData.length > 0 ? (
              <ResponsiveContainer width="100%" height={280}>
                <LineChart data={trendData}>
                  <CartesianGrid
                    strokeDasharray="3 3"
                    stroke="#334155"
                  />

                  <XAxis
                    dataKey="time"
                    tick={{ fill: "#94a3b8", fontSize: 12 }}
                    axisLine={{ stroke: "#475569" }}
                    tickLine={false}
                  />

                  <YAxis
                    allowDecimals={false}
                    tick={{ fill: "#94a3b8", fontSize: 12 }}
                    axisLine={false}
                    tickLine={false}
                  />

                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0f172a",
                      border: "1px solid #334155",
                      borderRadius: "8px",
                      color: "#ffffff"
                    }}
                  />

                  <Legend />

                  <Line
                    type="monotone"
                    dataKey="normal"
                    stroke="#22c55e"
                    strokeWidth={3}
                    name="Normal"
                  />

                  <Line
                    type="monotone"
                    dataKey="unusual"
                    stroke="#ef4444"
                    strokeWidth={3}
                    name="Unusual"
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <p>No timestamped activities available yet.</p>
            )}
          </div>

          {/* NEW SEVERITY CHART */}

          <div className="chart-card">
            <h3>Security Alert Severity</h3>
            <p>Distribution of currently loaded alerts</p>

            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={severityData}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#334155"
                />

                <XAxis
                  dataKey="severity"
                  tick={{ fill: "#94a3b8" }}
                  axisLine={{ stroke: "#475569" }}
                />

                <YAxis
                  allowDecimals={false}
                  tick={{ fill: "#94a3b8" }}
                  axisLine={false}
                />

                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    border: "1px solid #334155",
                    borderRadius: "8px",
                    color: "#ffffff"
                  }}
                />

                <Bar dataKey="count" name="Alerts" radius={[6, 6, 0, 0]}>
                  {severityData.map(entry => (
                    <Cell
                      key={entry.severity}
                      fill={severityColors[entry.severity]}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

        </section>

        {/* AGENT ACTIVITY ANALYSIS */}

        <section className="analysis-card">
          <h3>Agent Activity Analysis</h3>
          <p>Enter activity metrics to analyse an agent.</p>

          <form onSubmit={handleAnalyse}>
            <label>Agent ID</label>
            <input
              name="agent_id"
              value={form.agent_id}
              onChange={handleChange}
              required
            />

            <label>Requests per minute</label>
            <input
              type="number"
              min="0"
              name="requests_per_minute"
              value={form.requests_per_minute}
              onChange={handleChange}
              required
            />

            <label>Error rate (0 to 1)</label>
            <input
              type="number"
              min="0"
              max="1"
              step="0.01"
              name="error_rate"
              value={form.error_rate}
              onChange={handleChange}
              required
            />

            <label>Response time (ms)</label>
            <input
              type="number"
              min="0"
              name="response_time_ms"
              value={form.response_time_ms}
              onChange={handleChange}
              required
            />

            <label>Token usage</label>
            <input
              type="number"
              min="0"
              name="token_usage"
              value={form.token_usage}
              onChange={handleChange}
              required
            />

            <label>External calls</label>
            <input
              type="number"
              min="0"
              name="external_calls"
              value={form.external_calls}
              onChange={handleChange}
              required
            />

            <button type="submit" disabled={loading}>
              {loading ? "Analysing..." : "Analyse Activity"}
            </button>
          </form>

          {result && (
            <div className="result-box">
              <h3>Analysis Result</h3>
              <p>Agent: <strong>{result.agent_id}</strong></p>
              <p>Anomaly Score: {result.anomaly_score}/5</p>
              <p>
                Status:{" "}
                <strong>
                  {result.is_anomaly
                    ? "Unusual Activity Detected"
                    : "Normal Activity"}
                </strong>
              </p>
              <p>
                Unusual Features:{" "}
                {result.unusual_features.length
                  ? result.unusual_features.join(", ")
                  : "None"}
              </p>
            </div>
          )}
        </section>

        {/* RECENT ACTIVITIES */}

        <div className="table-card">
          <h3>Recent Agent Activities</h3>

          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Agent ID</th>
                  <th>Requests</th>
                  <th>Error Rate</th>
                  <th>Response Time</th>
                  <th>Status</th>
                  <th>Date & Time</th>
                </tr>
              </thead>

              <tbody>
                {displayedActivities.map(activity => (
                  <tr key={activity.id}>
                    <td>{activity.agent_id}</td>
                    <td>{activity.requests}</td>
                    <td>{activity.error_rate}</td>
                    <td>{activity.response_time} ms</td>
                    <td>
                      {activity.is_anomaly === 1
                        ? "Unusual"
                        : "Normal"}
                    </td>
                    <td>
                      {activity.created_at
                        ? new Date(activity.created_at).toLocaleString()
                        : "Old record"}
                    </td>
                  </tr>
                ))}

                {activities.length === 0 && (
                  <tr>
                    <td colSpan="6">No activities found</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <p>
            Showing {displayedActivities.length} of {activities.length} activities
          </p>

          {activities.length > visibleActivityCount && (
            <button
              className="load-more-btn"
              onClick={() => setVisibleActivityCount(prev => prev + 10)}
            >
              Load More
            </button>
          )}
        </div>

        {/* RECENT SECURITY ALERTS */}

        <div className="table-card">
          <h3>Recent Security Alerts</h3>

          <div className="alert-filters">
            <input
              type="text"
              placeholder="Search agent or unusual feature..."
              value={alertSearch}
              onChange={e => setAlertSearch(e.target.value)}
            />

            <select
              value={alertSeverity}
              onChange={e => setAlertSeverity(e.target.value)}
            >
              <option value="">All Severities</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </select>

            <button onClick={clearAlertFilters}>
              Clear Filters
            </button>
          </div>

          <p>Showing {alerts.length} matching alerts</p>
          <p><small>Click an alert row to investigate.</small></p>

          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Agent ID</th>
                  <th>Score</th>
                  <th>Severity</th>
                  <th>Unusual Features</th>
                  <th>Date & Time</th>
                </tr>
              </thead>

              <tbody>
                {alerts.map(alert => {
                  const level =
                    alert.severity?.toLowerCase() || "low";

                  return (
                    <tr
                      key={alert.id}
                      onClick={() => openAlert(alert.id)}
                      title="Click to view alert details"
                      style={{ cursor: "pointer" }}
                    >
                      <td>{alert.agent_id}</td>
                      <td>{alert.anomaly_score}/5</td>
                      <td>
                        <span className={`severity severity-${level}`}>
                          {alert.severity}
                        </span>
                      </td>
                      <td>{alert.unusual_features}</td>
                      <td>
                        {alert.created_at
                          ? new Date(alert.created_at).toLocaleString()
                          : "Old record"}
                      </td>
                    </tr>
                  );
                })}

                {alerts.length === 0 && (
                  <tr>
                    <td colSpan="5">No matching alerts found</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

      </main>

      {/* ALERT DETAILS MODAL */}

      {(detailLoading || detailError || selectedAlert) && (
        <div
          onClick={closeAlert}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.75)",
            display: "flex",
            justifyContent: "center",
            alignItems: "center",
            zIndex: 1000,
            padding: "20px"
          }}
        >
          <div
            onClick={e => e.stopPropagation()}
            style={{
              background: "#0f172a",
              color: "#ffffff",
              border: "1px solid #334155",
              borderRadius: "12px",
              padding: "25px",
              width: "100%",
              maxWidth: "550px",
              position: "relative"
            }}
          >
            <button
              onClick={closeAlert}
              style={{
                position: "absolute",
                top: "15px",
                right: "15px",
                background: "transparent",
                border: "none",
                color: "#ffffff",
                cursor: "pointer"
              }}
            >
              <X />
            </button>

            <h2>Security Alert Details</h2>

            {detailLoading && <p>Loading alert details...</p>}

            {detailError && (
              <p style={{ color: "#f87171" }}>
                {detailError}
              </p>
            )}

            {selectedAlert && (
              <div style={{ lineHeight: "2" }}>
                <p><strong>Alert ID:</strong> {selectedAlert.id}</p>
                <p><strong>Agent ID:</strong> {selectedAlert.agent_id}</p>
                <p><strong>Severity:</strong> {selectedAlert.severity}</p>
                <p>
                  <strong>Anomaly Score:</strong>{" "}
                  {selectedAlert.anomaly_score}/5
                </p>
                <p>
                  <strong>Unusual Features:</strong>{" "}
                  {selectedAlert.unusual_features || "None"}
                </p>
                <p>
                  <strong>Detected At:</strong>{" "}
                  {selectedAlert.created_at
                    ? new Date(selectedAlert.created_at).toLocaleString()
                    : "Old record"}
                </p>
              </div>
            )}

            <button
              onClick={closeAlert}
              style={{ marginTop: "15px" }}
            >
              Close Details
            </button>
          </div>
        </div>
      )}

    </div>
  );
}

export default App;
