
import pandas as pd
import random
from pathlib import Path

random.seed(42)

data = []

for i in range(1000):

    # Normal agent activity
    requests = max(2, int(random.gauss(18, 6)))
    error_rate = round(random.uniform(0, 0.10), 2)
    response_time = max(80, int(random.gauss(250, 60)))
    token_usage = max(80, int(random.gauss(600, 150)))
    external_calls = random.randint(1, 5)

    label = 0

    if random.random() < 0.10:

        label = 1

        anomaly_type = random.choice([
            "traffic", "errors", "latency",
            "tokens", "external", "combined"
        ])

        if anomaly_type == "traffic":
            requests = random.randint(65, 100)

        elif anomaly_type == "errors":
            error_rate = round(random.uniform(0.35, 0.70), 2)

        elif anomaly_type == "latency":
            response_time = random.randint(1000, 2000)

        elif anomaly_type == "tokens":
            token_usage = random.randint(2500, 4500)

        elif anomaly_type == "external":
            external_calls = random.randint(12, 20)

        elif anomaly_type == "combined":
            requests = random.randint(65, 100)
            error_rate = round(random.uniform(0.35, 0.70), 2)
            external_calls = random.randint(12, 20)

    data.append([
        f"agent_{random.randint(1, 10)}",
        requests,
        error_rate,
        response_time,
        token_usage,
        external_calls,
        label
    ])

columns = [
    "agent_id",
    "requests_per_minute",
    "error_rate",
    "response_time_ms",
    "token_usage",
    "external_calls",
    "is_suspicious"
]

df = pd.DataFrame(data, columns=columns)

data_dir = Path(__file__).resolve().parent / "data"
data_dir.mkdir(exist_ok=True)

df.to_csv(data_dir / "agent_logs.csv", index=False)

print("AgentSentinel dataset generated!")
print("Total records:", len(df))
print("Suspicious records:", df["is_suspicious"].sum())
print("Normal records:", (df["is_suspicious"] == 0).sum())
