
combinations = [
    (0, 0, 0, "Normal"),
    (0, 0, 1, "Low"),
    (1, 0, 0, "Medium"),
    (0, 1, 0, "Medium"),
    (1, 1, 0, "High"),
    (1, 0, 1, "Medium"),
    (0, 1, 1, "Medium"),
    (1, 1, 1, "Critical")
]


def classify_risk(mad, rf, v8):

    if mad and rf and v8:
        return "Critical"
    elif mad and rf:
        return "High"
    elif mad or rf:
        return "Medium"
    elif v8:
        return "Low"
    else:
        return "Normal"


print("\nAGENTSENTINEL RISK MATRIX TEST\n")

passed = 0

for mad, rf, v8, expected in combinations:

    actual = classify_risk(mad, rf, v8)

    status = "PASS" if actual == expected else "FAIL"

    if status == "PASS":
        passed += 1

    print(
        f"MAD={mad} RF={rf} V8={v8} "
        f"| Expected={expected} "
        f"| Actual={actual} | {status}"
    )

print(f"\nResults: {passed}/8 tests passed")
