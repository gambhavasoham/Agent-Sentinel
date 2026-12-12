
import pandas as pd
import random
from pathlib import Path

random.seed(42)

data = []

# Generate records for each scenario
scenarios = {
    "Normal": 60,
    "Low": 30,
    "Medium": 40,
    "High": 30,
    "Critical": 40
}

for category, count in scenarios.items():

    for i in range(count):

        # Normal starting values
        requests = max(2, int(random.gauss(18, 6)))
        error_rate = round(random.uniform(0.01, 0.08), 2)
        response_time = max(80, int(random.gauss(250, 50)))
        token_usage = max(80, int(random.gauss(600, 120)))
        external_calls = random.randint(1, 5)

        label = 0 if category == "Normal" else 1

        if category == "Low":
            requests = random.randint(25, 35)
            error_rate = round(random.uniform(0.08, 0.15), 2)

        elif category == "Medium":
            feature = random.choice(["traffic", "errors", "latency", "tokens"])

            if feature == "traffic":
                requests = random.randint(45, 60)
            elif feature == "errors":
                error_rate = round(random.uniform(0.20, 0.35), 2)
            elif feature == "latency":
                response_time = random.randint(700, 1000)
            elif feature == "tokens":
                token_usage = random.randint(1500, 2200)

        elif category == "High":
            requests = random.randint(60, 85)
            error_rate = round(random.uniform(0.30, 0.50), 2)
            external_calls = random.randint(10, 16)

        elif category == "Critical":
            requests = random.randint(85, 120)
            error_rate = round(random.uniform(0.50, 0.80), 2)
            response_time = random.randint(1500, 2500)
            token_usage = random.randint(3000, 5000)
            external_calls = random.randint(17, 25)

        data.append([
            f"agent_{random.randint(1, 20)}",
            requests,
            error_rate,
            response_time,
            token_usage,
            external_calls,
            label,
            category
        ])

columns = [
    "agent_id",
    "requests_per_minute",
    "error_rate",
    "response_time_ms",
    "token_usage",
    "external_calls",
    "is_suspicious",
    "scenario_category"
]

df = pd.DataFrame(data, columns=columns)

# Shuffle records
df = df.sample(frac=1, random_state=42).reset_index(drop=True)

# Save separately in the existing DATA folder
data_dir = Path(__file__).resolve().parent / "DATA"
data_dir.mkdir(exist_ok=True)

output_file = data_dir / "risk_test_logs.csv"
df.to_csv(output_file, index=False)

print("AgentSentinel test dataset generated!")
print("Total records:", len(df))
print("\nScenario distribution:")
print(df["scenario_category"].value_counts())
print("\nSaved at:", output_file)
