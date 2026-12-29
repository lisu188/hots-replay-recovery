# Old fire records as full orders on 98858

**Correction on 29 December 2026.** [The revised projection](FIRE_27595_98858.md) respects the 18 excluded historical snapshots. It maps 88,411 inputs on the same parent and 90,032 with the terrain additions. The two v1 receipts and numbers below describe a superseded experiment at commit `ac50dd4`. Use the v2 receipts for subsequent work.

## Historical measurement

The first implementation assigned 88,424 of 104,257 inputs, up from 27,470. Most missing inputs were never lost. Build 41810 wrote a repeated command in a short form that the current client no longer records,.

[Projection](../fire_records_98858.py) · [Independent audit](../audit_fire_records_98858.py) · [Evidence](../observations/fire-record-evidence-98858.json) · [Projection receipt](../observations/fire-records-98858.json) · [Audit receipt](../observations/fire-records-audit-98858.json) · [Parent](CHECKPOINT_27470_98858.md)

## What a fire record is

When a player issued the same command again, build 41810 wrote no event 27. It wrote a manager record (event 103) with state 1 or 2 and a new sequence number. If the target had moved, a target update with the same number came directly before it. Current recordings contain a full order each time.

| Evidence | Measurement |
| --- | --- |
| Blizzard's published StarCraft II definitions name states 0, 1 and 2 | `e_fireDone`, `e_fireOnce`, `e_fireMany` ([protocol 51702](https://github.com/Blizzard/s2protocol/blob/45b18b873be0e1c7b5a1b72578f7cabdac0f0dbd/json/protocol51702.json)). The record layout equals the one in build 41810. |
| The sc2reader parser documents the same event | It describes a repeated call of the last command ([source](https://github.com/ggtracker/sc2reader/blob/upstream/sc2reader/events/game.py)). |
| The state repeats one bit of the last full order | State is 1 plus that order's hold bit in 602,673 of 602,674 records of 33 old recordings ([audit](COMMAND_DESCRIPTOR_HISTORY_98858.md)). The remaining record has no earlier order. |
| Old recordings avoid equal neighbours | Two consecutive full orders share a descriptor in 18 of 148,791 pairs. Once states 1 and 2 disappear, most pairs do. |
| Fire records do what the last order does | See the test below. |
| Current recordings contain no fire state | 80 recordings of 98858 hold 1,862,211 manager records, all state 0, and 2,338,054 full orders. |

The behaviour test uses 24 recordings of build 41810. It learns from full orders alone which abilities create a unit at their target on the same tick, then looks at the fire records.

| Records with a point target | Records | Created that ability's unit |
| --- | ---: | ---: |
| Full orders of the seven creating abilities | 1,148 | 795 (69%) |
| Fire records after one of these abilities | 830 | 641 (77%) |
| Fire records after any other command | 266,775 | 2 |

Without TEN the three rows are 729 of 1,057, 579 of 762 and 2 of 255,953. Both exceptions are late births: the same player had ordered that nest 7 and 10 ticks earlier at or beside the clicked cell.

## Conversion

The projection walks through the recording with one current command per player and stops at any record outside that grammar. TEN has none. All 15,469 keyed target updates sit directly before their fire record.

1. A fire record becomes one full order. Flags and ability come from the player's last recorded order, in the form that the parent already accepted for that player and descriptor. The sequence number and target come from the record itself. A target update and its fire record share one output row.
2. A later target update or release without a number belongs to the current command and receives its number. All 4,108 numbers that the parent had assigned agree.
3. An order stays out if its descriptor, unit target or selection was not converted, if its target was not recorded, or if no genuine 98858 recording contains the same flags, ability, command index and target kind. All 30 shapes in use occur in at least one recording.

| Recorded input | Recorded | With a destination | Missing |
| --- | ---: | ---: | ---: |
| Full orders | 4,558 | 3,892 | 666 |
| Fire records | 16,435 | 13,300 | 3,135 |
| Releases | 17,111 | 14,084 | 3,027 |
| Point updates | 32,908 | 30,941 | 1,967 |
| Unit updates | 10,851 | 6,737 | 4,114 |
| Everything else | 22,394 | 19,470 | 2,924 |

The converted stream has 75,203 rows because 13,221 pairs become one row each. Excluding the camera, 70,831 of 86,664 inputs have a destination (81.7%).

## What stays out

| Reason | Source rows |
| --- | ---: |
| Refers to a command that is itself missing, or is one of the 666 full orders | 7,034 |
| Unit target not translated | 2,990 |
| Not a command: sounds, dialogs, clicks, selections and others | 2,924 |
| Selection not converted, almost all of them Abathur's | 1,640 |
| No target update was recorded, so the exact target is unknown | 808 |
| Release of a command whose current order fires once, so nothing is held | 258 |
| Descriptor without an accepted current form | 178 |
| No sequence number | 1 |

## Limits

- **313 held commands are never released.** The old recorder stopped writing about a held command when another one replaced it, usually within two ticks. No release is invented.
- 45 orders reuse the number of a command that is still held. This is the [returning order](RETURNING_ORDERS_98858.md) pattern of the original recording.
- 17 new orders fall into periods in which the player's hero is alive in only one of the two builds' revival schedules. The parent already contained six.
- Unit tags assume the [allocation](CHECKPOINT_27470_98858.md) that the parent relies on. How the client consumes a command was read in the 98348 program only.
- The original 308 synchronization records are preserved and no target value is established. Nothing here shows that the converted orders reproduce the match, and native playback remains unverified.

## Independent checks

The audit starts from the output. It rebuilds the original records behind each of the 47,733 new rows and compares every field with the recording, which covers 60,954 source rows. It finds each record's command by searching backwards, follows every selection to its last reset and reads each command's life as text. It refuses 18 single changes, such as another number, target, sender or destination. Removing the additions restores the parent's 297,357 bytes. Two builds are identical.

This replaces the [conditional activation experiment](ACTIVATION_PAIRS_98858.md), which mapped 62,392 inputs without establishing what a fire record means. The 27,470-input package stays unchanged inside the new archive.

```text
python fire_record_evidence_98858.py TEN CHECKPOINT_27470_ZIP S2PROTOCOL_51702_JSON CONTROLS_JSON PUBLIC_FIXTURES RECORDINGS_98858_JSON RECORDINGS_ROOT
python fire_records_98858.py TEN CHECKPOINT_27470_ZIP --private-output NEW_ZIP
python audit_fire_records_98858.py TEN NEW_ZIP
python -m unittest test_fire_records_98858
```
