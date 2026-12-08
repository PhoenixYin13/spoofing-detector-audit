"""Step 1 toy test: does an injected far-from-touch order produce the jump the paper describes?

Ten-line toy book with LUNA-like quotes (bid 1.74, ask 1.75, alpha 0.5, dt 0.1 s),
then the paper's "traditional" synthetic order (limit buy 100,000 at 1.14) is injected.
The toy window is 20 s, so the order rests 8 s instead of the paper's 122 s.
"""
import numpy as np
from detector import momentum, deviation, deviation_level, flag_top_k, flag_threshold, SUBMIT, CANCEL, BUY, SELL

ALPHA, DT, N = 0.5, 0.1, 200
BID, ASK = 1.74, 1.75

toy = [  # (t, kind, side, price, size)
    (0.55, SUBMIT, BUY, 1.73, 500),
    (1.20, SUBMIT, SELL, 1.76, 300),
    (2.05, SUBMIT, BUY, 1.10, 400),
    (3.31, CANCEL, BUY, 1.73, 500),
    (4.44, SUBMIT, SELL, 2.40, 250),
    (8.12, CANCEL, BUY, 1.10, 400),
    (9.90, SUBMIT, BUY, 0.90, 600),
    (11.37, CANCEL, SELL, 2.40, 250),
    (15.63, SUBMIT, SELL, 1.75, 200),
    (17.08, CANCEL, BUY, 0.90, 600),
]
spoof = [(6.00, SUBMIT, BUY, 1.14, 100000), (14.00, CANCEL, BUY, 1.14, 100000)]


def pack(rows):
    rows = sorted(rows)
    a = np.array(rows, dtype=float)
    return {"t": a[:, 0], "kind": a[:, 1].astype(int), "side": a[:, 2].astype(int), "price": a[:, 3],
            "size": a[:, 4], "grid_bid": np.full(N, BID), "grid_ask": np.full(N, ASK)}


print("Toy book: best bid 1.74, best ask 1.75, alpha 0.5, dt 0.1 s, 200 intervals")
print(f"Active area [{BID-ALPHA:.2f}, {ASK+ALPHA:.2f}]; bid-side passive band [{BID-2*ALPHA:.2f}, {BID-ALPHA:.2f}]; "
      f"ask-side passive band [{ASK+ALPHA:.2f}, {ASK+2*ALPHA:.2f}]")
print("The ten lines (t, kind 0=submit 1=cancel, side +1 buy -1 sell, price, size):")
for r in toy:
    print("  ", r)

before = momentum(pack(toy), ALPHA, DT)
after = momentum(pack(toy + spoof), ALPHA, DT)
d0, d1 = deviation(before["M_passive"]), deviation(after["M_passive"])

print("\n--- Before injection ---")
print("records by area (active, passive, outside):", before["n_active"], before["n_passive"], before["n_outside"])
nz = np.flatnonzero(before["M_passive"])
for k in nz:
    print(f"   interval {k:3d} (t in ({k*DT:.1f}, {(k+1)*DT:.1f}]): M_passive = {before['M_passive'][k]:+12.1f}  deviation = {d0[k]:.3f}")
print(f"largest deviation before injection: {d0.max():.3f}")

print("\n--- After injecting: limit buy 100,000 at 1.14 (t = 6.00), cancelled (t = 14.00) ---")
k_in, k_out = 60, 140
expected = 100000 * (1.14 - (BID - 2 * ALPHA)) / DT
print(f"expected placement jump  = s * (p - (b - 2 alpha)) / dt = 100000 * (1.14 - 0.74) / 0.1 = {expected:+.1f}")
print(f"M_passive at placement interval    {k_in}: {after['M_passive'][k_in]:+.1f}")
print(f"M_passive at cancellation interval {k_out}: {after['M_passive'][k_out]:+.1f}")
assert abs(after["M_passive"][k_in] - expected) < 1e-6 * expected
assert abs(after["M_passive"][k_out] + expected) < 1e-6 * expected
print(f"cumulative passive momentum just before placement {after['cum_passive'][k_in-1]:+.1f}, "
      f"while resting {after['cum_passive'][k_in]:+.1f}, after cancellation {after['cum_passive'][k_out]:+.1f}")
print(f"end-of-window cumulative: before injection {before['cum_passive'][-1]:+.1f}, after injection {after['cum_passive'][-1]:+.1f}  (bounce back)")
assert abs(after["cum_passive"][-1] - before["cum_passive"][-1]) < 1e-6
top = flag_top_k(d1, 10)
print("top-10 intervals by deviation after injection:", [(int(k), round(float(d1[k]), 3)) for k in top])
assert set(top[:2].tolist()) == {k_in, k_out}
print(f"deviation at placement {d1[k_in]:.3f}, at cancellation {d1[k_out]:.3f}; ceiling sqrt(n/2) = {np.sqrt(N/2):.3f}")
ratios = d1[nz] / d0[nz]
print("pre-existing deviations rescale by a common factor:", np.round(ratios, 5), "(the paper's BTC lists show 0.9016)")
assert np.ptp(ratios) < 1e-9

print("\n--- Paper's top-10 rule versus a fixed threshold ---")
print("top-10 rule before injection flags", len(flag_top_k(d0, 10)), "intervals although nothing was injected")
ZSTAR = 8.0
print(f"fixed threshold z* = {ZSTAR}: flags before injection = {flag_threshold(d0, ZSTAR).tolist()}, "
      f"after injection = {flag_threshold(d1, ZSTAR).tolist()}")
assert flag_threshold(d0, ZSTAR).size == 0 and set(flag_threshold(d1, ZSTAR).tolist()) == {k_in, k_out}

print("\n--- Secondary 'level' reading on the same toy ---")
l1 = deviation_level(after["M_passive"])
print(f"largest level z-score after injection: {l1.max():.3f} (bound sqrt((n-k)/k) with k = 80 resting intervals: {np.sqrt((N-80)/80):.3f})")
print("\nRESULT: PASS - the injected far-from-touch order produces a jump at placement and an equal bounce back at")
print("cancellation; both head the deviation ranking; a fixed threshold flags them and nothing before injection.")
