
import json
import math
from pathlib import Path


MODEL_PATH = Path(__file__).parent / "models" / "agentsentinel_v8_export.json"
EULER_GAMMA = 0.5772156649015329


def average_path_length(n):
    if n <= 1:
        return 0.0
    if n == 2:
        return 1.0

    return (
        2.0 * (math.log(n - 1) + EULER_GAMMA)
        - 2.0 * (n - 1) / n
    )


class V8Inference:

    def __init__(self, model_path=MODEL_PATH):
        with open(model_path, "r", encoding="utf-8") as f:
            self.data = json.load(f)

        self.trees = self.data["trees"]
        self.threshold = self.data["threshold"]
        self.max_samples = self.data["max_samples"]

        self.center = self.data["scaler_center"]
        self.scale = self.data["scaler_scale"]

        self.base_features = self.data["base_features"]
        self.features = self.data["engineered_features"]

        self.agent_median = self.data["agent_median"]
        self.agent_mad = self.data["agent_mad"]

        self.global_median = self.data["global_median"]
        self.global_mad = self.data["global_mad"]

        self.denominator = average_path_length(self.max_samples)

    def build_features(self, record):
        raw = {}

        values = {
            key: float(record[key])
            for key in self.base_features
        }

        for key, value in values.items():
            raw["log_" + key] = math.log1p(max(value, 0))

        rpm = max(values["requests_per_minute"], 1)

        raw["log_tokens_per_req"] = math.log1p(
            values["token_usage"] / rpm
        )

        raw["log_ext_calls_per_req"] = math.log1p(
            values["external_calls"] / rpm
        )

        raw["err_x_lat_log"] = (
            raw["log_error_rate"]
            * raw["log_response_time_ms"]
        )

        agent = str(record["agent_id"])

        medians = self.agent_median.get(
            agent, self.global_median
        )
        mads = self.agent_mad.get(
            agent, self.global_mad
        )

        deviations = []

        for key in self.global_median:
            mad = float(mads[key])
            if mad <= 0:
                raise ValueError(f"Invalid MAD for {key}")

            deviations.append(
                min(abs(raw[key] - float(medians[key])) / mad, 25)
            )

        raw["agent_dev_score"] = sum(deviations) / len(deviations)

        return [raw[key] for key in self.features]

    def scale_features(self, features):
        return [
            (value - center) / scale
            for value, center, scale in zip(
                features, self.center, self.scale
            )
        ]

    def tree_path_length(self, tree, features):
        node = 0

        while tree["children_left"][node] != -1:
            feature_index = tree["feature"][node]
            threshold = tree["threshold"][node]

            if features[feature_index] <= threshold:
                node = tree["children_left"][node]
            else:
                node = tree["children_right"][node]

        leaf_count = tree["n_node_samples"][node]

        depth = 0
        # Count the edges traversed.
        # The caller supplies the root-to-leaf traversal result below.
        return node, leaf_count

    def score_samples(self, record):
        features = self.scale_features(
            self.build_features(record)
        )

        total_depth = 0.0

        for tree in self.trees:
            tree_features = [
                features[i] for i in tree["features_used"]
            ]

            node = 0
            depth = 0

            while tree["children_left"][node] != -1:
                feature_index = tree["feature"][node]

                if tree_features[feature_index] <= tree["threshold"][node]:
                    node = tree["children_left"][node]
                else:
                    node = tree["children_right"][node]

                depth += 1

            leaf_count = tree["n_node_samples"][node]

            total_depth += (
                depth + average_path_length(leaf_count)
            )

        average_depth = total_depth / len(self.trees)

        score = -math.pow(
            2.0,
            -average_depth / self.denominator
        )

        return score

    def predict(self, record):
        score = self.score_samples(record)

        return {
            "anomaly_score": score,
            "is_anomaly": score <= self.threshold,
            "threshold": self.threshold
        }
