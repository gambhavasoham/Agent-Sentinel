
from pathlib import Path
import csv
import detector

BASE_DIR = Path(__file__).resolve().parent
FILE = BASE_DIR / "data" / "validation_logs.csv"

with open(FILE) as f:
    rows = list(csv.DictReader(f))

original = detector.THRESHOLD

try:
    for threshold in [3.5, 4.0]:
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

        accuracy = (tp + tn) / len(rows) * 100
        precision = tp / (tp + fp) * 100 if tp + fp else 0
        recall = tp / (tp + fn) * 100 if tp + fn else 0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0

        print("\nTHRESHOLD:", threshold)
        print("TP:", tp, "TN:", tn, "FP:", fp, "FN:", fn)
        print("Accuracy:", round(accuracy, 2), "%")
        print("Precision:", round(precision, 2), "%")
        print("Recall:", round(recall, 2), "%")
        print("F1 Score:", round(f1, 2), "%")

finally:
    detector.THRESHOLD = original

print("\nOriginal threshold restored:", detector.THRESHOLD)
