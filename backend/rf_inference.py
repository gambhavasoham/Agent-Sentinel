
import json
import math
from pathlib import Path


MODEL_PATH = (
    Path(__file__).parent
    / "models"
    / "agentsentinel_rf_export.json"
)


class RandomForestInference:

    def __init__(self, model_path=MODEL_PATH):
        with open(model_path, "r", encoding="utf-8") as f:
            self.data = json.load(f)

        self.trees = self.data["trees"]
        self.features = self.data["features"]
        self.classes = self.data["classes"]

    def predict_tree(self, tree, values):
        node = 0

        while tree["children_left"][node] != -1:
            feature_index = tree["feature"][node]
            threshold = tree["threshold"][node]

            if values[feature_index] <= threshold:
                node = tree["children_left"][node]
            else:
                node = tree["children_right"][node]

        probabilities = tree["value"][node][0]
        total = sum(probabilities)

        if total <= 0:
            raise ValueError("Invalid tree probability")

        return [value / total for value in probabilities]

    def predict(self, record):
        values = []

        for feature in self.features:
            if feature not in record:
                raise ValueError(f"Missing feature: {feature}")

            value = float(record[feature])

            if not math.isfinite(value):
                raise ValueError(f"Invalid feature: {feature}")

            values.append(value)

        votes = [
            self.predict_tree(tree, values)
            for tree in self.trees
        ]

        probabilities = [
            sum(vote[i] for vote in votes) / len(votes)
            for i in range(len(self.classes))
        ]

        predicted_class = self.classes[
            probabilities.index(max(probabilities))
        ]

        return {
            "prediction": predicted_class,
            "is_anomaly": predicted_class == 1,
            "normal_probability": round(probabilities[0], 4),
            "anomaly_probability": round(probabilities[1], 4)
        }
