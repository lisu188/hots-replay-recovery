# Holo Decoy as a unit target in TEN

The 98858 [catalog and recording check](../nova_decoy_controls_98858.py) binds 31 historical operands on two cloaked decoys to the modern unit type. The [projection](../nova_decoy_inputs_98858.py) adds 16 orders covering 56 source records. No player, unit tag or position comes from a control match.

[Reference evidence](../observations/nova-decoy-controls-98858.json) · [Input projection](../observations/nova-decoy-inputs-98858.json) · [Recorder form](../observations/recorder-decoys-98858.json) · [Independent check](../observations/audit-nova-decoys-98858.json)

## Identity

The [earlier order table](UNIT_ORDERS_98858.md) could translate NovaHoloClone (89), but had no number for NovaHoloCloneCloaked (207). The 98858 definition of NovaHoloDecoy runs NovaHoloDecoyInitialSet, which creates NovaHoloClone at the target point. The unit starts with NovaPermanentCloak. HoloCloneSpawnSet separately applies the timed life and removes cloak if SourceIsNotCloaked passes. The source filter excludes cloaked units. Thus linking a decoy to 743 does not require guessing when the game would display it.

The [map variant](TEN_BOMB_MAP_98858.md) preserves this spawn path. Its Covert Ops modification changes a periodic effect of cloak. The Remote Delivery changes concern range, the targeting graphic and sight. The five-second base duration alone cannot establish the actual lifetime. Holo Stability can change duration. The [Blizzard description of Ghost Protocol](https://news.blizzard.com/en-us/article/21273594/a-new-look-for-stealth-in-heroes-of-the-storm) also explains why counting every birth as a Holo Decoy order would be wrong. Both abilities call the same initial set in these data.

We paired records only on the same player's exact game loop and the two integer tile coordinates. A second explicit ability on that loop, multiple matches in either direction or a changed selection disqualifies the comparison. The target had to be live strictly between its recorded birth and death with both owners matching, flags 111, timer zero and no reused slot. We further restricted the direct comparison to lifetimes of 81 loops as measured on TEN's targets.

| Recording | Decoy orders | All decoy births | Exact matches | Targeted matches lasting 81 loops | Orders / updates on those matches |
| --- | ---: | ---: | ---: | ---: | ---: |
| TEN | 15 | 15 | 13 | 3 | 6 / 26 |
| 98858 A | 39 | 40 | 28 | 4 | 7 / 1 |
| 98858 B | 39 | 37 | 23 | 7 | 14 / 2 |

All 24 current operands in that last comparison use 743. All 78 live references in the broader sample agree. One reference at death was excluded. The three historical targets are one plain and two cloaked decoys. The plain target already had the same current number. The new groups come from the summons at loops 14,566 and 16,234. Both original casts are already present with link 244 translated to 521, with unchanged sequence, player, time and position. Only those two targeted generations gain new rows.

## What changes

The sparse stream gains five full orders, eleven pairs expanded into orders, fifteen unit updates, two point updates and twelve releases. The [separate reader](../audit_nova_decoys_98858.py) checks every field, including the two parts of each unit tag, XYZ and the number attached to each follower. The other 86,478 rows reconstruct all 1,277,300 prior bytes. The recorder writes 30 extra physical records. Fifteen repeated targets need no new record. Eleven pairs share their destination.

The orders comprise twelve ordinary commands, two with current link 261 and two Living Bomb attempts. The latter raise [the count](TEN_BOMB_MAP_98858.md) from 885 to **887 of 897**. The ten remaining attempts concern the first wave. This measures attempts only.

The recorder audit checks 80,853 physical records with two codecs and compares 20,829 commands. Of 104,257 input records, 95,856 have a destination, 6,067 repeat a target and 258 have no target object. The remaining 2,076 include 383 order or click records and 1,693 other events. The first gap remains at ordinal 33, loop 68.

Both private outputs were rebuilt byte for byte. The 14,710,694-byte projection has SHA-256 `d80a684c5f2dfa09397d3864714a17566cdc9c5962680d832a0e92408f858820`. The 15,508,552-byte recorder form has SHA-256 `992906a4f388523746f4f68d24b966280dbb021f6a9344f4f3e33974696a2c97`.

The modern identity is conditional on the corresponding generation being created. We have no simulation proof of slot allocation, visibility, decoy behavior, actual damage, any of the 308 target sync values or playback. The original, earlier projections and map files stay unchanged.

## Reproduction

Use the whole recordings pinned in the reference evidence, the unmodified NovaData and ValidatorData XML from 98858, the two-write TEN map, the 101866 sparse ZIP, and the same life intervals as the [ability projection](ABILITY_ORDERS_98858.md). Write JSON as UTF-8 with LF. Supply fresh output paths.

```text
python nova_decoy_controls_98858.py TEN A B NOVA VALIDATORS MAP observations > observations/nova-decoy-controls-98858.json
python nova_decoy_inputs_98858.py TEN ZIP_101866 INTERVALS observations ZIP_101922
python recorder_form_98858.py TEN ZIP_101922 --private-output RECORDER_101922
python audit_nova_decoys_98858.py TEN ZIP_101866 ZIP_101922 RECORDER_101922 observations
python -m unittest test_nova_decoys_98858 test_recorder_form_98858
```
