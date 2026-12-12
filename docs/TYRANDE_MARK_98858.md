# Tyrande's Hunter's Mark

[Generator](../tyrande_mark_98858.py) · [Receipt](../observations/tyrande-mark-98858.json) · [Role verifier](../tyrande_mark_controls_98858.py) · [Control measurements](../observations/tyrande-mark-controls-98858.json) · [Independent audit](../observations/audit-tyrande-mark-98858.json)

Of 17 physical Hunter's Mark attempts in TEN, **11** pass the caster, target and position checks beyond the [26,125-row parent](CHECKPOINT_26125_98858.md). Each keeps the user, loop, sequence, flags 256, command index zero, absent command data and original target XYZ. The ability link changes from 115 to 668. The target type is remapped, the generation field widens from 18 to 22 bits with the same tag components and the vector is absent.

## Ability identification

The pinned 41810 roster describes Hunter's Mark as an enemy trait and Light of Elune as an allied heal. The current Tyrande command card puts Hunter's Mark in the trait slot. Its target filter excludes allies. The heal and Elune's Chosen exclude enemies. The XML definitions occur at offsets 0, 1 and 6, matching the observed links 668, 669 and 674. The verifier checks the XML's size, SHA-256 and 98858 manifest entry and checks for a competing definition or card on the historical-layout map.

The audit independently finds one opposing-only primary hero ability after separating the [shared attack](COMMON_ATTACK_ORDERS_98858.md) at 31 or 26. It requires a selected living Tyrande controlled by the lobby player. It excludes the vehicle and commands with another command index, including index 4 on link 365. The role verifier also finds two uses of link 115 by Abathur players, one in each historical control. Both had selected an owned, living Tyrande generation. Neither counts as a primary Tyrande reference.

| Recording | Primary attempts | Opposing hero targets verified | At flags 256 |
|---|---:|---:|---:|
| TEN 41810 | 17 | 14 | 14 |
| 41810 `7efa1c33` | 23 | 20 | 20 |
| 41810 `d417680d` | 37 | 36 | 20 |
| 98858 `d7f881b8` | 17 | 13 | 0 |
| 98858 `ad75b0a3` | 62 | 55 | 0 |
| 98858 `9d03b55b` | 41 | 28 | 28 |

The single exact current mode reference contributes 28 hero targets. The 68 verified opposing attempts in the two other current recordings use different flag words. Every owner-checked primary target on the mark link is opposing. The corresponding historical heal link 351 and current heal link 674 have only allied targets in the checked cases. No conversion of the heal is implied.

## Target and sequence evidence

The issue must have one physical reference to its key across 27, 103, 104 and 105 for that user. The key must exceed every prior reference and be absent from the parent. Ordinal 61,753 skips one key. No input fills that gap. The latest caster selection must be present in the parent and agree on the selected generation. Actor and victim must have matching recorded and predicted lives outside the conflicting revival windows. The target must have flags 111, timer zero, an exact owner pair, a unique type and one consistent position across all recorded same-loop snapshots.

| Target | Current type | Orders | Current explicit type witnesses |
|---|---:|---:|---:|
| Anub'arak | 468 | 3 | 72 |
| Kael'thas | 632 | 3 | 34 |
| Brightwing | 470 | 2 | 92 |
| Greymane | 614 | 1 | 43 |
| Nova | 112 | 2 | 27 |

The audit counts target witnesses separately. The flags-256 Hunter's Mark sample contains none of these five target types. The combination of the verified mode with the target types is inferred. [Brightwing](BRIGHTWING_ALTITUDE_98858.md) requires exactly 4,096 above the X-first terrain interpolation. Other targets require exact ground height. The generator checks the [Nova reference](NOVA_SELECTION_98858.md) again.

Three attempts target Dragon Knights. Their vehicle ownership and upkeep require a separate mapping. Two more have conflicting same-loop positions, one on Nova and one on Brightwing. An Anub'arak snapshot lies 152 above ground. These six attempts are withheld. Cast success, simulated positions, synchronization and playback remain unverified.

## Reproduction

Use the historical roster, current catalog manifest, current Tyrande XML, historical maps, timer curve, click catalogs and revival intervals from the prior hero projections. The five role controls are the non-TEN rows above. The four additional type controls are `4dc5914f`, `d8e53192`, `61eb4dbe` and the Nova recording `95e82736`. Full replay lengths and SHA-256 digests are checked.

```text
python tyrande_mark_controls_98858.py ROSTER MANIFEST XML WELLS CONTROLS TEN OLD1 OLD2 CURRENT1 CURRENT2 CURRENT3
python tyrande_mark_98858.py TEN GATE WELLS CURVE CATALOGS observations INTERVALS NOVA NOVA_MAP CONTROLS INPUTS26125 FRESH
python audit_tyrande_mark_98858.py TEN WELLS CURVE INTERVALS INPUTS26125 FRESH REPORT OLD1 OLD2 CURRENT1 CURRENT2 CURRENT3 TYPE1 TYPE2 TYPE3 NOVA
python -m unittest test_tyrande_mark_98858
```

Two runs returned identical 374-byte streams, 181-byte ordinal ledgers and reports. The audit restored all 11 original frames and rejected nine corruptions. Wire SHA-256 is `1cc449feb0aedd8fcfb0ec7d4a3771c39fdd155b6e2aa321dd5d85787645f2ae`.
