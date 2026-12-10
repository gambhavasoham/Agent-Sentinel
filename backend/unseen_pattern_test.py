
from detector import analyse_activity

test_cases = [
    {
        "name": "Normal Variation 1",
        "data": {
            "requests_per_minute": 25,
            "error_rate": 0.08,
            "response_time_ms": 350,
            "token_usage": 850,
            "external_calls": 3
        },
        "expected": False
    },
    {
        "name": "Normal Variation 2",
        "data": {
            "requests_per_minute": 30,
            "error_rate": 0.04,
            "response_time_ms": 400,
            "token_usage": 1000,
            "external_calls": 4
        },
        "expected": False
    },
    {
        "name": "Traffic + Latency",
        "data": {
            "requests_per_minute": 80,
            "error_rate": 0.05,
            "response_time_ms": 1400,
            "token_usage": 600,
            "external_calls": 3
        },
        "expected": True
    },
    {
        "name": "Token + External Calls",
        "data": {
            "requests_per_minute": 18,
            "error_rate": 0.05,
            "response_time_ms": 250,
            "token_usage": 3500,
            "external_calls": 16
        },
        "expected": True
    },
    {
        "name": "Errors + Latency",
        "data": {
            "requests_per_minute": 20,
            "error_rate": 0.55,
            "response_time_ms": 1500,
            "token_usage": 700,
            "external_calls": 3
        },
        "expected": True
    },
    {
        "name": "Multiple Unusual Features",
        "data": {
            "requests_per_minute": 90,
            "error_rate": 0.60,
            "response_time_ms": 1800,
            "token_usage": 4000,
            "external_calls": 18
        },
        "expected": True
    }
]

correct = 0
false_alerts = 0
missed = 0

print("\n===== UNSEEN-PATTERN TEST =====")

for case in test_cases:
    result = analyse_activity(case["data"])
    predicted = result["is_anomaly"]
    expected = case["expected"]

    if predicted == expected:
        correct += 1
        status = "PASS"
    else:
        status = "FAIL"

    if predicted and not expected:
        false_alerts += 1

    if expected and not predicted:
        missed += 1

    print("\n", case["name"])
    print("Expected:", expected)
    print("Detected:", predicted)
    print("Score:", result["anomaly_score"])
    print("Result:", status)

print("\n===== FINAL RESULTS =====")
print("Total tests:", len(test_cases))
print("Correct:", correct)
print("False alerts:", false_alerts)
print("Missed anomalies:", missed)
print("Accuracy:", round(correct / len(test_cases) * 100, 2), "%")
