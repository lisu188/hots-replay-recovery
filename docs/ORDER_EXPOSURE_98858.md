# Does an update on the issue loop reveal the initial target?

No update on the issue loop reproduced the complete initial target in this sample. Of 1,344,227 recorded ordinary orders following an identical descriptor, 1,315,808 had no same-key update on their issue loop. The other 28,419 all changed the target. Even when the first update arrived later, none matched the initial target.

The [71 modern recordings](../observations/order-exposure-98858-adjacent.json) are the same 14 on build 98785 and 57 on 98858 as in the [point threshold study](POINT_THRESHOLD_CONTROLS_98858.md). That study tested distances. This test instead hides the recorded target and asks whether the first update recovers it. No historical game contributes to the sample.

## Selection and scoring

Per user, retain types 25, 27, 28, 29 and 101 through 105. Require a unique nonzero order key and matching ordinary descriptors on this and the nearest earlier type 27. Both must have flags 0x80108, a point or unit target and no ability, vector, group or other unit. Types 25, 101 and 102 reset this history. A manager ends observation on its own key. Other keys can interleave. Use the actual issue key to give the reconstruction its best possible reference, then compare the first same-key update with the hidden target. Also check every additional same-loop update for an exact return.

* **Start** additionally requires a preceding state-zero close at least one loop earlier and key one above the highest previous 27, 103, 104 or 105 key.
* **Forward** additionally requires zero or more consecutive updates, a state-zero close, and a type 27 with the next key at least one loop after that close. The forward boundary ignores update and close keys. The two and three subsets increase the minimum gap before the issue.

The groups overlap. A point match requires all XYZ fields. Unit equality covers flags, timer, full tag, snapshot link, both optional owners and XYZ. Tag zero is kept separate. The reader checks the inventory, archive, game member and index hashes, then decodes physical targets and verifies examples with the named protocol and writer.

| Group and issue | Issues | No update | First later | First on issue loop | Of those, changed target class |
|---|---:|---:|---:|---:|---:|
| All point | 1,169,576 | 398,184 | 743,664 | 27,728 | 178 |
| All unit | 174,651 | 148,710 | 25,250 | 691 | 556 |
| Start point | 1,059,733 | 365,166 | 668,217 | 26,350 | 156 |
| Start unit | 144,490 | 122,545 | 21,318 | 627 | 509 |
| Forward with gap ≥3, point | 233,514 | 81,972 | 144,948 | 6,594 | 37 |
| Forward with gap ≥3, unit | 30,310 | 25,974 | 4,177 | 159 | 138 |

Across all same-loop first updates, 27,550 point-to-point transitions changed XY, 133 unit-to-unit transitions switched tags and two had different snapshots with zero tags. The remaining 734 changed class. For 158 issues with multiple updates that loop, no subsequent update returned to the original target.

## What survives after hiding the issue?

Require the start conditions, an immediately following filtered update on that key and loop, then a same-key manager on the same loop in the very next physical frame. All 539 examples change the target. In 505 the visible update even has the same target class as the preceding order. Requiring that class agreement would still leave 505 errors. The forward boundary with a minimum preceding gap of three leaves 246 examples, including these four distinct failure modes.

| Recording prefix | Hidden order ordinal | Update ordinal | Manager ordinal | Result of copying the update |
|---|---:|---:|---:|---|
| 111471de | 28,357 | 28,358 | 28,359 | Different XY |
| 33331fd8 | 91,770 | 91,771 | 91,772 | Different unit tag |
| 3685bce1 | 20,483 | 20,484 | 20,485 | Point replaces unit |
| 0a658036 | 111,314 | 111,315 | 111,316 | Unit replaces point |

All 1,683,441 indexed managers in these 71 recordings have **state zero**. There is no state-two comparison here. The result rules out using modern target updates as general copies of a suppressed order. It leaves open whether the historical producer merged a target with activation, as assumed by the [point](PAIRED_POINT_STARTS_98858.md) and [unit](UNIT_OVERLAY_98858.md) experiments. These observations alone cannot adjudicate those starts.

The receipt splits each group by hidden target class P or U. Absent, later and now partition each group. Prior compares the preceding order to the hidden order. Now and later labels compare the first update with the hidden target. The adjacent counts always require the start conditions. Examples list prior issue, hidden issue, first update if present, additional same-loop updates and, for adjacent examples, the manager ordinal. The public report retains only adjacent examples under the most restrictive matching group.

## Reproduction

```text
python order_exposure_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json OUTPUT
python -m unittest test_order_exposure_98858
```
