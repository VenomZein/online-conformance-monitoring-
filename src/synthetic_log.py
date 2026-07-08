"""A small synthetic event log with a deliberate concept drift.

This lets the streaming monitor run out of the box, before you download the real
Sepsis Cases log. Two behavioural regimes are generated:

  regime A (cases 0 .. drift_at-1):   ER Registration -> ER Triage -> ER Sepsis Triage
                                       -> IV Antibiotics -> Admission NC -> Release A
  regime B (cases drift_at .. end):   a slower pathway where IV Antibiotics is often
                                       skipped or delayed and Admission IC appears,
                                       i.e. the process *drifts*.

Each case is a list of (case_id, activity, timestamp) rows, ordered by timestamp so a
consumer can replay them as an event stream.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import List, Tuple

Row = Tuple[str, str, datetime]

REGIME_A = ["ER Registration", "ER Triage", "ER Sepsis Triage",
            "IV Antibiotics", "Admission NC", "Release A"]

REGIME_B_CORE = ["ER Registration", "ER Triage", "ER Sepsis Triage",
                 "Admission IC", "Admission NC", "Release B"]


def _case_trace(regime: str, rng: random.Random) -> List[str]:
    if regime == "A":
        trace = list(REGIME_A)
        if rng.random() < 0.15:                      # a little natural noise
            trace.insert(3, "Leucocytes")
    else:
        trace = list(REGIME_B_CORE)
        if rng.random() < 0.6:                       # antibiotics often delayed/skipped
            trace.insert(3, "IV Antibiotics")
        if rng.random() < 0.2:
            trace.insert(2, "CRP")
    return trace


def generate(n_cases: int = 1000, drift_at: int = 600, seed: int = 0) -> List[Row]:
    """Return a timestamp-ordered list of (case_id, activity, timestamp) rows."""
    rng = random.Random(seed)
    rows: List[Row] = []
    t0 = datetime(2024, 1, 1)
    for c in range(n_cases):
        regime = "A" if c < drift_at else "B"
        trace = _case_trace(regime, rng)
        # spread each case's events over a few hours; cases start hours apart
        start = t0 + timedelta(hours=c * 3 + rng.randint(0, 2))
        for k, act in enumerate(trace):
            ts = start + timedelta(minutes=15 * k + rng.randint(0, 10))
            rows.append((f"case_{c:04d}", act, ts))
    rows.sort(key=lambda r: r[2])
    return rows


if __name__ == "__main__":
    log = generate()
    print(f"{len(log)} events over {len({r[0] for r in log})} cases")
    for r in log[:6]:
        print(r)
