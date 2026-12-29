# Orders whose recording leaves out the target

[Evidence](../observations/stored-target-evidence-98858.json) · [Result](../observations/stored-targets-98858.json) · [Audit](../observations/audit-stored-targets-98858.json) · [Fire records](FIRE_RECORDS_98858.md)

Build 41810 did not record a target when a player repeated an ordinary order at most 256 units (1/16 of a cell) from the last recorded one. TEN has 877 such orders that were otherwise ready to convert. They stayed out because nobody knows where the player clicked. The conversion does not need that click. It needs the target that the old game used, and that is the one already set.

This adds 2,355 inputs. The projection now places 97,245 of 104,257.

## Why the old game kept the stored target

A recording holds every input of the simulation, and the old client can replay a match from it. It cannot have used a point that is missing from the file. Two measurements on 24 recordings of build 41810 agree.

**Later points.** The recorder compares each new point with the stored one. If the stored point stays in place, no later recorded point of the same order can lie within 256 units of it. If the game had silently moved to the new click, the comparison would use that click, and some later points would come close to the stored one again. Recordings of build 98858 contain every click, so they show how many to expect.

| First point after an order without a target | Repeats | Within 256 units | Updates | Within 256 units |
| --- | ---: | ---: | ---: | ---: |
| 24 recordings of 41810 | 7,529 | 0 | 11,753 | 0 |
| Clicks from 83 recordings of 98858, if the game had moved | 23,679 | 97 | 18,114 | 224 |

At the rates in the second row, about 176 of the old points would lie within 256 units. None does.

**Resting places.** Another player's order on a hero contains the hero's exact position. A hero that has arrived shows the point that the game used. Each stop counts once, after at least 8 ticks without a new target. Heroes farther than 256 units from the last recorded point are ignored, because they had not arrived or were moved.

| Last order of the hero | Stops | Exactly on the last recorded point |
| --- | ---: | ---: |
| With a recorded target | 142 | 140 |
| Without a target | 17 | 16 |

In recordings of 98858 a repeated click inside this radius hits the same point in only [45% of cases](SAME_LOOP_TARGETS_98858.md). Why three heroes stand slightly beside the point was not examined.

## What is added

| Recorded inputs | Added |
| --- | ---: |
| Orders without a target | 876 |
| Later point updates of these orders | 607 |
| Their releases | 872 |

Each order takes its number from the fire record, its target including the height from the player's last recorded target, and everything else from the accepted form of the same descriptor. An order on exactly the previous point is normal on 98858: it occurs in all 83 recordings.

One order stays out. Its stored target is a unit that has no translation yet. 25 orders follow a selection of Abathur's that was not converted, but at that moment the same units are selected in both streams.

## Checks

The audit does not call the builder. For every added record it walks back through the player's records to the target, the last full order and the command. It also replays the selections of both streams. It refused 200 random changes to the real result, including removed records and swapped points. Removing the additions restores the previous stream byte for byte, a second codec reproduces all 82,717 records, and two builds are identical.

The private archive has 10,654,638 bytes, SHA-256 `f3b0594d635e3e872b902fd08057cb5bfdb95f8bfc03d794d3b0ce5249e58e84`. The [recorder form](RECORDER_FORM_98858.md) is built from it.

## Limits

* This settles which target the old game was given. It does not show that 98858 moves a hero there in the same way.
* None of the 308 target synchronization values is known, and nothing was played back.

## Reproduction

```text
python stored_target_evidence_98858.py TEN INDEX observations CONTROLS PUBLIC --output observations/stored-target-evidence-98858.json
python stored_targets_98858.py TEN PROJECTION_94890 observations NEW_ZIP
python audit_stored_targets_98858.py TEN PROJECTION_94890 NEW_ZIP
python -m unittest test_stored_targets_98858
```

INDEX, CONTROLS and PUBLIC are the private lists described in [the recorder form](RECORDER_FORM_98858.md#reproduction).
