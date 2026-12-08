"""Step 0 arithmetic check: which series is the paper's 'deviation' computed on?

Uses only numbers reported in arXiv:2308.08683 (as extracted by an automated
reader of the PDF -- every number below is [TODO: CHECK -- human verification needed]).
No market data. Pure arithmetic.
"""
import math

n = 36000  # sampling intervals per hour at 0.1 s (paper: "36,000 sampling intervals")

print("=== Check 1: can a z-score of the cumulative LEVEL reach the reported values? ===")
# A resting order raises the cumulative curve for k intervals and then drops it back.
# For a 0/1 pulse of k intervals in n, the largest possible z-score of the level is sqrt((n-k)/k).
cases = {
    "LUNA 19:28:34.77 -> 19:29:07.48 (32.71 s resting), reported 126.12 and 120.76": (32.71, 126.12),
    "LUNA 16:31:39.50 -> 16:32:37.06 (57.56 s resting), reported 43.31 and 40.89": (57.56, 43.31),
    "BTC synthetic 23:23:22.81 -> 23:24:42.68 (79.87 s resting), reported 60.75 and 52.23": (79.87, 60.75),
}
for name, (rest_s, reported) in cases.items():
    k = round(rest_s / 0.1)
    bound = math.sqrt((n - k) / k)
    print(f"{name}\n   k = {k} intervals, max level z-score = sqrt((n-k)/k) = {bound:.2f}; reported {reported} -> "
          f"{'IMPOSSIBLE under the level reading' if reported > bound else 'possible'}")

print()
print("=== Check 2: per-interval (jump) reading ===")
print(f"Two equal and opposite jumps dominating an otherwise small series give |z| -> sqrt(n/2) = {math.sqrt(n/2):.2f}")
print("Reported top two for LUNA 19:00-20:00: 126.12 and 120.76 (just under that ceiling).")

print()
print("=== Check 3: BTC lists before and after inserting ONE synthetic order ===")
orig = [26.44, 26.24, 25.13, 23.05, 22.766, 22.62, 20.68, 19.57, 19.38, 19.04]
new = [60.75, 52.23, 23.84, 23.66, 22.66, 20.78, 20.52, 20.39, 18.65, 17.65]
ratios = [new[i + 2] / orig[i] for i in range(8)]
for i, r in enumerate(ratios):
    print(f"   new[{i+2}] / orig[{i}] = {new[i+2]:.3f} / {orig[i]:.3f} = {r:.5f}")
rbar = sum(ratios) / len(ratios)
spread = max(ratios) - min(ratios)
print(f"mean ratio = {rbar:.5f}, max-min = {spread:.5f}")
print("A uniform rescaling of every pre-existing value is what happens if (a) each value is a")
print("per-interval quantity that the inserted order does not change and (b) only the standard")
print("deviation in the denominator grows, because two new jumps (placement, cancellation) were added.")
implied_n = (new[0] ** 2 + new[1] ** 2) / (1 - rbar ** 2)
print(f"If so: n = (60.75^2 + 52.23^2) / (1 - ratio^2) = {implied_n:.0f} intervals (an hour at 0.1 s is {n}).")
print(f"Two new entries (60.75, 52.23) head the list: one order, two events, both reported as positive numbers.")
