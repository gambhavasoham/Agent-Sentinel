
from pathlib import Path
import csv
import json
import random
import statistics

BASE_DIR = Path(__file__).resolve().parent

FEATURES = [
    "requests_per_minute",
    "error_rate",
    "response_time_ms",
    "token_usage",
    "external_calls"
]

random.seed(42)

with open(BASE_DIR / "data" / "agent_logs.csv") as f:
    rows = list(csv.DictReader(f))

# Shuffle and split dataset
random.shuffle(rows)

split = int(len(rows) * 0.8)

train_data = rows[:split]
test_data = rows[split:]

# Train using normal records only
normal = [
    row for row in train_data
    if row["is_suspicious"] == "0"
]

model = {}

for feature in FEATURES:

    values = [float(row[feature]) for row in normal]

    median = statistics.median(values)

    deviations = [
        abs(x - median) for x in values
    ]

    mad = statistics.median(deviations)

    model[feature] = {
        "median": median,
        "mad": mad
    }

# Save model
model_dir = BASE_DIR / "models"
model_dir.mkdir(exist_ok=True)

with open(model_dir / "agent_model.json", "w") as f:
    json.dump(model, f, indent=4)

# Save unseen test data
test_path = BASE_DIR / "data" / "test_logs.csv"

with open(test_path, "w", newline="") as f:

    writer = csv.DictWriter(
        f,
        fieldnames=rows[0].keys()
    )

    writer.writeheader()
    writer.writerows(test_data)

print("AgentSentinel baseline created!")
print("Training records:", len(train_data))
print("Normal training records:", len(normal))
print("Testing records:", len(test_data))
print("Model saved successfully!")
