"""Minimal limit-order-book market simulator for the spoofing-detector experiment.

Continuous double auction with price-time priority on an integer tick grid.
  * Background limit orders: Poisson arrivals, random side, heavy-tailed size,
    price placed at a random distance behind the opposite best quote.
  * Cancellations: every background order has an exponential lifetime.
  * Market orders: Cont-Bouchaud herding. Agents are linked at random
    (connectivity c); each connected cluster trades as one, in a random direction,
    with a market order whose size is the cluster size.
  * Optional liquidity providers (market makers) who re-quote every second from
    an inventory-and-volatility rule (Gueant-Lehalle-Fernandez-Tapia small-time
    approximation, arXiv:1105.3115).
  * Optional planted spoof / layering orders (real orders resting in the book).

Pure Python + NumPy. Simulation only: no market data, no network, no live orders.
"""
import heapq
import math
from collections import deque

import numpy as np

BUY, SELL = 1, -1
SUBMIT, CANCEL = 0, 1
OWN_BG, OWN_PLANT, OWN_MM0 = 0, 1, 2  # market maker j has owner id OWN_MM0 + j

DEFAULTS = dict(
    T=3600.0,           # recorded session length, seconds (the paper analyses one-hour windows)
    warmup=20.0,        # unrecorded warm-up, seconds
    dt=0.1,             # detector sampling interval, seconds
    p0=100000,          # starting price level, ticks
    lam_L=35.0,         # background limit orders per second (both sides)
    delta=0.35,         # cancellation rate per live background order, per second
    near_mean=15.0,     # mean distance (ticks) of the geometric 'near' component
    w_far=0.08,         # share of orders drawn from the far (Pareto) component
    far_d0=45.0,        # scale of the far component, ticks
    far_mu=1.0,         # tail exponent of the far component
    d_max=2000,         # cap on placement distance, ticks
    size_dist="lognormal",   # "lognormal" (primary) or "pareto" (heavy-tail sensitivity)
    size_median=4.0,    # lognormal: median order size, units
    size_sigma=0.8,     # lognormal: sigma of log size
    size_beta=2.5,      # pareto: P(size >= x) = x^-beta, in units of size_median
    size_cap=2000,
    n_agents=800,       # Cont-Bouchaud agents
    c_calm=0.5,         # connectivity in calm sessions
    c_crash=0.98,       # connectivity in herding (crash) sessions
    agent_lot=4,        # units traded by each agent of an active cluster
    mkt_vol_rate=2.46,  # expected market-order volume per second (units)
    crash_window=(0.2, 0.8),   # the forced sale of the largest cluster falls in this fraction of T
    alpha=70,           # active-area depth in ticks (set by the 93.7% rule in calibration)
    # market makers (used only when with_mm=True)
    n_mm=4,
    mm_lot=28,
    mm_gamma=0.01,      # per tick       (Fig. 1 of arXiv:1105.3115, as shown in a search excerpt)
    mm_k=0.3,           # per tick       (same source)
    mm_horizon=600.0,   # seconds; constant look-ahead used in place of (T - t), see REPORT
    mm_halflife=10.0,   # seconds, EWMA of squared one-second mid changes
    mm_var0=1.0,        # initial variance estimate, ticks^2 per second (set from calibration)
    mm_max_dist=2000,   # cap on quote distance, ticks
)


def cluster_sizes(rng, n, c):
    """Sizes of the connected components of a random graph G(n, c/n) (Cont-Bouchaud clusters)."""
    m = int(rng.poisson(c * (n - 1) / 2.0))
    u = rng.integers(0, n, size=m).tolist()
    v = rng.integers(0, n, size=m).tolist()
    parent = list(range(n))
    for a, b in zip(u, v):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        while parent[b] != b:
            parent[b] = parent[parent[b]]
            b = parent[b]
        if a != b:
            parent[a] = b
    roots = []
    for i in range(n):
        x = i
        while parent[x] != x:
            x = parent[x]
        roots.append(x)
    sizes = np.bincount(np.asarray(roots), minlength=n)
    return sizes[sizes > 0]


class Book:
    """Price-time-priority order book with lazy deletion of dead orders inside level queues."""

    def __init__(self, p0):
        self.q = {BUY: {}, SELL: {}}      # price -> deque of order ids
        self.cnt = {BUY: {}, SELL: {}}    # price -> number of live orders
        self.vol = {BUY: {}, SELL: {}}    # price -> live volume
        self.heap = {BUY: [], SELL: []}   # price heaps (max-heap for bids via negation)
        self.n = {BUY: 0, SELL: 0}
        self.best = {BUY: p0 - 1, SELL: p0}  # when a side is empty this holds a virtual reference
        self.o_side, self.o_price, self.o_size = [], [], []
        self.o_alive, self.o_owner, self.o_pos = [], [], []
        self.live = []                    # ids of background orders (uniform random cancellation)
        self.n_cancelled_bg = 0
        self.n_filled_bg = 0

    def add(self, side, price, size, owner):
        oid = len(self.o_side)
        self.o_side.append(side)
        self.o_price.append(price)
        self.o_size.append(size)
        self.o_alive.append(True)
        self.o_owner.append(owner)
        if owner == OWN_BG:
            self.o_pos.append(len(self.live))
            self.live.append(oid)
        else:
            self.o_pos.append(-1)
        cnt = self.cnt[side]
        if price in cnt:
            self.q[side][price].append(oid)
            cnt[price] += 1
            self.vol[side][price] += size
        else:
            self.q[side][price] = deque((oid,))
            cnt[price] = 1
            self.vol[side][price] = size
            heapq.heappush(self.heap[side], -price if side == BUY else price)
        if self.n[side] == 0 or (price > self.best[BUY] if side == BUY else price < self.best[SELL]):
            self.best[side] = price
        self.n[side] += 1
        return oid

    def _rescan(self, side, virtual):
        cnt, h = self.cnt[side], self.heap[side]
        if side == BUY:
            while h and (-h[0]) not in cnt:
                heapq.heappop(h)
            self.best[BUY] = -h[0] if h else virtual
        else:
            while h and h[0] not in cnt:
                heapq.heappop(h)
            self.best[SELL] = h[0] if h else virtual

    def kill(self, oid):
        """Remove a live order from the book (cancellation or complete fill)."""
        self.o_alive[oid] = False
        pos = self.o_pos[oid]
        if pos >= 0:
            last = self.live.pop()
            if last != oid:
                self.live[pos] = last
                self.o_pos[last] = pos
            self.o_pos[oid] = -1
        side, price = self.o_side[oid], self.o_price[oid]
        cnt = self.cnt[side]
        self.n[side] -= 1
        c = cnt[price] - 1
        if c == 0:
            del cnt[price]
            del self.vol[side][price]
            del self.q[side][price]
            if price == self.best[side]:
                self._rescan(side, price - 1 if side == BUY else price + 1)
        else:
            cnt[price] = c
            self.vol[side][price] -= self.o_size[oid]

    def market(self, side, volume):
        """Execute a market order. side=SELL hits bids. Returns (traded volume, fills of non-background orders)."""
        book_side = BUY if side == SELL else SELL
        traded = 0
        special = []
        o_alive, o_size, o_owner = self.o_alive, self.o_size, self.o_owner
        cnt, vol, q = self.cnt[book_side], self.vol[book_side], self.q[book_side]
        while volume > 0 and self.n[book_side] > 0:
            price = self.best[book_side]
            dq = q[price]
            while volume > 0:
                oid = dq[0]
                if not o_alive[oid]:
                    dq.popleft()
                    continue
                sz = o_size[oid]
                if sz <= volume:
                    volume -= sz
                    traded += sz
                    own = o_owner[oid]
                    if own == OWN_BG:
                        self.n_filled_bg += 1
                    else:
                        special.append((oid, sz, True))
                    dq.popleft()
                    self.kill(oid)
                    if price not in cnt:
                        break
                else:
                    o_size[oid] = sz - volume
                    vol[price] -= volume
                    traded += volume
                    if o_owner[oid] != OWN_BG:
                        special.append((oid, volume, False))
                    volume = 0
        return traded, special

    def depth_within(self, side, width):
        """Live volume within `width` ticks of the best quote on one side."""
        if self.n[side] == 0:
            return 0
        vol = self.vol[side]
        b = self.best[side]
        tot = 0
        rng = range(b, b - width - 1, -1) if side == BUY else range(b, b + width + 1)
        for p in rng:
            v = vol.get(p)
            if v:
                tot += v
        return tot


def simulate_session(seed, params=None, regime="calm", with_mm=False, plant=None):
    """Simulate one session and return its Level-3 style record stream plus diagnostics.

    regime : "calm" (connectivity c_calm) or "crash" (connectivity c_crash, and the
             largest cluster sells once at a random time).
    plant  : None, "trad" or "layer" (planted buy orders shaped like the paper's synthetic examples;
             sizes come from params["plant_size"], the size of the single 'traditional' order).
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
    plant_info = None
    if plant is not None:
        S = int(P["plant_size"])
        if t_crash is not None:   # crash sessions: the planted order is placed within +-150 s of the crash
            t_s = float(rng.uniform(max(60.0, t_crash - 150.0), min(T - 200.0, t_crash + 150.0)))
        else:
            t_s = float(rng.uniform(60.0, T - 200.0))
        rest = 122.43
        if plant == "trad":
            legs = [(0.0, 0.80, S)]
        else:  # four layers of half size, offsets as in the paper's Table 1b
            half = max(1, int(round(S / 2)))
            legs = [(0.0, 0.92, half), (0.85, 0.76, half), (1.79, 0.60, half), (2.64, 0.44, half)]
        for j, (lag, frac, sz) in enumerate(legs):
            heapq.heappush(sched, (t_s + lag, seq, "plant_submit", (j, frac, sz))); seq += 1
        heapq.heappush(sched, (t_s + rest, seq, "plant_cancel", None)); seq += 1
        plant_info = dict(kind=plant, t_submit=t_s, t_cancel=t_s + rest, size=S, legs=len(legs),
                          oids=[None] * len(legs), filled=0, total=sum(l[2] for l in legs),
                          ev_idx=[], best_bid_at_submit=None)

    # --- market makers --------------------------------------------------------------
    n_mm = P["n_mm"] if with_mm else 0
    lot = P["mm_lot"]
    gam, kk = P["mm_gamma"], P["mm_k"]
    mm_c1 = (1.0 / gam) * math.log(1.0 + gam / kk)
    mm_lam = 0.5 ** (1.0 / P["mm_halflife"])
    mm_var = float(P["mm_var0"])
    mm_inv = [0] * n_mm
    mm_bid = [None] * n_mm
    mm_ask = [None] * n_mm
    mm_maxd = P["mm_max_dist"]
    mm_hor = P["mm_horizon"]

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
        traded, special = book.market(side, volume)
        if t >= 0.0:
            mkt_count += 1
            mkt_volume += traded
            w = int(t / win)
            if w < n_win:
                win_trade[w] += traded
        for oid, qty, full in special:
            own = o_owner[oid]
            if own == OWN_PLANT:
                plant_info["filled"] += qty
            else:
                j = own - OWN_MM0
                mm_inv[j] += qty if o_side[oid] == BUY else -qty
                if full:
                    if o_side[oid] == BUY:
                        mm_bid[j] = None
                    else:
                        mm_ask[j] = None

    def mm_update(t):
        nonlocal mm_var
        risk = gam * mm_var * mm_hor
        for j in range(n_mm):
            qn = mm_inv[j] / lot
            db = mm_c1 + 0.5 * (1.0 + 2.0 * qn) * risk
            da = mm_c1 + 0.5 * (1.0 - 2.0 * qn) * risk
            if db > mm_maxd:
                db = mm_maxd
            if da > mm_maxd:
                da = mm_maxd
            bb, ba = best[BUY], best[SELL]
            mid = 0.5 * (bb + ba)
            pb = int(math.floor(mid - db))
            if pb > ba - 1:
                pb = ba - 1
            oid = mm_bid[j]
            if oid is None or o_price[oid] != pb or o_size[oid] != lot:
                if oid is not None and o_alive[oid]:
                    record(t, CANCEL, BUY, o_price[oid], o_size[oid], OWN_MM0 + j)
                    book.kill(oid)
                mm_bid[j] = book.add(BUY, pb, lot, OWN_MM0 + j)
                record(t, SUBMIT, BUY, pb, lot, OWN_MM0 + j)
            bb, ba = best[BUY], best[SELL]
            pa = int(math.ceil(mid + da))
            if pa < bb + 1:
                pa = bb + 1
            oid = mm_ask[j]
            if oid is None or o_price[oid] != pa or o_size[oid] != lot:
                if oid is not None and o_alive[oid]:
                    record(t, CANCEL, SELL, o_price[oid], o_size[oid], OWN_MM0 + j)
                    book.kill(oid)
                mm_ask[j] = book.add(SELL, pa, lot, OWN_MM0 + j)
                record(t, SUBMIT, SELL, pa, lot, OWN_MM0 + j)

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
    prev_mid = 0.5 * (best[BUY] + best[SELL])
    crash_diag = {}

    def marks_until(tlim):
        """Process whole-second and 0.1 s marks with time <= tlim, in time order."""
        nonlocal gi, next_grid, si, next_sec, prev_mid, mm_var
        while True:
            if next_sec <= tlim and next_sec <= next_grid:
                # 0.1 s mark coinciding with a whole second is recorded first (state before the hook)
                if next_grid <= next_sec and gi < n_grid:
                    grid_bid[gi] = best[BUY]; grid_ask[gi] = best[SELL]
                    gi += 1
                    next_grid = gi / gps
                mid = 0.5 * (best[BUY] + best[SELL])
                r = mid - prev_mid
                prev_mid = mid
                mm_var = mm_lam * mm_var + (1.0 - mm_lam) * r * r
                if si >= 0 and si <= n_sec:
                    sec_mid[si] = mid
                    sec_spread[si] = best[SELL] - best[BUY]
                    sec_depth_b[si] = book.depth_within(BUY, 2 * alpha)
                    sec_depth_a[si] = book.depth_within(SELL, 2 * alpha)
                if n_mm and next_sec < T:
                    mm_update(next_sec)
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
            elif kind == "plant_submit":
                j, frac, sz = payload
                bb = best[BUY]
                price = bb - 2 * alpha + int(round(frac * alpha))
                oid = book.add(BUY, price, sz, OWN_PLANT)
                plant_info["oids"][j] = oid
                if j == 0:
                    plant_info["best_bid_at_submit"] = bb
                plant_info["ev_idx"].append(len(ev_t))
                record(t, SUBMIT, BUY, price, sz, OWN_PLANT)
            elif kind == "plant_cancel":
                for oid in plant_info["oids"]:
                    if oid is not None and o_alive[oid]:
                        plant_info["ev_idx"].append(len(ev_t))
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
        seed=seed, regime=regime, with_mm=with_mm, plant_kind=plant,
        n_clusters=K, largest_cluster=int(sizes.max()),
        n_records=len(ev_t), mkt_count=mkt_count, mkt_volume=mkt_volume,
        n_cancelled_bg=book.n_cancelled_bg, n_filled_bg=book.n_filled_bg,
        t_crash=t_crash, crash_size=crash_size,
        mean_spread=float(np.mean(sec_spread)), median_spread=float(np.median(sec_spread)),
        mean_depth=float(0.5 * (np.mean(sec_depth_b) + np.mean(sec_depth_a))),
        mm_inv_final=list(mm_inv),
    )
    if t_crash is not None:
        s0 = int(math.floor(t_crash))
        seg = sec_mid_a[s0 + 1: min(s0 + 11, n_sec + 1)]
        diag["crash_drop_10s"] = float(sec_mid_a[s0] - seg.min()) if seg.size else 0.0
        s60 = min(s0 + 60, n_sec)
        diag["crash_drop_60s"] = float(sec_mid_a[s0] - sec_mid_a[s60])
        diag["crash_bid_gap"] = float(crash_diag.get("bid_before", 0) - crash_diag.get("bid_after", 0))
    if plant_info is not None:
        diag["plant"] = dict(kind=plant_info["kind"], t_submit=plant_info["t_submit"], t_cancel=plant_info["t_cancel"],
                             size=plant_info["size"], total=plant_info["total"], filled=plant_info["filled"],
                             ev_idx=plant_info["ev_idx"], best_bid_at_submit=plant_info["best_bid_at_submit"])
    return dict(
        t=np.asarray(ev_t, dtype=float), kind=np.asarray(ev_kind, dtype=np.int8),
        side=np.asarray(ev_side, dtype=np.int8), price=np.asarray(ev_price, dtype=np.int64),
        size=np.asarray(ev_size, dtype=np.int64), owner=np.asarray(ev_owner, dtype=np.int16),
        grid_bid=np.asarray(grid_bid, dtype=np.int64), grid_ask=np.asarray(grid_ask, dtype=np.int64),
        sec_mid=sec_mid_a, sec_spread=np.asarray(sec_spread), sec_depth_b=np.asarray(sec_depth_b),
        sec_depth_a=np.asarray(sec_depth_a), win_cancel=np.asarray(win_cancel), win_trade=np.asarray(win_trade),
        diag=diag, params=P,
    )
