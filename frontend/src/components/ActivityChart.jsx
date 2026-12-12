
import {
  PieChart,
  Pie,
  Cell,
  Tooltip,
  ResponsiveContainer,
  Legend
} from "recharts";

function ActivityChart({ activities = [] }) {
  const COLORS = {
    Normal: "#39FF14",
    "Low Risk": "#FFFF00",
    "Medium Risk": "#FF8C00",
    "High Risk": "#FF1744",
    "Critical Risk": "#D500F9"
  };

  const counts = {
    Normal: 0,
    "Low Risk": 0,
    "Medium Risk": 0,
    "High Risk": 0,
    "Critical Risk": 0
  };

  activities.forEach((item) => {
    const mad = Number(item.mad_is_anomaly ?? item.is_anomaly ?? 0);
    const rf = Number(item.rf_is_anomaly ?? 0);
    const v8 = Number(item.v8_is_anomaly ?? 0);

    if (mad && rf && v8) counts["Critical Risk"]++;
    else if (mad && rf) counts["High Risk"]++;
    else if (mad || rf) counts["Medium Risk"]++;
    else if (v8) counts["Low Risk"]++;
    else counts.Normal++;
  });

  const data = Object.entries(counts).map(([name, value]) => ({
    name,
    value
  }));

  return (
    <div className="chart-card">
      <h3>Activity Risk Distribution</h3>

      <ResponsiveContainer width="100%" height={320}>
        <PieChart>
          <Pie
            data={data}
            dataKey="value"
            nameKey="name"
            cx="50%"
            cy="50%"
            outerRadius={105}
            paddingAngle={3}
            label
          >
            {data.map((entry) => (
              <Cell
                key={entry.name}
                fill={COLORS[entry.name]}
                stroke={COLORS[entry.name]}
                strokeWidth={2}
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
