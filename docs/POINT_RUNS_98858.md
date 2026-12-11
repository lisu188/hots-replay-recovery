# Three uninterrupted TEN point-update runs

The private stream adds 25 point updates in three same-user runs of eleven, ten and four updates. Its 402 bytes have SHA-256 `b2daccbcda38fc987614e1239fdc078355d19d3a324b8c2ffd16cab84e2afedc`. Each run starts with one of the 186 previously recovered updates. The issuing ordinary order is present in the 21,746-input baseline. Every intervening record for that user in the command/selection stream is a point update and each occupies its own loop. The reconstruction uses the known initial key throughout the run. [Previous updates](MORE_POINT_UPDATES_98858.md)

In the newer controls the scorer observes the initial update key once and keeps all subsequent keys hidden during prediction. At the eleventh update, all 6,567 observations in fourteen 98785 recordings, all 5,017 in the first seven 98858 recordings and all 7,567 in ten held-out 98858 recordings have the predicted number. Every earlier depth also has zero mismatches. The historical candidate positions omit their sequence field. Physical frames were independently re-encoded in each newer recording. [Per-depth measurements](../observations/point-runs-98858.json)

An independent audit traverses the user's original command/selection records from each verified seed, checks the original XYZ and frame digest and rebuilds all 25 enclosed updates and the complete sparse target stream.

```text
python point_runs_98858.py TEN_ORIGINAL PARENT_21746 PREVIOUS_186 INTERVAL_RECEIPT GATE_MAP WELLS_MAP REF1 ... REF31 --history OLD1 OLD2 OLD3 OLD4 --output FRESH_DIR --report point-runs-98858.json
python audit_point_runs_98858.py TEN_ORIGINAL PARENT_21746 PREVIOUS_186 FRESH_DIR
python -m unittest test_point_runs_98858
```
