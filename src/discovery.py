"""Batch control-flow conformance checking with pm4py.

Given an event log (or a slice of it), discover a process model and measure how well the
log conforms to it. Two complementary numbers are reported:

  * **fitness**  -- can the model replay the observed traces? (token-based replay)
  * **precision** -- does the model allow *only* what the log does, or much more?

Running this on an early slice of the stream and again on a later slice is the batch
counterpart to the streaming detector: a drop in fitness/precision between slices is
direct, control-flow evidence that behaviour has changed.

Requires ``pm4py`` and the real Sepsis log (or any XES). The streaming demo does not
need this module.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ConformanceScores:
    fitness: float
    precision: float
    n_traces: int


def discover_and_score(df) -> ConformanceScores:
    """Discover an inductive-miner Petri net from ``df`` and score fitness + precision."""
    import pm4py

    net, im, fm = pm4py.discover_petri_net_inductive(df)

    fit = pm4py.fitness_token_based_replay(df, net, im, fm)
    fitness = fit.get("log_fitness", fit.get("average_trace_fitness", float("nan")))

    precision = pm4py.precision_token_based_replay(df, net, im, fm)

    n_traces = df["case:concept:name"].nunique()
    return ConformanceScores(fitness=float(fitness),
                             precision=float(precision),
                             n_traces=int(n_traces))


def compare_slices(df, split_fraction: float = 0.6) -> None:
    """Score an early vs. late slice of the log and print the difference.

    The slices are cut on ordered case ids so that each half is a coherent set of whole
    cases rather than truncated traces.
    """
    import pm4py

    case_col = "case:concept:name"
    ordered_cases = list(dict.fromkeys(
        df.sort_values("time:timestamp")[case_col].tolist()))
    cut = int(len(ordered_cases) * split_fraction)
    early_ids, late_ids = set(ordered_cases[:cut]), set(ordered_cases[cut:])

    early = df[df[case_col].isin(early_ids)]
    late = df[df[case_col].isin(late_ids)]

    s_early = discover_and_score(early)
    s_late = discover_and_score(late)

    print(f"{'slice':<8}{'traces':>8}{'fitness':>12}{'precision':>12}")
    print(f"{'early':<8}{s_early.n_traces:>8}{s_early.fitness:>12.3f}{s_early.precision:>12.3f}")
    print(f"{'late':<8}{s_late.n_traces:>8}{s_late.fitness:>12.3f}{s_late.precision:>12.3f}")
    print(f"\nfitness change  : {s_late.fitness - s_early.fitness:+.3f}")
    print(f"precision change: {s_late.precision - s_early.precision:+.3f}")


if __name__ == "__main__":
    from data import load_sepsis_dataframe

    df = load_sepsis_dataframe()
    print(f"loaded {df['case:concept:name'].nunique()} cases, {len(df)} events\n")
    compare_slices(df)
