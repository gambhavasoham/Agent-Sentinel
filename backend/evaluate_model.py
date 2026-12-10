
from pathlib import Path
import csv
from collections import Counter
from detector import analyse_activity

BASE_DIR = Path(__file__).resolve().parent

with open(BASE_DIR / "data" / "test_logs.csv") as f:
    rows = list(csv.DictReader(f))

tp = tn = fp = fn = 0
false_negatives = []
false_positives = []
missed_features = Counter()

for row in rows:

    actual = row["is_suspicious"] == "1"
    result = analyse_activity(row)
    predicted = result["is_anomaly"]

    if actual and predicted:
        tp += 1

    elif not actual and not predicted:
        tn += 1

    elif predicted:
        fp += 1
        false_positives.append(row)

    else:
        fn += 1
        false_negatives.append(row)

        for feature, score in result["feature_scores"].items():
            if score <= 3.5:
                missed_features[feature] += 1

total = len(rows)

accuracy = (tp + tn) / total if total else 0
precision = tp / (tp + fp) if tp + fp else 0
recall = tp / (tp + fn) if tp + fn else 0
f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
fpr = fp / (fp + tn) if fp + tn else 0

print("\n===== AGENTSENTINEL TEST RESULTS =====")
print("TEST RECORDS:", total)

print("\nCONFUSION MATRIX")
print("TRUE POSITIVES:", tp)
print("TRUE NEGATIVES:", tn)
print("FALSE POSITIVES:", fp)
print("FALSE NEGATIVES:", fn)

print("\nPERFORMANCE METRICS")
print("ACCURACY:", round(accuracy * 100, 2), "%")
print("PRECISION:", round(precision * 100, 2), "%")
print("RECALL:", round(recall * 100, 2), "%")
print("F1 SCORE:", round(f1 * 100, 2), "%")
print("FALSE POSITIVE RATE:", round(fpr * 100, 2), "%")

print("\n===== MISSED ANOMALY FEATURES =====")
for feature, count in missed_features.most_common():
    print(feature, ":", count)

print("\n===== FALSE NEGATIVE RECORDS =====")
for row in false_negatives:
    print(row)

print("\n===== FALSE POSITIVE RECORDS =====")
for row in false_positives:
    print(row)

# Save missed records for investigation
report_path = BASE_DIR / "data" / "missed_anomalies.csv"

if false_negatives:
    with open(report_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=false_negatives[0].keys())
        writer.writeheader()
        writer.writerows(false_negatives)

    print("\nMissed anomaly report saved:", report_path)
else:
    print("\nNo missed anomalies!")
