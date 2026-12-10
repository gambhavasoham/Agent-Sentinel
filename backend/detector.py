
from pathlib import Path
import json
import math

BASE_DIR = Path(__file__).resolve().parent

with open(BASE_DIR / "models" / "agent_model.json") as f:
    model = json.load(f)

THRESHOLD = 3.5

# Minimum scale for each feature
MIN_SCALE = {
    "requests_per_minute": 1,
    "error_rate": 0.01,
    "response_time_ms": 10,
    "token_usage": 10,
    "external_calls": 1
}


def analyse_activity(activity):

    alerts = []
    scores = {}

    for feature, values in model.items():

        if feature not in activity:
            raise ValueError(f"Missing feature: {feature}")

        current = float(activity[feature])

        if not math.isfinite(current):
            raise ValueError(f"Invalid value: {feature}")

        median = float(values["median"])
        mad = float(values["mad"])

        if not math.isfinite(median) or not math.isfinite(mad):
            raise ValueError(f"Invalid model value: {feature}")

        if mad < 0:
            raise ValueError(f"Invalid MAD: {feature}")

        # Handle zero or very small MAD
        minimum = MIN_SCALE.get(feature, 1)
        scale = max(mad, minimum / 0.6745)

        z_score = abs(
            0.6745 * (current - median) / scale
        )

        scores[feature] = round(z_score, 2)

        if z_score > THRESHOLD:
            alerts.append(feature)

    score = len(alerts)

    return {
        "anomaly_score": score,
        "is_anomaly": score >= 1,
        "unusual_features": alerts,
        "feature_scores": scores
    }


if __name__ == "__main__":

    test_data = {
        "requests_per_minute": 120,
        "error_rate": 0.8,
        "response_time_ms": 3000,
        "token_usage": 8000,
        "external_calls": 30
    }

    print(analyse_activity(test_data))
