
function AlertsTable({ alerts = [] }) {
  return (
    <div className="table-card" id="alerts">
      <h3>Recent Security Alerts</h3>

      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Agent ID</th>
              <th>Anomaly Score</th>
              <th>Unusual Features</th>
              <th>Status</th>
            </tr>
          </thead>

          <tbody>
            {alerts.length === 0 ? (
              <tr>
                <td colSpan="4">No alerts found</td>
              </tr>
            ) : (
              alerts.map((alert) => (
                <tr key={alert.id}>
                  <td>{alert.agent_id}</td>
                  <td>{alert.anomaly_score}/5</td>
                  <td>{alert.unusual_features}</td>
                  <td>
                    <span className="alert-badge">
                      Anomaly
                    </span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default AlertsTable;
