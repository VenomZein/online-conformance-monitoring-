"""Online conformance monitoring over an event stream.

Two things run incrementally, one event at a time:

  * a **next-activity predictor** -- an online, variable-order Markov model. For each
    context (the last ``order`` activities of a case) it keeps a frequency table of the
    activities that followed, and predicts the most frequent one. This is the standard
    interpretable baseline for next-activity prediction on control-flow, it is genuinely
    online (counts are updated per event), and it makes drift visible: when the process
    changes, the learned transitions lag reality and predictions start to miss.

  * an **ADWIN drift detector** (from ``river``) fed with the per-event correctness
    signal (1 if the prediction was right, else 0). ADWIN maintains an adaptive window
    and flags the events at which the mean of that signal shifts, i.e. concept drift.

Running prediction accuracy is therefore a cheap conformance proxy that can keep up with
a stream. The heavier control-flow conformance (token replay against a discovered net)
lives in ``discovery.py`` and is meant for periodic, batch checks.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from river.drift import ADWIN


class MarkovNextActivity:
    """Variable-order online Markov predictor with back-off.

    Keeps transition counts for contexts of length ``order``, ``order-1``, ... , 1.
    At prediction time it uses the longest context it has already seen, backing off to
    shorter contexts (and finally to the global most-frequent activity) when the longer
    context is new. Updating is a handful of dictionary increments per event.
    """

    def __init__(self, order: int = 2):
        self.order = order
        self.counts: List[Dict[Tuple[str, ...], Counter]] = [
            defaultdict(Counter) for _ in range(order + 1)
        ]
        self.global_counts: Counter = Counter()

    def predict(self, prev: List[str]):
        for k in range(min(self.order, len(prev)), 0, -1):
            ctx = tuple(prev[-k:])
            table = self.counts[k].get(ctx)
            if table:
                return table.most_common(1)[0][0]
        if self.global_counts:
            return self.global_counts.most_common(1)[0][0]
        return None

    def learn(self, prev: List[str], nxt: str) -> None:
        for k in range(1, self.order + 1):
            if len(prev) >= k:
                self.counts[k][tuple(prev[-k:])][nxt] += 1
        self.global_counts[nxt] += 1


@dataclass
class MonitorState:
    seen: int = 0
    correct: int = 0
    drift_points: List[int] = field(default_factory=list)
    accuracy_curve: List[Tuple[int, float]] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        return self.correct / self.seen if self.seen else 0.0


class StreamingConformanceMonitor:
    """Replay (case_id, activity) events and watch for behavioural drift."""

    def __init__(self, order: int = 2, delta: float = 0.002, record_every: int = 25):
        self.model = MarkovNextActivity(order=order)
        self.adwin = ADWIN(delta=delta)
        self.record_every = record_every
        self._hist: Dict[str, List[str]] = {}
        self.state = MonitorState()

    def observe(self, case_id: str, activity: str) -> None:
        prev = self._hist.setdefault(case_id, [])
        if prev:                                     # need context to predict
            y_pred = self.model.predict(prev)
            hit = int(y_pred == activity)

            self.state.seen += 1
            self.state.correct += hit
            if self.state.seen % self.record_every == 0:
                self.state.accuracy_curve.append((self.state.seen, self.state.accuracy))

            self.adwin.update(hit)
            if self.adwin.drift_detected:
                self.state.drift_points.append(self.state.seen)

            self.model.learn(prev, activity)         # prequential: learn after scoring

        prev.append(activity)

    def run(self, log) -> MonitorState:
        for case_id, activity, *_ in log:
            self.observe(case_id, activity)
        return self.state


if __name__ == "__main__":
    from synthetic_log import generate

    log = generate(n_cases=1000, drift_at=600, seed=0)
    state = StreamingConformanceMonitor(order=2, delta=0.002).run(log)

    print(f"events scored          : {state.seen}")
    print(f"final running accuracy : {state.accuracy:.3f}")
    print(f"drift flagged at events: {state.drift_points}")
