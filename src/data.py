"""Loading event logs.

Two sources are supported:

  * the real **Sepsis Cases** event log (Mannhardt, 2016), an XES file of ~1,050 real
    emergency-department cases, ~15,000 events and 16 activities. It is not bundled here
    (see README for the download link); place ``Sepsis Cases - Event Log.xes.gz`` under
    ``data/``.

  * the bundled **synthetic** log (``synthetic_log.generate``) with an injected drift,
    used for a zero-setup smoke test.

``load_event_stream`` returns a flat, timestamp-ordered list of
``(case_id, activity, timestamp)`` rows that both the streaming monitor and the plots
consume.
"""

from __future__ import annotations

import os
from typing import List, Tuple

Row = Tuple[str, str, object]

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
SEPSIS_FILE = os.path.join(DATA_DIR, "Sepsis Cases - Event Log.xes.gz")


def load_sepsis_dataframe():
    """Return the Sepsis log as a pm4py-formatted pandas DataFrame."""
    import pm4py

    if not os.path.exists(SEPSIS_FILE):
        raise FileNotFoundError(
            f"Sepsis log not found at {SEPSIS_FILE}. Download it (see README) "
            "and place it under data/."
        )
    log = pm4py.read_xes(SEPSIS_FILE)
    return pm4py.convert_to_dataframe(log)


def stream_from_dataframe(df) -> List[Row]:
    """Flatten a pm4py DataFrame to a timestamp-ordered event stream."""
    cols = {
        "case": "case:concept:name",
        "act": "concept:name",
        "ts": "time:timestamp",
    }
    sub = df[[cols["case"], cols["act"], cols["ts"]]].copy()
    sub = sub.sort_values(cols["ts"])
    return list(sub.itertuples(index=False, name=None))


def load_event_stream(source: str = "synthetic", **kwargs) -> List[Row]:
    """Unified entry point. ``source`` is ``"synthetic"`` or ``"sepsis"``."""
    if source == "synthetic":
        from synthetic_log import generate
        return generate(**kwargs)
    if source == "sepsis":
        return stream_from_dataframe(load_sepsis_dataframe())
    raise ValueError(f"unknown source: {source!r}")
