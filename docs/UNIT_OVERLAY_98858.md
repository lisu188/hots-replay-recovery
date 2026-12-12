# TEN 41810 to 98858, conditional unit targets

December 12, 2026. The [baseline](CHECKPOINT_25044_98858.md) covers 25,044 of 104,257 recorded input events. A separate, removable experiment covers 50,952 source ordinals (48.87%) under the hypotheses below, leaving 53,305 gaps. Its 41,732 destination rows include all baseline events unchanged.

| Contribution | Source events with a destination | Destination rows |
| --- | ---: | ---: |
| Baseline | 25,044 | 25,044 |
| [Earlier point experiment](PAIRED_CHECKPOINT_98858.md) | 24,234 | 15,947 |
| Unit update and paired state-two manager | 1,026 | 513 |
| Exact unit snapshot repetitions | 420 | 0 |
| Proposed unit closes | 228 | 228 |
| Total | 50,952 | 41,732 |

## Assumptions under test

* The missing command may use the last ordinary order descriptor and take its target from the adjacent 105 and 103 pair. The [historical comparisons](LEGACY_UNIT_HISTORY_98858.md) support descriptor continuity where the key returns. They do not prove a missing order on a nonreturning key or its target at activation. State one stays out.
* [The generator](../paired_unit_starts_98858.py) holds the eligible preceding orders fixed at 25,038 to isolate this experiment from the six newly recorded orders. Use the same user, adjacency, new key, preceding close and reset checks as the point experiment. Use the detached target for that exact original frame. Prove the tag repartition, preserve owner fields and XYZ, and require [matching ordinary type links](UNIT_TARGET_EQUALITY_98858.md) in at least two 98858 recordings. Of 521 otherwise eligible pairs, eight Sonya pairs lack a second recording.
* A repeated snapshot may correspond to the same current order. Apply this assumption only with at least two loops between the previous close and the start, then a state-zero close followed at least one loop later by the next order with key K+1. This boundary is itself conditional in 207 of 228 cases (170 unit and 37 point starts). The other 21 boundaries are recorded orders. [Masked controls](REPEATED_UNIT_CONTROLS_98858.md) support assigning K to a close after an empty interval. They do not establish that the original interval can be treated as empty.
* Require every intervening filtered event to be a keyless 105 with the exact original target, a separately bound field and an identical translated snapshot. Equality of valid tags alone is insufficient. Three intervals were empty, 225 contained one to four repetitions. Retain every original ordinal and tick. No original bytes are discarded from the private baseline.

Each unit link contains the update, manager and preceding order ordinals, key, user, loop, old type link, a list of repetition ordinals and loops, then the optional close and next boundary ordinals. Each repetition shares the output index of its earlier start. A later source event can therefore refer backward in the destination map. Do not recover time from this index.

## Reproduction

Use the [previous point archive](PAIRED_CHECKPOINT_98858.md) as POINTS, the [new baseline](CHECKPOINT_25044_98858.md) as BASE, and the reports in observations. Use fresh output locations.

```text
python paired_unit_starts_98858.py TEN POINTS observations/paired-unit-links-98858.json observations/repeated-unit-controls-98858-tags.json observations/unit-target-equality-98858.json UNITS
python unit_overlay_98858.py BASE POINTS UNITS FRESH_ZIP
python verify_unit_overlay_98858.py TEN FRESH_ZIP
python -m unittest test_paired_projection_98858 test_paired_unit_starts_98858
```

[Unit-only receipt](../observations/paired-unit-starts-98858.json) · [Independent full audit](../observations/audit-unit-overlay-98858.json)

Two builds produced identical archives. The independent verifier reconstructs the output from the original, the parent's 11,723 edits, detached fields and three link tables. It checks all 534,813 target bytes with both codecs, inverts the 25,908 additional source frames (284,939 bytes) and restores the 25,044 and 25,038 baselines. This leaves 79,213 unresolved events in the baseline. The first gap in both projections is still ordinal 33. All 308 original synchronization records are preserved, with zero verified for 98858. Deterministic simulation, checksums and native playback remain unverified.
