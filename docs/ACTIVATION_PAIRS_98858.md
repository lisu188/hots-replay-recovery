# Conditional activation pairs, TEN 41810 to 98858

> **Superseded on 29 December 2026** by [fire records as full orders](FIRE_RECORDS_98858.md). The text below describes the earlier experiment.

The [27,034-row checkpoint](CHECKPOINT_27034_98858.md) stays intact. A separate experiment assigns a possible ordinary issue to 10,185 apparent starts. It maps 62,392 of 104,257 input ordinals into 52,207 rows. Each of the 9,060 point pairs and 1,125 unit pairs consumes two source rows. The remaining 41,865 ordinals have no destination. No invented issues enter the base.

## Assumptions under test

* Take an adjacent same-user keyed target update and state 2 at the same tick, after a separated keyless close. Require the next key, no further uses of it, and an earlier physical ordinary issue by this user with a corresponding projected descriptor. Take the new target from the update. The earlier order supplies the descriptor, never the new target. See [movement evidence](COMMAND_BEARINGS_98858.md) for a turn away from the earlier command. The new stream reproduces the pinned 44-byte example at 17512, 17530 and 17531.
* Require detached, invertible fields for unit starts and current target-link observations. The two independent control sets contain 69 distinct games. The December controls add 192 Brightwing targets in three games and 249 Sonya targets in two. Eight hundred other unit starts lack detached fields. Equal snapshots stay separate and unresolved because the receiver can process repeated tags. See [delivery](ORDINARY_TARGET_DELIVERY_98858.md).
* Infer 9,235 closes and 5,753 point updates. The [bounded point rules](PAIRED_FOLLOWERS_98858.md) cover 2,982 runs, allowing a qualifying unit pair on the right. Of these, 2,740 have a gap of at least three, 202 are empty at gap two and 40 have at least four updates at gap two. The [activation rules](ACTIVATION_BOUND_INPUTS_98858.md) cover 6,076 more closes before consecutive activations and 177 before key jumps. Only point-only bodies before jumps supply further updates under this second rule.
* These tests cannot prove that the historical receiver implicitly created a new order or dispatched the ordinary descriptor. A wrong attribution can affect subsequent simulation even when every byte is recoverable.

## Independent checks

Decoding and inverting all 35,358 added source frames recovers 342,246 original bytes including the physical frame deltas. Removing the extension restores the parent wire. All 19,096 emitted manager and update records have one earlier issue, with zero orphan references, duplicate closes or updates after a close. Fifteen keys are reused. The [ordinary command census](ORDINARY_COMMAND_CENSUS_98858.md) shows why the experiment stays conditional.

| Ordinary commands per user | Base | Experiment |
| --- | ---: | ---: |
| Maximum open for any user | 45 | 275 |
| Total open at end | 141 | 813 |
| Reissued while open | 9 | 9 |
| Single visible close between orders | 1,205 | 10,538 |
| Of those, different key from left order | 6 | 51 |

Missing rows can distort these counts. Authentic modern controls have at most one ordinary key open per user and none at the end. Inversion cannot establish synchronization. All 308 source records remain in the nested original. Zero current checksums and no native playback have been verified.

## Reproduce privately

Use the original, the exact base ZIP, the map witnesses used by paired unit starts and the versioned observations. Use a fresh output path each time.

```text
python project_activation_pairs_98858.py TEN BASE27034 GATE WELLS observations --private-output PRIVATE_ZIP
python verify_activation_pairs_98858.py TEN PRIVATE_ZIP observations
python -m unittest test_activation_pairs_98858 test_paired_projection_98858 test_paired_unit_starts_98858
```

Two builds produced 4,640,014 bytes with SHA-256 `115b75102d44f05cb8f08f77ebdf39d926d655614d97b751f7dec8cbf8b3119c`. The 655,556-byte conditional stream hashes to `d348609df7b16681e974c5ceae11888fcafbd461dba786b85d9c81a0dcb3ec65`. The archive contains the full private baseline, stream, links, source mapping and report. Publish only the source and aggregates.
