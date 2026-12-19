def dominates(left, right):
    if not left or len(left) != len(right):
        raise ValueError("Both options must cover the same nonempty set of states")
    comparisons = []
    for state_left, state_right in zip(left, right):
        if len(state_left) != 3 or len(state_right) != 3:
            raise ValueError("Three criteria are required for each state")
        comparisons.extend(zip(state_left, state_right))
    return (all(a <= b for a, b in comparisons)
            and any(a < b for a, b in comparisons))


alerts = {
    "brief": [(1, 3, 2), (1, 5, 2)],
    "desk": [(2, 2, 3)] * 2,
    "local": [(3, 1, 1)] * 2,
    "raw": [(0, 1, 1)] * 2,
    "pilot": [(0, 1, 1)] * 2,
}
recovery = {
    "remote": [(0, h, 4) for h in (2, 4, 6)],
    "manual": [(2, h, 1) for h in (3, 6, 10)],
    "hot": [(1, h, 5) for h in (2, 3, 4)],
    "trial": [(0, 1, 1)] * 3,
}
for items, candidate, baseline in [
    (alerts, "raw", ("brief", "desk", "local")),
    (recovery, "trial", ("remote", "manual", "hot")),
]:
    for other in baseline:
        assert dominates(items[candidate], items[other]), (candidate, other)
        print(f"{candidate} > {other}")
assert not dominates(alerts["raw"], alerts["pilot"])
assert not dominates(alerts["pilot"], alerts["raw"])
print("raw = pilot in all listed criteria")
