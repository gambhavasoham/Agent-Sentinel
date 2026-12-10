
import time
from detector import analyse_activity

activity = {
    "requests_per_minute": 18,
    "error_rate": 0.05,
    "response_time_ms": 250,
    "token_usage": 600,
    "external_calls": 3
}

# Warm-up
analyse_activity(activity)

sizes = [100, 1000, 10000]

print("\n===== AGENTSENTINEL PERFORMANCE TEST =====")

for size in sizes:
    start = time.perf_counter()

    for _ in range(size):
        analyse_activity(activity)

    end = time.perf_counter()

    total_time = end - start
    average_time = total_time / size
    speed = size / total_time

    print("\nRecords:", size)
    print("Total time:", round(total_time, 4), "seconds")
    print("Average per record:", round(average_time * 1000, 4), "ms")
    print("Records per second:", round(speed, 2))
