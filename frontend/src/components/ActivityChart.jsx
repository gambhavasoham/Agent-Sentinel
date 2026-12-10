
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  Legend
} from "recharts";

function ActivityChart({ activities = [] }) {
  const normal = activities.filter(
    (item) => item.is_anomaly === 0
  ).length;

  const unusual = activities.filter(
    (item) => item.is_anomaly === 1
  ).length;

  const data = [
    { name: "Normal", value: normal },
    { name: "Anomalous", value: unusual }
  ];

  const COLORS = ["#22c55e", "#f43f5e"];

  return (
    <div className="chart-card">
      <h3>Activity Distribution</h3>

      <ResponsiveContainer width="100%" height={280}>
        <PieChart>
          <Pie
            data={data}
            dataKey="value"
            nameKey="name"
            cx="50%"
            cy="50%"
            outerRadius={90}
            label
          >
            {data.map((entry, index) => (
              <Cell
                key={entry.name}
                fill={COLORS[index]}
              />
            ))}
          </Pie>

          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

export default ActivityChart;
