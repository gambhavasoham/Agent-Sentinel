
function AlertsTable({ alerts = [] }) {
  return (
    <div className="table-card" id="alerts">
      <h3>Recent Security Alerts</h3>

      <div className="table-container">
        <table>
          <thead>
            <tr>
              <th>Agent ID</th>
              <th>MAD</th>
              <th>Isolation Forest</th>
              <th>Random Forest</th>
              <th>Risk Level</th>
              <th>Unusual Features</th>
            </tr>
          </thead>

          <tbody>
            {alerts.length === 0 ? (
              <tr>
                <td colSpan="6">No alerts found</td>
              </tr>
            ) : (
              alerts.map((alert) => (
                <tr key={alert.id}>
                  <td>{alert.agent_id}</td>

                  <td>
                    {alert.mad_is_anomaly ? "Detected" : "Normal"}
                  </td>

                  <td>
                    {alert.v8_is_anomaly ? "Detected" : "Normal"}
                  </td>

                  <td>
                    {alert.rf_is_anomaly ? "Detected" : "Normal"}
                    <br />
                    <small>
                      Probability:{" "}
                      {alert.rf_probability == null
                        ? "N/A"
                        : `${(alert.rf_probability * 100).toFixed(1)}%`}
                    </small>
                  </td>

                  <td>
                    <span
                      className={`severity severity-${(
                        alert.risk_level || "low"
                      ).toLowerCase()}`}
                    >
                      {alert.risk_level || "Low"}
                    </span>
                  </td>

                  <td>{alert.unusual_features}</td>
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
