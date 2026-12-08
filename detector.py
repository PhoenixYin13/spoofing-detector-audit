"""Order-book momentum detector, re-implemented from arXiv:2308.08683.

Every formula here is documented in DETECTOR_FORMULAS.md with its source in the
paper and its verification status. Nothing in this file has been checked by a
human against the typeset PDF.

Pure Python + NumPy.
"""
import numpy as np

SUBMIT, CANCEL = 0, 1
BUY, SELL = 1, -1


def momentum(events, alpha, dt):
    """Per-interval net momentum in the active and passive areas.

    events : dict with
        't'        event times in seconds, measured from the start of the window
        'kind'     0 = limit order submitted, 1 = limit order cancelled
        'side'     +1 = buy, -1 = sell
        'price'    quoted price p*
        'size'     order size s (the "mass")
        'grid_bid' best bid at the START of each sampling interval (length n)
        'grid_ask' best ask at the START of each sampling interval (length n)
      The grid quotes are the paper's b_M(T - dt) and a_M(T - dt): the best
      quotes recorded at the last event of the previous interval.
    alpha  : depth of the active area (same price units as 'price')
    dt     : sampling interval in seconds (the paper uses 0.1)

    Returns a dict with per-interval series 'M_active' (Eq. 5) and 'M_passive'
    (Eq. 6), their cumulative sums, and record counts by area.

    Velocities (Eqs. 1-4, sign reversed for cancellations):
        buy : v = (p - (b - alpha)) / dt      sell : v = (p - (a + alpha)) / dt
    Passive area: the same with 2*alpha in place of alpha, for buys priced in
    [b - 2 alpha, b - alpha] and sells priced in [a + alpha, a + 2 alpha].
    Momentum of an event: m = s * v. Net momentum: sum of m over the interval.
    """
    t = np.asarray(events["t"], dtype=float)
    kind = np.asarray(events["kind"])
    side = np.asarray(events["side"])
    price = np.asarray(events["price"], dtype=float)
    size = np.asarray(events["size"], dtype=float)
    gb = np.asarray(events["grid_bid"], dtype=float)
    ga = np.asarray(events["grid_ask"], dtype=float)
    n = gb.shape[0]

    k = np.minimum(np.floor(t / dt + 1e-9).astype(np.int64), n - 1)  # interval index
    b = gb[k]
    a = ga[k]
    sign = np.where(kind == SUBMIT, 1.0, -1.0)
    buy = side == BUY

    # Active area [b - alpha, a + alpha]
    in_act = (price >= b - alpha - 1e-12) & (price <= a + alpha + 1e-12)
    v_act = np.where(buy, price - (b - alpha), price - (a + alpha)) / dt * sign

    # Passive area: buys in [b - 2 alpha, b - alpha], sells in [a + alpha, a + 2 alpha]
    in_pas = np.where(
        buy,
        (price >= b - 2 * alpha - 1e-12) & (price <= b - alpha + 1e-12),
        (price >= a + alpha - 1e-12) & (price <= a + 2 * alpha + 1e-12),
    )
    v_pas = np.where(buy, price - (b - 2 * alpha), price - (a + 2 * alpha)) / dt * sign

    m_act = size * v_act
    m_pas = size * v_pas
    M_active = np.bincount(k[in_act], weights=m_act[in_act], minlength=n)
    M_passive = np.bincount(k[in_pas], weights=m_pas[in_pas], minlength=n)
    n_pas = int(in_pas.sum())
    n_act = int((in_act & ~in_pas).sum())
    return {
        "M_active": M_active,
        "M_passive": M_passive,
        "cum_active": np.cumsum(M_active),
        "cum_passive": np.cumsum(M_passive),
        "n_active": n_act,
        "n_passive": n_pas,
        "n_outside": int(t.shape[0] - n_act - n_pas),
        "event_interval": k,
        "event_m_passive": np.where(in_pas, m_pas, 0.0),
        "event_in_passive": in_pas,
    }


def deviation(M):
    """Deviation score of each interval: |M_k - mean| / standard deviation.

    Primary reading (DETECTOR_FORMULAS.md, Section 4): per-interval net momentum,
    absolute value, population standard deviation, every interval included.
    """
    M = np.asarray(M, dtype=float)
    sd = M.std()
    if sd == 0.0:
        return np.zeros_like(M)
    return np.abs(M - M.mean()) / sd


def deviation_level(M):
    """Secondary reading: the same score applied to the cumulative curve's level."""
    return deviation(np.cumsum(np.asarray(M, dtype=float)))


def flag_top_k(dev, k=10):
    """The paper's rule: inspect the k largest deviations. Flags k intervals in ANY window."""
    dev = np.asarray(dev)
    k = min(k, dev.shape[0])
    idx = np.argpartition(-dev, k - 1)[:k]
    return idx[np.argsort(-dev[idx])]


def flag_threshold(dev, z_star):
    """Fixed-threshold version added for this experiment: flag intervals with deviation > z_star.

    With a fixed threshold a window can produce no flags at all, so a false-alarm
    rate is defined.
    """
    return np.flatnonzero(np.asarray(dev) > z_star)


def session_alarm(dev, z_star):
    """True if at least one interval of the window exceeds the fixed threshold."""
    return bool(np.max(dev) > z_star) if len(dev) else False
