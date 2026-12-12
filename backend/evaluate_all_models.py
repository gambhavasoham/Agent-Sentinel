
import pandas as pd

from detector import analyse_activity
from rf_inference import RandomForestInference
from v8_inference import V8Inference


# Load test dataset
df = pd.read_csv("DATA/risk_test_logs.csv")

# Load existing models
rf = RandomForestInference()
v8 = V8Inference()

results = []

for _, row in df.iterrows():

    record = row.to_dict()

    mad_result = analyse_activity(record)
    rf_result = rf.predict(record)
    v8_result = v8.predict(record)

    results.append({
        "agent_id": record["agent_id"],
        "scenario_category": record["scenario_category"],
        "actual_label": int(record["is_suspicious"]),
        "MAD": int(mad_result["is_anomaly"]),
        "RF": int(rf_result["is_anomaly"]),
        "V8": int(v8_result["is_anomaly"])
    })


result_df = pd.DataFrame(results)

result_df["detector_count"] = (
    result_df["MAD"] +
    result_df["RF"] +
    result_df["V8"]
)

# Save predictions
result_df.to_csv(
    "DATA/model_comparison_results.csv",
    index=False
)


# Calculate metrics without sklearn
def evaluate_model(name, actual, predicted):

    tp = sum(a == 1 and p == 1 for a, p in zip(actual, predicted))
    tn = sum(a == 0 and p == 0 for a, p in zip(actual, predicted))
    fp = sum(a == 0 and p == 1 for a, p in zip(actual, predicted))
    fn = sum(a == 1 and p == 0 for a, p in zip(actual, predicted))

    total = tp + tn + fp + fn

    accuracy = (tp + tn) / total if total else 0
    precision = tp / (tp + fp) if (tp + fp) else 0
    recall = tp / (tp + fn) if (tp + fn) else 0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) else 0
    )

    print(f"\n========== {name} ==========")
    print("Accuracy :", round(accuracy, 4))
    print("Precision:", round(precision, 4))
    print("Recall   :", round(recall, 4))
    print("F1 Score :", round(f1, 4))

    print("\nConfusion Matrix:")
    print("                 Predicted")
    print("                 Normal  Anomaly")
    print(f"Actual Normal      {tn:4}    {fp:4}")
    print(f"Actual Anomaly     {fn:4}    {tp:4}")


actual = result_df["actual_label"].tolist()

evaluate_model("MAD", actual, result_df["MAD"].tolist())
evaluate_model("Random Forest V1", actual, result_df["RF"].tolist())
evaluate_model("Isolation Forest V8", actual, result_df["V8"].tolist())


print("\n========== ALGORITHM AGREEMENT ==========")

print(
    result_df[["MAD", "RF", "V8"]]
    .value_counts()
    .sort_index()
)

print("\n========== SCENARIO PREDICTIONS ==========")

print(
    result_df.groupby("scenario_category")[["MAD", "RF", "V8"]]
    .mean()
    .round(3)
)

print("\nTotal records:", len(result_df))
print("Saved: DATA/model_comparison_results.csv")
