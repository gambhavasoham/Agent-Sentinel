
import { useEffect, useState } from "react";
import axios from "axios";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  Label,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Legend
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
const PAGE_SIZE = 100;

const riskColors = {
  Normal: "#39FF14",
  "Low Risk": "#FFFF00",
  "Medium Risk": "#FF8C00",
  "High Risk": "#FF1744",
  "Critical Risk": "#D500F9"
};

// Format anomaly score safely
function formatAnomalyScore(score) {
  if (score === null || score === undefined || score === "") {
    return "N/A";
  }

  const value = Number(score);

  return Number.isFinite(value) ? `${value}/5` : "N/A";
}

function detectorStatus(value) {
  if (value === null || value === undefined) {
    return "Not recorded";
  }

  return Number(value) === 1 ? "Detected" : "Not detected";
}

function getDetectedBy(record) {
  const algorithms = [];

  if (Number(record.mad_is_anomaly) === 1) {
    algorithms.push("MAD");
  }

  if (Number(record.v8_is_anomaly) === 1) {
    algorithms.push("Isolation Forest V8");
  }

  if (Number(record.rf_is_anomaly) === 1) {
    algorithms.push("Random Forest V1");
  }

  return algorithms.length > 0
    ? algorithms.join(", ")
    : "Not recorded";
}

function getRiskCategory(record) {
  const hasDetectorData =
    record.mad_is_anomaly != null ||
    record.v8_is_anomaly != null ||
    record.rf_is_anomaly != null;

  if (!hasDetectorData) {
    return Number(record.is_anomaly) === 1
      ? "Unclassified"
      : "Normal";
  }

  const mad = Number(record.mad_is_anomaly) === 1;
  const rf = Number(record.rf_is_anomaly) === 1;
  const v8 = Number(record.v8_is_anomaly) === 1;

  if (mad && rf && v8) return "Critical Risk";
  if (mad && rf) return "High Risk";
  if (mad || rf) return "Medium Risk";
  if (v8) return "Low Risk";

  return "Normal";
}

function App() {
  const [summary, setSummary] = useState({});
  const [activities, setActivities] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [riskDistribution, setRiskDistribution] = useState({});

  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [backendOnline, setBackendOnline] = useState(false);

  const [alertSearch, setAlertSearch] = useState("");
  const [alertSeverity, setAlertSeverity] = useState("");

  const [selectedAlert, setSelectedAlert] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState("");

  // Independent pagination for activities and alerts
  const [activityOffset, setActivityOffset] = useState(0);
  const [alertOffset, setAlertOffset] = useState(0);

  const [visibleActivityCount, setVisibleActivityCount] = useState(10);

  const [form, setForm] = useState({
    agent_id: "agent_test",
    requests_per_minute: 20,
    error_rate: 0.05,
    response_time_ms: 250,
    token_usage: 500,
    external_calls: 3
  });

  // Load dashboard data
  async function loadDashboard() {
    const [s, a, al, risk] = await Promise.all([
      axios.get(`${API}/api/summary`),

      axios.get(`${API}/api/activities`, {
        params: {
          limit: PAGE_SIZE,
          offset: activityOffset
        }
      }),

      axios.get(`${API}/api/alerts`, {
        params: {
          search: alertSearch,
          severity: alertSeverity,
          limit: PAGE_SIZE,
          offset: alertOffset
        }
      }),

      axios.get(`${API}/api/risk-distribution`)
    ]);

    setSummary(s.data);
    setActivities(Array.isArray(a.data) ? a.data : []);
    setAlerts(Array.isArray(al.data) ? al.data : []);
    setRiskDistribution(risk.data || {});
  }

  // Automatic dashboard refresh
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
  }, [alertSearch, alertSeverity, activityOffset, alertOffset]);

  // Open alert details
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

  // Full database risk distribution
  const riskData = Object.keys(riskColors).map(name => ({
    name,
    value: Number(riskDistribution[name] || 0)
  }));

  const visibleRiskData = riskData.filter(
    item => item.value > 0
  );

  const totalActiveAnomalies = riskData
    .filter(item => item.name !== "Normal")
    .reduce((total, item) => total + item.value, 0);

  const totalRiskActivities = riskData.reduce(
    (total, item) => total + item.value, 0
  );

  // Trend data from the currently loaded activity batch
  const timeGroups = {};

  activities.forEach(activity => {
    if (!activity.created_at) return;

    const timestamp = new Date(activity.created_at);

    if (Number.isNaN(timestamp.getTime())) return;

    const minuteKey = new Date(
      Math.floor(timestamp.getTime() / 60000) * 60000
    ).toISOString();

    const category = getRiskCategory(activity);

    if (!riskColors[category]) return;

    if (!timeGroups[minuteKey]) {
      timeGroups[minuteKey] = {
        timestamp: minuteKey,
        Normal: 0,
        "Low Risk": 0,
        "Medium Risk": 0,
        "High Risk": 0,
        "Critical Risk": 0
      };
    }

    timeGroups[minuteKey][category]++;
  });

  const trendData = Object.values(timeGroups).sort(
    (a, b) =>
      new Date(a.timestamp) - new Date(b.timestamp)
  );

  // Show 10 activities at a time within the loaded batch
  const displayedActivities = activities.slice(
    0,
    visibleActivityCount
  );

  function handleChange(e) {
    setForm({
      ...form,
      [e.target.name]: e.target.value
    });
  }

  // Activity pagination
  function nextActivityPage() {
    setActivityOffset(prev => prev + PAGE_SIZE);
    setVisibleActivityCount(10);
  }

  function previousActivityPage() {
    setActivityOffset(prev => Math.max(0, prev - PAGE_SIZE));
    setVisibleActivityCount(10);
  }

  // Alert pagination
  function nextAlertPage() {
    setAlertOffset(prev => prev + PAGE_SIZE);
  }

  function previousAlertPage() {
    setAlertOffset(prev => Math.max(0, prev - PAGE_SIZE));
  }

  // Analyse agent activity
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
    setAlertOffset(0);
  }

  // Reset alert pagination when filters change
  function handleAlertSearchChange(value) {
    setAlertSearch(value);
    setAlertOffset(0);
  }

  function handleAlertSeverityChange(value) {
    setAlertSeverity(value);
    setAlertOffset(0);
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

          {/* ACTIVITY RISK DISTRIBUTION */}

          <div className="chart-card risk-distribution-card">

            {totalRiskActivities > 0 ? (
              <div className="risk-distribution-layout">

                <div className="risk-info">
                  <h3>Activity Risk Distribution</h3>

                  <p>
                    Risk classification of all database activities
                  </p>

                  <div className="risk-legend">
                    {riskData.map(item => (
                      <div
                        className="risk-legend-item"
                        key={item.name}
                      >
                        <span
                          className="risk-dot"
                          style={{
                            backgroundColor: riskColors[item.name],
                            boxShadow: `0 0 10px ${riskColors[item.name]}`
                          }}
                        />

                        <span>
                          {item.name}: {item.value}
                        </span>
                      </div>
                    ))}
                  </div>

                  <p>
                    Total classified activities: {totalRiskActivities}
                  </p>
                </div>

                <div className="risk-pie-container">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={visibleRiskData}
                        dataKey="value"
                        nameKey="name"
                        cx="50%"
                        cy="50%"
                        innerRadius={80}
                        outerRadius={125}
                        paddingAngle={3}
                        label={({ name, value }) =>
                          `${name}: ${value}`
                        }
                      >
                        {visibleRiskData.map(entry => (
                          <Cell
                            key={entry.name}
                            fill={riskColors[entry.name]}
                            stroke={riskColors[entry.name]}
                            strokeWidth={2}
                          />
                        ))}

                        <Label
                          position="center"
                          content={({ viewBox }) => {
                            const { cx, cy } = viewBox;

                            return (
                              <g>
                                <text
                                  x={cx}
                                  y={cy - 8}
                                  textAnchor="middle"
                                  fill="#ffffff"
                                  fontSize="23"
                                  fontWeight="bold"
                                >
                                  {totalActiveAnomalies}
                                </text>

                                <text
                                  x={cx}
                                  y={cy + 14}
                                  textAnchor="middle"
                                  fill="#94a3b8"
                                  fontSize="11"
                                >
                                  Active Anomalies
                                </text>
                              </g>
                            );
                          }}
                        />
                      </Pie>

                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>

              </div>
            ) : (
              <p>No activities available yet.</p>
            )}

          </div>

          {/* AGENT ANOMALY TRENDS */}

          <div className="chart-card trend-chart-card">
            <h3>Agent Anomaly Trends</h3>
            <p>Risk-level activity over time (current activity batch)</p>

            {trendData.length > 0 ? (
              <ResponsiveContainer width="100%" height={400}>
                <LineChart
                  data={trendData}
                  margin={{
                    top: 20,
                    right: 25,
                    left: 10,
                    bottom: 20
                  }}
                >
                  <CartesianGrid
                    stroke="#263b55"
                    strokeDasharray="4 4"
                  />

                  <XAxis
                    dataKey="timestamp"
                    tickFormatter={value =>
                      new Date(value).toLocaleTimeString([], {
                        hour: "2-digit",
                        minute: "2-digit"
                      })
                    }
                    stroke="#94a3b8"
                    tick={{ fill: "#cbd5e1", fontSize: 11 }}
                    minTickGap={25}
                  />

                  <YAxis
                    allowDecimals={false}
                    stroke="#94a3b8"
                    tick={{ fill: "#cbd5e1", fontSize: 11 }}
                    label={{
                      value: "Activity Count",
                      angle: -90,
                      position: "insideLeft",
                      fill: "#cbd5e1"
                    }}
                  />

                  <Tooltip
                    labelFormatter={value =>
                      new Date(value).toLocaleString()
                    }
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
                    dataKey="Normal"
                    stroke="#39FF14"
                    strokeWidth={3}
                    dot={false}
                    activeDot={{ r: 6 }}
                    connectNulls
                  />

                  <Line
                    type="monotone"
                    dataKey="Low Risk"
                    stroke="#FFFF00"
                    strokeWidth={3}
                    dot={false}
                    activeDot={{ r: 6 }}
                    connectNulls
                  />

                  <Line
                    type="monotone"
                    dataKey="Medium Risk"
                    stroke="#FF8C00"
                    strokeWidth={3}
                    dot={false}
                    activeDot={{ r: 6 }}
                    connectNulls
                  />

                  <Line
                    type="monotone"
                    dataKey="High Risk"
                    stroke="#FF1744"
                    strokeWidth={3}
                    dot={false}
                    activeDot={{ r: 6 }}
                    connectNulls
                  />

                  <Line
                    type="monotone"
                    dataKey="Critical Risk"
                    stroke="#D500F9"
                    strokeWidth={3}
                    dot={false}
                    activeDot={{ r: 6 }}
                    connectNulls
                  />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <p>No timestamped activity data available yet.</p>
            )}
          </div>

        </section>

        {/* AGENT ACTIVITY ANALYSIS */}

        <section className="analysis-card">
          <h3>Agent Activity Analysis</h3>
          <p>Enter activity metrics to analyse an agent.</p>

          <div className="analysis-layout">

            <div className="analysis-input">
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
            </div>

            <div className="analysis-output">
              {result ? (
                <div className="result-box">
                  <h3>Analysis Result</h3>

                  <p>Agent: <strong>{result.agent_id}</strong></p>

                  <p>
                    Anomaly Score: {formatAnomalyScore(result.anomaly_score)}
                  </p>

                  <p>
                    Status: <strong>
                      {result.is_anomaly
                        ? "Unusual Activity Detected"
                        : "Normal Activity"}
                    </strong>
                  </p>

                  <p>
                    <strong>Risk Level:</strong>{" "}
                    {result.risk_level || result.severity || "Not recorded"}
                  </p>

                  <p>
                    <strong>Detected By:</strong>{" "}
                    {getDetectedBy(result)}
                  </p>

                  <p>
                    <strong>MAD:</strong>{" "}
                    {detectorStatus(result.mad_is_anomaly)}
                  </p>

                  <p>
                    <strong>Isolation Forest V8:</strong>{" "}
                    {detectorStatus(result.v8_is_anomaly)}
                  </p>

                  <p>
                    <strong>Random Forest V1:</strong>{" "}
                    {detectorStatus(result.rf_is_anomaly)}
                  </p>

                  <p>
                    <strong>Random Forest Probability:</strong>{" "}
                    {result.rf_probability == null
                      ? "Not recorded"
                      : `${(result.rf_probability * 100).toFixed(1)}%`}
                  </p>

                  <p>
                    Unusual Features:{" "}
                    {Array.isArray(result.unusual_features)
                      ? result.unusual_features.join(", ") || "None"
                      : result.unusual_features || "None"}
                  </p>
                </div>
              ) : (
                <div className="result-placeholder">
                  <Activity size={35} />
                  <h3>Analysis Results</h3>
                  <p>
                    Submit agent activity to view detector results here.
                  </p>
                </div>
              )}
            </div>

          </div>
        </section>

        {/* RECENT ACTIVITIES */}

        <div className="table-card">
          <h3>Recent Agent Activities</h3>

          <p>
            Batch {Math.floor(activityOffset / PAGE_SIZE) + 1}
            {" · "}
            Records {activityOffset + 1}–{activityOffset + activities.length}
          </p>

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
                      {Number(activity.is_anomaly) === 1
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
            Showing {displayedActivities.length} of {activities.length} activities in this batch
          </p>

          {activities.length > visibleActivityCount && (
            <button
              className="load-more-btn"
              onClick={() => setVisibleActivityCount(prev => prev + 10)}
            >
              Load More
            </button>
          )}

          <div className="pagination-controls">
            <button
              onClick={previousActivityPage}
              disabled={activityOffset === 0}
            >
              Previous 100
            </button>

            <button
              onClick={nextActivityPage}
              disabled={activities.length < PAGE_SIZE}
            >
              Next 100
            </button>
          </div>
        </div>

        {/* RECENT SECURITY ALERTS */}

        <div className="table-card">
          <h3>Recent Security Alerts</h3>

          <div className="alert-filters">
            <input
              type="text"
              placeholder="Search agent or unusual feature..."
              value={alertSearch}
              onChange={e => handleAlertSearchChange(e.target.value)}
            />

            <select
              value={alertSeverity}
              onChange={e => handleAlertSeverityChange(e.target.value)}
            >
              <option value="">All Severities</option>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>

            <button onClick={clearAlertFilters}>
              Clear Filters
            </button>
          </div>

          <p>
            Batch {Math.floor(alertOffset / PAGE_SIZE) + 1}
            {" · "}
            Showing {alerts.length} alerts in this batch
          </p>

          <p>
            <small>Click an alert row to investigate.</small>
          </p>

          <div className="table-container">
            <table>
              <thead>
                <tr>
                  <th>Agent ID</th>
                  <th>Score</th>
                  <th>Severity</th>
                  <th>Detected By</th>
                  <th>Unusual Features</th>
                  <th>Date & Time</th>
                </tr>
              </thead>

              <tbody>
                {alerts.map(alert => {
                  const severity =
                    alert.severity || alert.risk_level || "Low";

                  const level = severity.toLowerCase();

                  return (
                    <tr
                      key={alert.id}
                      onClick={() => openAlert(alert.id)}
                      title="Click to view alert details"
                      style={{ cursor: "pointer" }}
                    >
                      <td>{alert.agent_id}</td>

                      <td>
                        {formatAnomalyScore(alert.anomaly_score)}
                      </td>

                      <td>
                        <span className={`severity severity-${level}`}>
                          {severity}
                        </span>
                      </td>

                      <td>{getDetectedBy(alert)}</td>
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
                    <td colSpan="6">No matching alerts found</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="pagination-controls">
            <button
              onClick={previousAlertPage}
              disabled={alertOffset === 0}
            >
              Previous 100
            </button>

            <button
              onClick={nextAlertPage}
              disabled={alerts.length < PAGE_SIZE}
            >
              Next 100
            </button>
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
              maxHeight: "85vh",
              overflowY: "auto",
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
                <p>
                  <strong>Alert ID:</strong> {selectedAlert.id}
                </p>

                <p>
                  <strong>Agent ID:</strong> {selectedAlert.agent_id}
                </p>

                <p>
                  <strong>Severity:</strong>{" "}
                  {selectedAlert.severity || selectedAlert.risk_level || "Not recorded"}
                </p>

                <p>
                  <strong>Anomaly Score:</strong>{" "}
                  {formatAnomalyScore(selectedAlert.anomaly_score)}
                </p>

                <hr />

                <h3>Algorithm Detection Results</h3>

                <p>
                  <strong>Detected By:</strong>{" "}
                  {getDetectedBy(selectedAlert)}
                </p>

                <p>
                  <strong>MAD:</strong>{" "}
                  {detectorStatus(selectedAlert.mad_is_anomaly)}
                </p>

                <p>
                  <strong>Isolation Forest V8:</strong>{" "}
                  {detectorStatus(selectedAlert.v8_is_anomaly)}
                </p>

                <p>
                  <strong>Random Forest V1:</strong>{" "}
                  {detectorStatus(selectedAlert.rf_is_anomaly)}
                </p>

                <p>
                  <strong>Random Forest Probability:</strong>{" "}
                  {selectedAlert.rf_probability == null
                    ? "Not recorded"
                    : `${(selectedAlert.rf_probability * 100).toFixed(1)}%`}
                </p>

                <hr />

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
