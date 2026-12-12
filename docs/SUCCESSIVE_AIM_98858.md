# Ordinary point orders after explicit abilities

The [projection](../observations/successive-aim-98858.json) adds **28 point
updates and 31 state-zero closes** to the [26,639-row parent](CHECKPOINT_26639_98858.md).
Thirty earlier point projections agree exactly. Only the absent sequence field
is supplied on the 59 new rows. No earlier close, issue, manager activation or
synchronization row is added.

## Physical order and the missing key

Retain 25, 27, 28, 29 and 101 through 105 in physical order per user across
the whole match. Require a translated ordinary point order K with flags
0x100108, no ability, group or other unit, and a fresh unique key. Immediately
follow it with one or more physically keyless 104s and one physically keyless
state-zero close. The very next boundary must be an order or the
[previously checked activation form](BOUNDED_AIM_98858.md). A paired activation
requires the keyed update and state two to share a key and tick and be adjacent
even in the unfiltered stream.

Two prefixes qualified.

* Twelve intervals with Q = K+1 and one with Q = K+2 start after an earlier
  close, optional explicit non-hold orders, a unique no-target held ability
  K−1 (flags 0x100100), and a second close. Leave both earlier closes alone.
* Eighteen with Q = K+2 follow the [explicit non-hold prefix](INTERRUPTED_AIM_98858.md)
  from a previous close. Any state-one pair must be globally adjacent,
  on the same tick and fresh, with no other uses of that pair's key.

For all 19 Q = K+2 intervals, K+1 is absent from every recorded and projected
27/103/104/105 of that user anywhere in the match. The full filtered history
excludes an intervening command, manager boundary, selection change or reset.
Keep the gap. It authorizes no simulated use of K+1 and says nothing about
why that number is missing. Require literal equality on all existing updates
and no other projected uses of K. The right edge is a physical order seven
times and state two 24 times. No creator is inferred for state two.

The two traversal directions check primary hero identity, generation, life,
ownership, selection and unresolved revive windows. All 58 successive XY
distances squared exceed 65,536, with minimum 70,225. Z minus the sampled
terrain ranges from −76 to +421 and stays unchanged.

## Independent recorded labels

The [masked study](../observations/successive-aim-calibration-98858.json)
uses the 75 recordings from the [previous study](INTERRUPTED_AIM_98858.md).
Modern held controls require 0x80100 with an explicit ability and no target,
other unit, group or vector. These detailed held subgroups use the 71 current
recordings only. Non-hold controls include four intermediate builds. All use
real type-27 right boundaries. Mask every update and close key during admission.
Check whether a skipped key occurred anywhere in those labels only after
selection. No such reference occurred in the three qualifying groups.

| Prefix | Q−K | Intervals | Points | Labelled closes | TEN intervals |
|---|---:|---:|---:|---:|---:|
| Held then closed | 1 | 1,136 | 3,688 | 1,136 | 12 |
| Held then closed | 2 | 147 | 456 | 147 | 1 |
| Non-hold | 2 | 1,879 | 9,337 | 1,862 | 18 |

All 13,481 point and 3,145 available close labels matched K. Build 66488
supplies no key for 17 closes. The following counts separate the exact
sequence gap from the time since the preceding filtered event. Each cell gives
TEN intervals / control intervals for that time bucket.

| Prefix and Q−K | 0 loops | 1 loop | 2 loops | ≥3 loops |
|---|---:|---:|---:|---:|
| Held 1 | 6 / 155 | 4 / 238 | 2 / 145 | 0 / 598 |
| Held 2 | 0 / 68 | 0 / 58 | 0 / 10 | 1 / 11 |
| Non-hold 2 | 0 / 212 | 5 / 371 | 3 / 301 | 10 / 995 |

The sparsest used bucket is the sole held Q = K+2 case. Its seven points
were already projected and its earlier close is 17 loops before K. The 11
control intervals in that bucket include up to 108 points. The comparison
groups delays ≥3 together. It does not establish exact 17-loop equivalence.

**Limits and negative controls.** In 98858 recording 111471de, earlier close
97,702 does not belong to K−1 before issue 97,715. Hence the earlier close
serves only as a boundary. Dropping the preceding flag and clean history
requirements also admits a wrong child close, 118,164 after 118,108 in 4491014c.
Larger gaps are withheld. For example, the non-hold Q−K = 11 group with delay
≥3 has only three controls. Issue 63,908 additionally crosses the actor's death.
Consecutive ordinary runs separated by a single explicit ability but no close
also have too few matching examples. Controls do not establish the legacy
state-one/state-two substitutions, simulated state, sync or native playback.

## Reproduction

Use the same pinned control lists and private map and lifetime inputs as
the preceding study. Use fresh output paths.

```text
python successive_aim_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json PUBLIC HANAMURA CONTROLS --workers 3
python successive_aim_98858.py TEN GATE WELLS INTERVALS INPUTS26639 CONTROLS FRESH
python audit_successive_aim_98858.py TEN GATE WELLS INTERVALS INPUTS26639 FRESH
python -m unittest test_successive_aim_98858
```

Two outputs match on all four files. The [reverse audit](../observations/audit-successive-aim-98858.json)
reconstructs from Q and rejects ten corruptions. Seven synthetic tests cover
flags, prefix and boundary eligibility, skipped numbers, overlap, and masked
counterexamples.
