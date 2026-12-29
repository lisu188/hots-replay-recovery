# Old fire records as full orders on 98858

[Converter](../fire_records_98858.py) · [Audit](../audit_fire_records_98858.py) · [What a fire record means](../observations/fire-record-checks-98858.json) · [What 98858 writes](../observations/fire-record-evidence-98858.json) · [Result](../observations/native-fire-28414.json) · [Result audit](../observations/native-fire-28414-audit.json)

Most of TEN's missing commands were never lost. When a player issued the same command again, build 41810 wrote a short record that the current client no longer writes. Together with the player's last recorded order, most of these short records contain enough to write the full order. On the [28,414-input checkpoint](CHECKPOINT_28414_98858.md) this raises the placed inputs to 90,851 of 104,257.

## What a fire record is

A fire record is a manager record (event 103) with state 1 or 2 and a new command number. If the old recorder stored a target for it, a target update with the same number comes directly before it. Current recordings contain a full order (event 27) each time.

| Evidence | Measurement |
| --- | --- |
| Names | Blizzard's StarCraft II definitions call states 0, 1 and 2 `e_fireDone`, `e_fireOnce` and `e_fireMany` ([protocol 51702](https://github.com/Blizzard/s2protocol/blob/45b18b873be0e1c7b5a1b72578f7cabdac0f0dbd/json/protocol51702.json)). The record layout equals the one in build 41810. sc2reader describes the event as a repeated call of the last command ([source](https://github.com/ggtracker/sc2reader/blob/upstream/sc2reader/events/game.py)). |
| Later full orders | In 24 old recordings, 1,300 full orders carry a number that a fire record with state 2 had opened. All 1,300 repeat the full order that was the player's last at the time of the fire record. None repeats the order before that one. The order with the next smaller number fits in 1,037. |
| The state itself | It is 1 plus the hold bit of the last full order in 602,673 of 602,674 records of 33 old recordings ([audit](COMMAND_DESCRIPTOR_HISTORY_98858.md)). The remaining record has no earlier order. |
| Current recordings | 80 recordings of 98858 hold 2,338,054 full orders and 1,862,211 manager records. All manager records have state 0. |

Later full orders exist only for state 2. State 1 stands for commands that fire once. The test for them learns from full orders which abilities create a unit at their target on the same tick, and then looks at the fire records.

| Records with a point target | Records | Created that ability's unit |
| --- | ---: | ---: |
| Full orders for Abathur's Toxic Nest | 587 | 496 (84%) |
| Fire records after Toxic Nest | 760 | 632 (83%) |
| Full orders for six other abilities | 561 | 299 (53%) |
| Fire records after these six | 70 | 9 (13%) |
| Fire records after any other command | 266,775 | 2 |

Toxic Nest carries this test. The other six have too few fire records for a rate of their own. In both exceptions in the last row, the player's next record on the same tick is a full order for a nest at the same cell, so the nest belongs to that order.

## Conversion

The converter walks through TEN with one current command per player and stops at any record outside that grammar. TEN has none, and all its 15,469 numbered target updates sit directly before their fire record. The grammar is not general: it refuses 21 of the 23 other old recordings, because those contain updates after a command that is not held.

1. A fire record becomes one full order. Flags and ability come from the player's last recorded order, in the form that the parent already accepted for that player and descriptor. The number and the target come from the record itself. A target update and its fire record become one order.
2. A later target update or release without a number belongs to the current command and receives its number. All 4,108 numbers that the parent had assigned agree.
3. An order stays out if its descriptor, unit target or selection was not converted, if its target was not recorded, or if no genuine 98858 recording contains the same flags, ability, command index and target kind.

| Recorded input | Recorded | Placed | Missing |
| --- | ---: | ---: | ---: |
| Full orders | 4,558 | 4,017 | 541 |
| Fire records | 16,435 | 13,668 | 2,767 |
| Releases | 17,111 | 14,363 | 2,748 |
| Point updates | 32,908 | 30,990 | 1,918 |
| Unit updates | 10,851 | 7,524 | 3,327 |
| Everything else | 22,394 | 20,289 | 2,105 |

The converted stream has 77,262 records, because 13,589 pairs become one order each.

## What stays out

| Reason | Recorded inputs |
| --- | ---: |
| Refers to a command that is itself missing, or is one of the 541 full orders | 6,144 |
| Unit target not translated | 2,272 |
| Not a command: sounds, dialogs, clicks, selections and others | 2,105 |
| Selection not converted | 1,640 |
| Target not recorded | 808 |
| Release of a command whose current order fires once, so nothing is held | 258 |
| Descriptor without an accepted current form | 178 |
| No command number | 1 |

The 808 omitted targets are ordinary orders. The old recorder left a point out when it was at most 256 units (1/16 of a cell) from the player's last recorded target: among 241,411 ordinary repeats that did record a point, none is closer. Where the player clicked is unknown, but the target is not: the old game kept the one already set. [A later stage](STORED_TARGETS_98858.md) adds these orders.

Later projections resolve more of these inputs. [The current status](STATUS_2026-12-29.md) has the total.

## Limits

* The stream keeps old habits that no current recording shows: 49 orders reuse the number of an open command, 323 held commands are never released, and unit targets are repeated. [The next stage](RECORDER_FORM_98858.md) rewrites them.
* For commands that fire once and create no unit, the meaning of the fire record follows from the same rule but has no direct check.
* All 30 order shapes occur in current recordings. Three of them occur in only one recording. 294 of the 13,668 new orders depend on it, 291 of them for one of Kael'thas's unit abilities (link 387).
* The selection rule covers new orders only. 556 orders of the parent follow a selection that was not converted, 503 of them Abathur's. 121 new updates and releases belong to them.
* 17 new orders and 34 new updates and releases fall into periods in which the player's hero is alive in only one of the two builds' revival schedules. The parent already contained six orders and three releases of this kind.
* Unit tags assume the [allocation](CHECKPOINT_27470_98858.md) that the parent relies on. How the client consumes a command was read in the 98348 program only.
* The 308 original synchronization records are preserved, and no target value is established. Nothing here shows that the converted orders reproduce the match, and nothing was played back.

## Checks

The audit starts from the output. It finds each record's command by searching backwards and follows every selection to its last reset. Tick, player, number and target are compared with the recording. Flags, ability, other unit, unit group and vector are compared with the form that the parent accepted for the same player and descriptor. For every record that stays out it checks that the given reason is true. It refuses 22 single changes to the real result, such as another number, target, player or destination.

The converter itself confirms that removing the additions restores the parent's stream. Two builds are identical.

## Earlier results

| Parent | Placed | State |
| --- | ---: | --- |
| 28,414 | 90,851 | Current, described above |
| 27,595 | 90,032 | Valid ([receipt](../observations/qualified-fire-27595.json)) |
| 27,470 | 88,411 | Valid ([receipt](../observations/qualified-fire-27470.json)) |
| 27,595 | 90,045 | Superseded. Six targets came from [18 snapshots with conflicting positions](FIRE_27595_98858.md). |
| 27,470 | 88,424 | Superseded for the same reason ([receipt](../observations/fire-records-98858.json)) |

This work replaces the [conditional activation experiment](ACTIVATION_PAIRS_98858.md), which mapped 62,392 inputs without establishing what a fire record means.

## Reproduction

```text
python fire_record_checks_98858.py TEN CONTROLS PUBLIC --output observations/fire-record-checks-98858.json
python fire_record_evidence_98858.py TEN CHECKPOINT_27470_ZIP S2PROTOCOL_51702_JSON CONTROLS PUBLIC RECORDINGS_98858_JSON RECORDINGS_ROOT
python fire_records_98858.py TEN PARENT_ZIP --private-output NEW_ZIP
python audit_fire_records_98858.py TEN NEW_ZIP
python -m unittest test_fire_records_98858 test_fire_record_checks_98858
```
