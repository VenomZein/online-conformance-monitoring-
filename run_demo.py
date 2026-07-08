"""Zero-setup demo: run the streaming monitor on the synthetic drifting log and plot.

Produces results/streaming_accuracy.png showing running accuracy over the stream with
the injected drift and the ADWIN-flagged drift points marked.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from synthetic_log import generate
from streaming import StreamingConformanceMonitor

RESULTS = os.path.join(os.path.dirname(__file__), "results")
os.makedirs(RESULTS, exist_ok=True)


def main() -> None:
    n_cases, drift_at = 1000, 600
    log = generate(n_cases=n_cases, drift_at=drift_at, seed=0)
    monitor = StreamingConformanceMonitor(order=2, delta=0.002, record_every=25)
    state = monitor.run(log)

    print(f"events scored          : {state.seen}")
    print(f"final running accuracy : {state.accuracy:.3f}")
    print(f"drift flagged at events: {state.drift_points}")

    # approximate event index of the true drift (cases start in order)
    events_per_case = state.seen / n_cases
    true_drift_event = int(drift_at * events_per_case)

    xs = [p for p, _ in state.accuracy_curve]
    ys = [a for _, a in state.accuracy_curve]
    plt.figure(figsize=(7, 4))
    plt.plot(xs, ys, label="running accuracy")
    plt.axvline(true_drift_event, color="grey", ls="--", label="injected drift")
    for i, dp in enumerate(state.drift_points):
        plt.axvline(dp, color="crimson", ls=":",
                    label="ADWIN drift" if i == 0 else None)
    plt.xlabel("events processed"); plt.ylabel("running next-activity accuracy")
    plt.title("Streaming conformance: accuracy and detected drift")
    plt.legend(); plt.tight_layout()
    out = os.path.join(RESULTS, "streaming_accuracy.png")
    plt.savefig(out, dpi=130); plt.close()
    print(f"\nfigure written to {out}")


if __name__ == "__main__":
    main()
