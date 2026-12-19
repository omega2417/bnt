import argparse
from datetime import datetime

WAITS = (5, 29, 45)
# Procedure -> (active staff-minutes, bulletin age at delivery).
EFFORT_AGE = {"W": (4, 4), "M": (12, 12), "U": (2, 5), "P": (1, 3)}

def outcome(action, wait):
    staff, age = EFFORT_AGE[action]
    elapsed = wait + 4 if action == "W" else {"M": 12, "U": 5, "P": 3}[action]
    return elapsed, staff, age

def dominates(a, b):
    pairs = [(x, y) for r in WAITS for x, y in zip(outcome(a, r), outcome(b, r))]
    return all(x <= y for x, y in pairs) and any(x < y for x, y in pairs)

def front(check_permissions, check_test):
    eligible = ["W", "M"]
    if not check_test:
        eligible.append("U")
    if not check_permissions:
        eligible.append("P")
    return [a for a in eligible if not any(dominates(b, a) for b in eligible)]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deadline", type=int, default=15, help="minutes from first bulletin")
    parser.add_argument("--forecast", type=float, default=201, help="total product duration, minutes")
    parser.add_argument("--threshold", type=float, default=120, help="preparation threshold, minutes")
    args = parser.parse_args()
    if min(args.deadline, args.forecast, args.threshold) < 0:
        parser.error("Inputs must be nonnegative")
    if args.forecast <= args.threshold:
        print("Preparation signal: no")
        return
    print("Preparation signal: yes")
    for label, permits, tests in [
        ("full", True, True), ("omit test", True, False),
        ("omit permissions", False, True), ("omit both", False, False)
    ]:
        print(label, ",".join(front(permits, tests)))
    selected = [a for a in front(True, True)
                if all(outcome(a, r)[0] <= args.deadline for r in WAITS)]
    print("Eligible on full front under deadline:", ",".join(selected) or "none")
    issued = datetime.fromisoformat("2025-06-12T18:46:00+00:00")
    updated = datetime.fromisoformat("2025-06-12T18:59:00+00:00")
    observed_wait = int((updated - issued).total_seconds() / 60)
    for action in front(True, True):
        elapsed, _, _ = outcome(action, observed_wait)
        print(action, "elapsed", elapsed, "margin", args.deadline - elapsed)

if __name__ == "__main__":
    main()
