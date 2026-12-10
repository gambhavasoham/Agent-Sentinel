
from pathlib import Path
import csv
import detector

BASE_DIR = Path(__file__).resolve().parent
TEST_FILE = BASE_DIR / "data" / "test_logs.csv"

thresholds = [2.5, 3.0, 3.5, 4.0, 4.5]

original_threshold = detector.THRESHOLD

with open(TEST_FILE) as f:
    rows = list(csv.DictReader(f))

print("\n===== THRESHOLD SENSITIVITY TEST =====")

try:
    for threshold in thresholds:
        detector.THRESHOLD = threshold

        tp = tn = fp = fn = 0

        for row in rows:
            result = detector.analyse_activity(row)
            actual = row["is_suspicious"] == "1"
            predicted = result["is_anomaly"]

            if actual and predicted:
                tp += 1
            elif not actual and not predicted:
                tn += 1
            elif not actual and predicted:
                fp += 1
            else:
                fn += 1

        total = tp + tn + fp + fn

        accuracy = (tp + tn) / total * 100
        precision = tp / (tp + fp) * 100 if tp + fp else 0
        recall = tp / (tp + fn) * 100 if tp + fn else 0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        print("\nThreshold:", threshold)
        print("TP:", tp, "TN:", tn, "FP:", fp, "FN:", fn)
        print("Accuracy:", round(accuracy, 2), "%")
        print("Precision:", round(precision, 2), "%")
        print("Recall:", round(recall, 2), "%")
        print("F1 Score:", round(f1, 2), "%")

finally:
    detector.THRESHOLD = original_threshold

print("\nOriginal detector threshold restored:", detector.THRESHOLD)
