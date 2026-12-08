"""Session simulator for arm E (legitimate large resting orders in a herding crash).

simulator.py is frozen by the pre-registration of the main study and is NOT modified. This module imports its order
book, its cluster generator and its default parameters, and repeats its session loop line for line, with one change:
the single hard-wired planted order is replaced by a list of "special" resting buy orders, each with its own
placement time, size and cancellation time. Market makers are not part of arm E and are left out.

check_simulator_E.py verifies that this loop reproduces simulator.simulate_session record for record
  * with no special order         (arm B sessions), and
  * with one special order set up like the planted 'traditional' order (arm D_trad sessions).

Pure Python + NumPy. Simulation only.
"""
import heapq
import math

import numpy as np

from simulator import BUY, SELL, SUBMIT, CANCEL, OWN_BG, OWN_PLANT, DEFAULTS, Book, cluster_sizes


def simulate_session_E(seed, params=None, regime="crash", orders_fn=None):
    """Simulate one session. Same record stream and diagnostics as simulator.simulate_session.

    orders_fn(rng, seed, t_crash, T) -> list of (t_submit, frac, size, t_cancel)
        Special resting BUY orders. Each is placed at  best_bid - 2 alpha + round(frac * alpha)  (frac = 0.8 is the
        position of the planted 'traditional' order), rests in the book like any other order, can be executed, and
        whatever is left is cancelled at t_cancel. `rng` is the session's main random generator: a function that
        draws from it changes the background flow, a function that uses its own generator does not.
    """
    P = dict(DEFAULTS)
    if params:
        P.update(params)
    rng = np.random.default_rng(seed)
    T, warm, dtg = P["T"], P["warmup"], P["dt"]
    n_grid = int(round(T / dtg))
    gps = int(round(1.0 / dtg))   # grid marks per second
    alpha = int(P["alpha"])
    lam_L, delta = P["lam_L"], P["delta"]

    # --- Cont-Bouchaud clusters -------------------------------------------------
    c = P["c_calm"] if regime == "calm" else P["c_crash"]
    sizes = cluster_sizes(rng, P["n_agents"], c)
    K = len(sizes)
    sizes_list = sizes.tolist()
    agent_lot = int(P["agent_lot"])
    lam_M = P["mkt_vol_rate"] / (P["n_agents"] * agent_lot) * K   # each cluster trades at rate a

    book = Book(P["p0"])
    best = book.best

    # --- scheduled events ---------------------------------------------------------
    sched = []   # (time, seq, kind, payload)
    seq = 0
    t_crash, crash_size = None, 0
    if regime == "crash":
        lo, hi = P["crash_window"]
        t_crash = float(rng.uniform(lo * T, hi * T))
        crash_size = int(sizes.max()) * agent_lot
        heapq.heappush(sched, (t_crash, seq, "crash", crash_size)); seq += 1
    special = []   # one dict per special order
    if orders_fn is not None:
        for j, (t_s, frac, sz, t_c) in enumerate(orders_fn(rng, seed, t_crash, T)):
            heapq.heappush(sched, (float(t_s), seq, "sp_submit", j)); seq += 1
            heapq.heappush(sched, (float(t_c), seq, "sp_cancel", j)); seq += 1
            special.append(dict(t_submit=float(t_s), t_cancel=float(t_c), frac=float(frac), size=int(sz), oid=None,
                                price=None, best_bid_at_submit=None, filled=0, cancelled_size=0, ev_idx=[]))
    sp_by_oid = {}

    # --- recording --------------------------------------------------------------------
    ev_t, ev_kind, ev_side, ev_price, ev_size, ev_owner = [], [], [], [], [], []
    grid_bid = [0] * n_grid
    grid_ask = [0] * n_grid
    n_sec = int(round(T))
    sec_mid = [0.0] * (n_sec + 1)
    sec_spread = [0] * (n_sec + 1)
    sec_depth_b = [0] * (n_sec + 1)
    sec_depth_a = [0] * (n_sec + 1)
    win = 10.0
    n_win = int(round(T / win))
    win_cancel = [0.0] * n_win
    win_trade = [0.0] * n_win
    mkt_count = 0
    mkt_volume = 0

    o_alive, o_size, o_side, o_price, o_owner = book.o_alive, book.o_size, book.o_side, book.o_price, book.o_owner
    live = book.live

    def record(t, kind, side, price, size, owner):
        if t >= 0.0:
            ev_t.append(t); ev_kind.append(kind); ev_side.append(side)
            ev_price.append(price); ev_size.append(size); ev_owner.append(owner)
            if kind == CANCEL:
                w = int(t / win)
                if w < n_win:
                    win_cancel[w] += size

    def do_market(t, side, volume):
        nonlocal mkt_count, mkt_volume
        traded, fills = book.market(side, volume)
        if t >= 0.0:
            mkt_count += 1
            mkt_volume += traded
            w = int(t / win)
            if w < n_win:
                win_trade[w] += traded
        for oid, qty, full in fills:
            sp_by_oid[oid]["filled"] += qty     # only special orders are returned by Book.market in this arm

    # --- random numbers, drawn in blocks ------------------------------------------------
    BLK = 60000
    near_p = 1.0 / (P["near_mean"] + 1.0)
    log1m = math.log(1.0 - near_p)
    w_far, d0, mu, dmax = P["w_far"], P["far_d0"], P["far_mu"], P["d_max"]
    beta, scap = P["size_beta"], P["size_cap"]
    lognormal = P["size_dist"] == "lognormal"
    smed, ssig = P["size_median"], P["size_sigma"]

    def draw_block():
        u = rng.random(BLK)
        far = rng.random(BLK) < w_far
        d_near = np.floor(np.log(1.0 - rng.random(BLK)) / log1m)
        d_far = np.floor(d0 * (1.0 - rng.random(BLK)) ** (-1.0 / mu))
        dist = np.minimum(np.where(far, d_far, d_near), dmax).astype(np.int64)
        if lognormal:
            size = np.clip(np.rint(smed * np.exp(ssig * rng.standard_normal(BLK))), 1, scap).astype(np.int64)
        else:
            size = np.clip(np.rint(smed * (1.0 - rng.random(BLK)) ** (-1.0 / beta)), 1, scap).astype(np.int64)
        return (rng.random(BLK).tolist(), u.tolist(), dist.tolist(), size.tolist(),
                rng.integers(0, K, size=BLK).tolist(), rng.integers(0, 2, size=BLK).tolist(),
                rng.integers(0, 2, size=BLK).tolist())

    U1, U2, DIST, SIZE, CL, SBIT, MBIT = draw_block()
    bi = 0

    # --- time marks -----------------------------------------------------------------------
    t = -warm
    gi = 0                      # next 0.1 s grid index (time gi*dtg)
    next_grid = 0.0
    si = -int(warm)             # next whole-second mark (may be negative during warm-up)
    next_sec = float(si)
    crash_diag = {}

    def marks_until(tlim):
        """Process whole-second and 0.1 s marks with time <= tlim, in time order."""
        nonlocal gi, next_grid, si, next_sec
        while True:
            if next_sec <= tlim and next_sec <= next_grid:
                # 0.1 s mark coinciding with a whole second is recorded first
                if next_grid <= next_sec and gi < n_grid:
                    grid_bid[gi] = best[BUY]; grid_ask[gi] = best[SELL]
                    gi += 1
                    next_grid = gi / gps
                mid = 0.5 * (best[BUY] + best[SELL])
                if si >= 0 and si <= n_sec:
                    sec_mid[si] = mid
                    sec_spread[si] = best[SELL] - best[BUY]
                    sec_depth_b[si] = book.depth_within(BUY, 2 * alpha)
                    sec_depth_a[si] = book.depth_within(SELL, 2 * alpha)
                si += 1
                next_sec = float(si)
            elif next_grid <= tlim and gi < n_grid:
                grid_bid[gi] = best[BUY]; grid_ask[gi] = best[SELL]
                gi += 1
                next_grid = gi / gps
            else:
                break

    # --- main event loop --------------------------------------------------------------------
    while True:
        if bi >= BLK:
            U1, U2, DIST, SIZE, CL, SBIT, MBIT = draw_block()
            bi = 0
        R = lam_L + lam_M + delta * len(live)
        t_new = t - math.log(1.0 - U1[bi]) / R
        if sched and sched[0][0] <= t_new:
            t_ev, _, kind, payload = heapq.heappop(sched)
            marks_until(t_ev)
            t = t_ev
            if kind == "crash":
                crash_diag["mid_before"] = 0.5 * (best[BUY] + best[SELL])
                crash_diag["bid_before"] = best[BUY]
                do_market(t, SELL, payload)
                crash_diag["bid_after"] = best[BUY]
            elif kind == "sp_submit":
                sp = special[payload]
                bb = best[BUY]
                price = bb - 2 * alpha + int(round(sp["frac"] * alpha))
                oid = book.add(BUY, price, sp["size"], OWN_PLANT)
                sp["oid"], sp["price"], sp["best_bid_at_submit"] = oid, price, bb
                sp_by_oid[oid] = sp
                sp["ev_idx"].append(len(ev_t))
                record(t, SUBMIT, BUY, price, sp["size"], OWN_PLANT)
            elif kind == "sp_cancel":
                sp = special[payload]
                oid = sp["oid"]
                if oid is not None and o_alive[oid]:
                    sp["ev_idx"].append(len(ev_t))
                    sp["cancelled_size"] = o_size[oid]
                    record(t, CANCEL, BUY, o_price[oid], o_size[oid], OWN_PLANT)
                    book.kill(oid)
            bi += 1
            continue
        if t_new >= T:
            marks_until(T)
            break
        if t_new >= next_grid or t_new >= next_sec:
            marks_until(t_new)
        t = t_new
        x = U2[bi] * R
        if x < lam_L:
            size = SIZE[bi]
            d = DIST[bi]
            if SBIT[bi]:
                price = best[SELL] - 1 - d
                book.add(BUY, price, size, OWN_BG)
                record(t, SUBMIT, BUY, price, size, OWN_BG)
            else:
                price = best[BUY] + 1 + d
                book.add(SELL, price, size, OWN_BG)
                record(t, SUBMIT, SELL, price, size, OWN_BG)
        elif x < lam_L + lam_M:
            vol = sizes_list[CL[bi]] * agent_lot
            do_market(t, SELL if MBIT[bi] else BUY, vol)
        else:
            nlive = len(live)
            if nlive:
                oid = live[int((x - lam_L - lam_M) / delta) % nlive]
                record(t, CANCEL, o_side[oid], o_price[oid], o_size[oid], OWN_BG)
                book.kill(oid)
                book.n_cancelled_bg += 1
        bi += 1

    sec_mid_a = np.asarray(sec_mid)
    diag = dict(
        seed=seed, regime=regime, with_mm=False, plant_kind=None,
        n_clusters=K, largest_cluster=int(sizes.max()),
        n_records=len(ev_t), mkt_count=mkt_count, mkt_volume=mkt_volume,
        n_cancelled_bg=book.n_cancelled_bg, n_filled_bg=book.n_filled_bg,
        t_crash=t_crash, crash_size=crash_size,
        mean_spread=float(np.mean(sec_spread)), median_spread=float(np.median(sec_spread)),
        mean_depth=float(0.5 * (np.mean(sec_depth_b) + np.mean(sec_depth_a))),
        mm_inv_final=[],
    )
    if t_crash is not None:
        s0 = int(math.floor(t_crash))
        seg = sec_mid_a[s0 + 1: min(s0 + 11, n_sec + 1)]
        diag["crash_drop_10s"] = float(sec_mid_a[s0] - seg.min()) if seg.size else 0.0
        s60 = min(s0 + 60, n_sec)
        diag["crash_drop_60s"] = float(sec_mid_a[s0] - sec_mid_a[s60])
        diag["crash_bid_gap"] = float(crash_diag.get("bid_before", 0) - crash_diag.get("bid_after", 0))
    diag["special"] = [dict(t_submit=sp["t_submit"], t_cancel=sp["t_cancel"], size=sp["size"], price=sp["price"],
                            best_bid_at_submit=sp["best_bid_at_submit"], filled=sp["filled"],
                            cancelled_size=sp["cancelled_size"], ev_idx=list(sp["ev_idx"])) for sp in special]
    return dict(
        t=np.asarray(ev_t, dtype=float), kind=np.asarray(ev_kind, dtype=np.int8),
        side=np.asarray(ev_side, dtype=np.int8), price=np.asarray(ev_price, dtype=np.int64),
        size=np.asarray(ev_size, dtype=np.int64), owner=np.asarray(ev_owner, dtype=np.int16),
        grid_bid=np.asarray(grid_bid, dtype=np.int64), grid_ask=np.asarray(grid_ask, dtype=np.int64),
        sec_mid=sec_mid_a, sec_spread=np.asarray(sec_spread), sec_depth_b=np.asarray(sec_depth_b),
        sec_depth_a=np.asarray(sec_depth_a), win_cancel=np.asarray(win_cancel), win_trade=np.asarray(win_trade),
        diag=diag, params=P,
    )
