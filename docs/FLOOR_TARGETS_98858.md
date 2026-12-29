# Orders and detached targets at the terrain floor

This extension to the [27,470-input parent](CHECKPOINT_27470_98858.md) uses the [bounded height model](TERRAIN_FLOOR_98858.md) only where it predicts a different Z from the earlier interpolation. The converter keeps the recorded XYZ, time, sender, unit index and recycle counter. Only the tag layout, type links, command representation and ability links change.

[Orders](../observations/floor-targets-98858.json) · [Detached fields](../observations/floor-fields-98858.json) · [Independent check](../observations/floor-audit-98858.json)

| Target | Orders | Detached fields |
| --- | ---: | ---: |
| Footman | 21 | 185 |
| Ranged minion | 27 | 200 |
| Wizard | 20 | 106 |
| Kael'thas | 24 | 110 |
| Greymane | 18 | 72 |
| Anub'arak | 10 | 74 |
| Sonya | 3 | 31 |
| Tyrande | 0 | 26 |
| Brightwing | 2 | 7 |
| Total | 125 | 811 |

## Checks on the original match

The [projection](../floor_targets_98858.py) retains the earlier constraints on wave placement, the first wave, hero lifetime and revival, both target owners, type identity and agreement across snapshots in the same loop. It rechecks the explanation for the earlier exclusion before admitting a detached field. Removing 491 height discrepancies leaves one in the lane group. Removing 320 primary targets leaves 275 combined type, owner or height exclusions.

Each issuer has a previously projected single-hero selection and an unambiguous earlier mapping for the recorded ability and flags. The 54 implicit attempts all map to 524552. For the 42 explicit soldier attempts there is a direct current example of the hero, ability, flags and target class. For the 29 explicit primary attempts an earlier order in the parent has the same actor, target type, side, self-target status and mapping. An accepted historical attempt says nothing about whether the spell succeeds in a modern simulation.

One pair of implicit orders has identical payloads apart from time. Three other orders that reuse keys stay out. Two clicks on the same Kael'thas generation, two loops apart, illustrate why both the command and its target point must agree before the converter admits a repeat. The two XY positions differ. A regression test covers this distinction.

The [audit](../audit_floor_targets_98858.py) derives elevation separately by signed differences and shifts, reconstructs the event payloads and recomputes every exclusion. It restores all 7,498 earlier fields and refuses 22 order or ordinal changes and 23 field or index changes. The two runs match on all six output files. The ordered command stream has 3,997 bytes. The field stream contains 8,309 entries of 154 bits each, individually padded to 20 bytes. Only 27 have a complete event in this parent. The 811 new fields include 435 with no sequence and 376 with an explicit one. Their enclosing updates are handled separately.

## Reproduction

```text
python floor_targets_98858.py TEN LEGACY STOCK GATE WELLS MECHANICS CURVE CATALOGS observations INTERVALS PATHS FRAMED INPUTS27470 FIELDS7498 FRESH
python audit_floor_targets_98858.py TEN WELLS CURVE INTERVALS observations INPUTS27470 FIELDS7498 FRESH
python -m unittest test_floor_targets_98858 test_terrain_floor_98858 test_lane_targets_98858 test_defender_targets_98858
```

Use the earlier [lane inputs](LANE_TARGETS_98858.md) and the same 17-recording framed control inventory used for primary targets. Recompute the floor receipt first. The controls qualify the height calculation, command forms and target identities independently. Target-side movement and allocation remain unverified.
