
from detector import analyse_activity

# Independent test scenarios
test_cases = [

    {
        "name": "Normal Activity",
        "data": {
            "requests_per_minute": 18,
            "error_rate": 0.05,
            "response_time_ms": 250,
            "token_usage": 600,
            "external_calls": 3
        },
        "expected": False
    },

    {
        "name": "Slight Traffic Increase",
        "data": {
            "requests_per_minute": 35,
            "error_rate": 0.05,
            "response_time_ms": 250,
            "token_usage": 600,
            "external_calls": 3
        },
        "expected": False
    },

    {
        "name": "High Traffic",
        "data": {
            "requests_per_minute": 85,
            "error_rate": 0.05,
            "response_time_ms": 250,
            "token_usage": 600,
            "external_calls": 3
        },
        "expected": True
    },

    {
        "name": "High Error Rate",
        "data": {
            "requests_per_minute": 18,
            "error_rate": 0.55,
            "response_time_ms": 250,
            "token_usage": 600,
            "external_calls": 3
        },
        "expected": True
    },

    {
        "name": "High Latency",
        "data": {
            "requests_per_minute": 18,
            "error_rate": 0.05,
            "response_time_ms": 1500,
            "token_usage": 600,
            "external_calls": 3
        },
        "expected": True
    },

    {
        "name": "High Token Usage",
        "data": {
            "requests_per_minute": 18,
            "error_rate": 0.05,
            "response_time_ms": 250,
            "token_usage": 3500,
            "external_calls": 3
        },
        "expected": True
    },

    {
        "name": "High External Calls",
        "data": {
            "requests_per_minute": 18,
            "error_rate": 0.05,
            "response_time_ms": 250,
            "token_usage": 600,
            "external_calls": 16
        },
        "expected": True
    },

    {
        "name": "Combined Unusual Activity",
        "data": {
            "requests_per_minute": 85,
            "error_rate": 0.55,
            "response_time_ms": 1500,
            "token_usage": 3500,
            "external_calls": 16
        },
        "expected": True
    }
]

correct = 0
false_alerts = 0
missed = 0

print("\n===== AGENTSENTINEL ROBUSTNESS TEST =====")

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

total = len(test_cases)

print("\n===== FINAL RESULTS =====")
print("Total tests:", total)
print("Correct:", correct)
print("False alerts:", false_alerts)
print("Missed anomalies:", missed)
print("Accuracy:", round(correct / total * 100, 2), "%")
