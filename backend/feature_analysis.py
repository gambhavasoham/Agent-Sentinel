
import pandas as pd
from collections import Counter
from detector import analyse_activity

# Load test dataset
df = pd.read_csv("data/test_logs.csv")

feature_count = Counter()
combination_count = Counter()

total_alerts = 0
correct_alerts = 0
false_alerts = 0
missed_alerts = 0

print("\nAGENTSENTINEL - FEATURE CONTRIBUTION ANALYSIS")
print("-" * 50)

for _, row in df.iterrows():

    activity = {
        "requests_per_minute": row["requests_per_minute"],
        "error_rate": row["error_rate"],
        "response_time_ms": row["response_time_ms"],
        "token_usage": row["token_usage"],
        "external_calls": row["external_calls"]
    }

    result = analyse_activity(activity)

    actual = bool(row["is_suspicious"])
    detected = result["is_anomaly"]

    if detected:
        total_alerts += 1

        features = result["unusual_features"]

        for feature in features:
            feature_count[feature] += 1

        combination = " + ".join(sorted(features))
        combination_count[combination] += 1

    if actual and detected:
        correct_alerts += 1
    elif not actual and detected:
        false_alerts += 1
    elif actual and not detected:
        missed_alerts += 1

print("\n1. FEATURE TRIGGER FREQUENCY")
print("-" * 40)

for feature, count in feature_count.most_common():
    print(f"{feature}: {count} alerts")

print("\n2. FEATURE COMBINATIONS")
print("-" * 40)

for combination, count in combination_count.most_common():
    print(f"{combination}: {count}")

print("\n3. SUMMARY")
print("-" * 40)
print("Total detected alerts:", total_alerts)
print("Correct alerts:", correct_alerts)
print("False alerts:", false_alerts)
print("Missed anomalies:", missed_alerts)

print("\nAnalysis completed.")
