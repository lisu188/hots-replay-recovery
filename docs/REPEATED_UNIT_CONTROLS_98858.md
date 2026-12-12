# Repeated unit orders in modern recordings

The [masked reference study](../observations/repeated-unit-controls-98858-tags.json) uses the [same inventory](../observations/single-prefix-controls-98858.json) as the repeated point study. The development group contains 14 games on 98785 and 45 on 98858. The separate comparison group has twelve games on 98858. Both groups have been used for other measurements. The original and all other 41810 recordings are excluded.

Work in per-user histories of types 25, 27, 28, 29 and 101 through 105. The nearest prior type 27 must be an implicit point or unit order with flags 0x80108. The candidate must be an implicit unit order with the same flags and a unique nonzero key K. Both orders must omit the ability, vector, group and other unit. Require an immediately preceding state-zero close at least one loop earlier. Allow zero or more consecutive point or unit updates before the next state-zero close, including a close on the order tick. The next filtered event must be an order of any kind at least one loop later with key K+1. The predictor receives masked histories with all manager and update keys removed. It predicts K for every update and the close.

Each recording, game member and history index is hash-checked. Prior issues and both closes are checked on the wire. The current issue, its updates and the next order are decoded from individual physical frames and re-encoded as a batch with the independent native schema. For unit snapshots, tracker grounding requires a live generation with strictly prior evidence and matching control and upkeep owners. Tracker evidence is scored separately and never used to reject a forecast.

## Results

The table gives overlapping subsets. Counts show the number of frames in development and validation respectively. All observed errors were in development game 7e4a58a2.

| Minimum gaps before / after | Updates included | Point updates | Unit updates | Closes | Wrong keys |
|---|---|---:|---:|---:|---|
| 1 / 1 | Any | 21,410 / 3,892 | 2,943 / 684 | 108,756 / 22,292 | 12 points, 1 close |
| 2 / 1 | Any | 10,577 / 1,671 | 1,431 / 294 | 52,185 / 10,225 | 2 points |
| 3 / 1 | Any | 5,637 / 894 | 727 / 144 | 26,611 / 5,341 | 0 |
| 2 / 2 | Any | 6,268 / 913 | 832 / 191 | 30,899 / 6,018 | 0 |
| 1 / 1 | None | 0 | 0 | 92,577 / 18,957 | 1 close |
| 2 / 1 | None | 0 | 0 | 44,436 / 8,745 | 0 |
| 1 / 2 | None | 0 | 0 | 47,653 / 9,537 | 0 |
| 3 / 1 | None | 0 | 0 | 22,736 / 4,595 | 0 |

With no updates, issue 193528 had key 3277 but close 193536 used 3274. Both gaps and the close delay were one loop. For minimum gaps 2 / 1, the development sample has 1,042, 20,830, 19,003 and 3,561 no-update closes after zero, one, two and at least three loops. The validation figures are 129, 4,058, 3,960 and 598. Immediate closes therefore have direct witnesses.

None of the 3,627 type 105 updates repeated the immediately preceding unit snapshot exactly. Eighty returned to an exact copy of the initial target after intervening changes. Of 207 adjacent type 105 pairs, 205 switched tags and two carried different snapshots with tag zero. All 46 same-tag observations, including the 44 following a recorded issue, had tag zero and update flags 175. Their coordinates changed in all 46 and their snapshot links in 42. A repeated zero tag does not identify a unit. Of the 3,581 tag switches, 3,335 have two tracker-grounded endpoints and 1,960 of those change tracker type.

The no-update counts test the shape that would remain if a repeated snapshot were suppressed. They do not prove that discarding old updates is safe or that a historical type 105 and state-two pair establishes a new order. The right boundary here is always a physical type 27. Substitution of a conjectured next order requires separate evidence.

## Reading the receipt

Summary keys give minimum gaps before the issue and after the close, then a suffix class. Classes are Z for zero updates, R for one or more exact copies of the initial full unit snapshot only, S for same-tag unit updates with at least one differing field, U for unit-only updates with any tag switch, P for points only and M for mixed updates. Per-game cell keys give the prior issue class P or U, observed gaps before and after, close delay and suffix class. All three time fields in the cell key are capped at three loops. The separate close-delay histograms are uncapped.

Vectors contain runs, points, unit updates, tag switches, exact copies of the initial snapshot, wrong point keys, wrong unit keys, wrong close keys and runs with any wrong key. Tag switches compare successive unit snapshots starting at the issue, even across a point update. Transition labels use the immediately prior event type. A 104-to-105 comparison uses the last known unit as its reference. Examples give issue, preceding unit and update ordinals. Error examples give issue and failing frame ordinals, predicted key and actual key.

```text
python repeated_unit_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json OUTPUT
```
