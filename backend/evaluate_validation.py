
import pandas as pd

from detector import analyse_activity
from v8_inference import V8Inference
from rf_inference import RandomForestInference

# Load existing test data
df = pd.read_csv("DATA/validation_logs.csv")

v8_model = V8Inference()
rf_model = RandomForestInference()


def evaluate(actual, predicted):
    tp = sum((actual == 1) & (predicted == 1))
    tn = sum((actual == 0) & (predicted == 0))
    fp = sum((actual == 0) & (predicted == 1))
    fn = sum((actual == 1) & (predicted == 0))

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    accuracy = (tp + tn) / len(actual)
    fpr = fp / (fp + tn) if fp + tn else 0

    return (
        f"TP={tp}, TN={tn}, FP={fp}, FN={fn}\n"
        f"Precision={precision*100:.2f}% | "
        f"Recall={recall*100:.2f}% | "
        f"Accuracy={accuracy*100:.2f}% | "
        f"FPR={fpr*100:.2f}%"
    )


# Run all three models
mad_results = []
v8_results = []
rf_results = []

for _, row in df.iterrows():
    record = {
        "agent_id": row["agent_id"],
        "requests_per_minute": row["requests_per_minute"],
        "error_rate": row["error_rate"],
        "response_time_ms": row["response_time_ms"],
        "token_usage": row["token_usage"],
        "external_calls": row["external_calls"]
    }

    mad_results.append(
        int(analyse_activity(record)["is_anomaly"])
    )

    v8_results.append(
        int(v8_model.predict(record)["is_anomaly"])
    )

    rf_results.append(
        int(rf_model.predict(record)["is_anomaly"])
    )


actual = df["is_suspicious"].astype(int)

df["MAD"] = mad_results
df["RF"] = rf_results
df["V8"] = v8_results

# Proposed AgentSentinel risk matrix
df["High"] = (
    (df["MAD"] == 1) &
    (df["RF"] == 1) &
    (df["V8"] == 0)
).astype(int)

df["Critical"] = (
    (df["MAD"] == 1) &
    (df["RF"] == 1) &
    (df["V8"] == 1)
).astype(int)

df["Medium"] = (
    (df["MAD"] != df["RF"])
).astype(int)

df["Any_Alert"] = (
    (df["MAD"] == 1) |
    (df["RF"] == 1)
).astype(int)

# Display results
for name in [
    "MAD", "RF", "V8",
    "Medium", "High", "Critical", "Any_Alert"
]:
    print("\n==========", name, "==========")
    print(evaluate(actual, df[name]))

print("\nTotal records:", len(df))
print("Actual suspicious:", sum(actual == 1))
print("Actual normal:", sum(actual == 0))

