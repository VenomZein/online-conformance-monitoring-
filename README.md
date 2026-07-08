# Online Conformance Monitoring of Hospital Patient Pathways

Monitoring whether a running process still behaves the way it used to, using the real
**Sepsis Cases** hospital event log. The project has two layers:

* a **streaming layer** that scores every event as it arrives, with an online
  next-activity predictor and an **ADWIN** concept-drift detector, and
* a **batch layer** that discovers a process model and measures control-flow
  **fitness** and **precision** on slices of the log with `pm4py`.

Together they answer the same question at two time-scales: *is current behaviour still
conformant with what we have seen before, and if not, when did it change?*

## The idea

Patient pathways are a process: `ER Registration -> ER Triage -> ER Sepsis Triage ->
IV Antibiotics -> Admission -> Release`, with variants. Two signals tell us whether new
cases conform to the established behaviour.

1. **Streaming (cheap, per event).** An online, variable-order Markov model predicts the
   next activity of a case from its recent history. Its running accuracy is a proxy for
   conformance: while behaviour is stable the model predicts well; when the process
   drifts, its learned transitions lag reality and accuracy drops. That per-event
   correctness signal is fed to **ADWIN**, which keeps an adaptive window and flags the
   event where the mean shifts. The predictor is deliberately transparent (transition
   frequencies with back-off) rather than a black box, which is the usual baseline for
   next-activity prediction and makes the drift interpretable.

2. **Batch (heavier, periodic).** Discover a Petri net with the inductive miner and use
   token-based replay to get **fitness** (can the model replay observed traces?) and
   **precision** (does the model allow only what the log does?). Scoring an early slice
   against a late slice turns a drift into a concrete drop in these numbers.

## Layout

```
src/synthetic_log.py   small event log with an injected drift (zero-setup demo)
src/streaming.py       online Markov next-activity predictor + ADWIN drift detector
src/discovery.py       pm4py process discovery, token-replay fitness & precision
src/data.py            load the real Sepsis XES log or the synthetic stream
run_demo.py            runs the streaming monitor on synthetic data, writes a plot
results/               generated figures
data/                  put the Sepsis log here (not bundled)
```

## Run the demo (no download needed)

```bash
pip install -r requirements.txt
python run_demo.py
```

Expected output:

```
events scored          : 5415
final running accuracy : 0.895
drift flagged at events: [3168]
```

The injected drift is at case 600 of 1000; ADWIN flags it near event 3168, which is
where those later cases enter the stream. The plot in `results/streaming_accuracy.png`
shows the running accuracy with the true and detected drift marked.

## Run on the real Sepsis log

1. Download **Sepsis Cases - Event Log** (Mannhardt, 2016) from the 4TU.ResearchData
   repository: <https://data.4tu.nl/articles/dataset/Sepsis_Cases_-_Event_Log/12707639>
   (DOI `10.4121/uuid:915d2bfb-7e84-49ad-a286-dc35f063a460`).
2. Place `Sepsis Cases - Event Log.xes.gz` in `data/`.
3. Batch conformance across an early vs. late slice:

   ```bash
   python -c "from src.data import load_sepsis_dataframe; from src.discovery import compare_slices; compare_slices(load_sepsis_dataframe())"
   ```

   To run the streaming monitor on the real log, build the stream with
   `load_event_stream("sepsis")` and pass it to `StreamingConformanceMonitor().run(...)`.

## Notes

The synthetic log exists only so the streaming pipeline runs immediately and is testable;
the real analysis target is the Sepsis log. The Markov predictor and ADWIN are
independent of the source, so nothing in `streaming.py` changes when you switch to the
real data. `pm4py` is only needed for the batch `discovery.py` path.

## References

- F. Mannhardt, *Sepsis Cases - Event Log*, 4TU.ResearchData (2016).
- A. Bifet and R. Gavalda, *Learning from time-changing data with adaptive windowing*
  (ADWIN), SDM 2007.
