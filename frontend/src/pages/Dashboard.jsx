
import { useEffect, useState } from "react";

import {
  getSummary,
  getActivities,
  getAlerts
} from "../services/api";

import Sidebar from "../components/Sidebar";
import Navbar from "../components/Navbar";
import StatCard from "../components/StatCard";
import ActivityChart from "../components/ActivityChart";
import AlertsTable from "../components/AlertsTable";

import {
  Activity,
  AlertTriangle,
  ShieldCheck
} from "lucide-react";

function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [activities, setActivities] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      getSummary(),
      getActivities(),
      getAlerts()
    ])
      .then(([summaryRes, activityRes, alertRes]) => {
        setSummary(summaryRes.data);
        setActivities(activityRes.data);
        setAlerts(alertRes.data);
      })
      .catch(() => {
        setError("Unable to connect to backend");
      });
  }, []);

  return (
    <div className="app-layout">
      <Sidebar />

      <main className="main-content">
        <Navbar />

        <section className="welcome">
          <h2>Security Overview</h2>
          <p>Observe. Detect. Understand.</p>
        </section>

        <h2 className="section-title">Overview Statistics</h2>

        {error && <p className="error">{error}</p>}

        {summary ? (
          <section className="cards">
            <StatCard
              title="Total Activities"
              value={summary.total_activities}
              icon={Activity}
              color="#38bdf8"
            />

            <StatCard
              title="Security Alerts"
              value={summary.total_alerts}
              icon={AlertTriangle}
              color="#fb7185"
            />

            <StatCard
              title="Normal Activities"
              value={summary.normal_activities}
              icon={ShieldCheck}
              color="#4ade80"
            />
          </section>
        ) : (
          <p>Loading statistics...</p>
        )}

        <section className="dashboard-grid">
          <ActivityChart activities={activities} />
        </section>

        <AlertsTable alerts={alerts} />
      </main>
    </div>
  );
}

export default Dashboard;
