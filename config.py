"""Frozen parameters for all arms (primary configuration and the heavy-tail sensitivity)."""
import json, os
from simulator import DEFAULTS

HERE = os.path.dirname(os.path.abspath(__file__))


def load(tag="primary"):
    with open(os.path.join(HERE, f"calibration_{tag}.json")) as f:
        c = json.load(f)
    P = dict(DEFAULTS)
    P.update({k: v for k, v in c["overrides"].items() if not k.startswith("_")})
    P.update(alpha=c["alpha"], mm_var0=c["mm_var0"], plant_size=c["plant_size"], mm_lot=c["mm_lot"])
    return P, c
