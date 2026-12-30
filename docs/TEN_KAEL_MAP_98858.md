# TEN's two Kael'thas players at 98858

[41810 trace](../observations/ten-kael-trace-98858.json) · [Data comparison](../observations/ten-kael-data-98858.json) · [Private map receipt](../observations/ten-kael-map-98858.json) · [Second reader](../observations/ten-kael-reader-98858.json) · [Audit](../observations/audit-ten-kael-map-98858.json) · [Resources](../observations/ten-kael-resources-98858.json)

This separate derivative of the [locust map](TEN_LOCUST_MAP_98858.md) preserves the [Living Bomb cost intervention](TEN_BOMB_MAP_98858.md). It targets just this match. The [trace](../ten_kael_trace_98858.py) ties both players to all 14 original purchases, awards and selection indices. Player 4 chose Gravity Crush, Pyroblast and Arcane Power. Player 7 chose Burned Flesh, Phoenix and Master of Flames. Both chose Nether Wind, Fission Bomb and Sun King's Fury. The slot changes restore indices 7, 15 and 20 to Gravity Crush, Sun King's Fury and Arcane Power.

## Evidence

Build [1.17.0.41810](https://github.com/heroespatchnotes/heroes-patch-data/blob/master/patchversions.json) uses the [March 29, 2016 talent table](https://news.blizzard.com/en-us/article/20063493/heroes-of-the-storm-patch-notes-march-29-2016). Select the roster by build. The [April 12 balance update](https://news.blizzard.com/en-us/article/20090404/heroes-of-the-storm-balance-update-notes-april-12-2016) explicitly gives the earlier values for health, Flamestrike, Living Bomb, Gravity Lapse, Nether Wind and Gravity Crush. The [April 27 adjustment](https://news.blizzard.com/en-us/article/20102776/heroes-of-the-storm-balance-update-notes-april-27-2016) identifies 190 as bonus damage for Sun King's Fury. The [August rework](https://news.blizzard.com/en-us/article/20212896/heroes-of-the-storm-patch-notes-august-9-2016) explains why simply restoring the tier would select a different effect.

The [catalog comparison](../ten_kael_data_98858.py) checks the pinned [historic roster](https://github.com/nydus/heroesjson/blob/bd1723601cc1a7c05e9417bf76b7fe10297e7ba8/heroes.json), current XML and the current tooltip expression. Both direct and spread bombs apply one initial damage effect and two one-second ticks. The old roster displays an aggregate growth rate on its three-second total. The April 12 notes give 4% per level and the three corresponding current damage effects each scale at 4%. With three equal hits the earlier 228 becomes 76 per hit. The historical ten-second cooldown is unchanged in the underlying ability.

| Field or route | Current value | Candidate |
| --- | ---: | ---: |
| Health and regeneration | 1595 and 3.3164 | 1465 and 3.0507 |
| Gravity Lapse mana, cooldown, Nether Wind refund | 90, 12, 80 | 85, 13, 85 |
| Flamestrike normal and empowered | 345 and 345 | 213 and 320.4 |
| Living Bomb initial and two ticks | 3 × 42 | 3 × 76 |
| Explosion | 215 | 114 |
| Phoenix launch, weapon and splash | 84, 84, 42 | 78, 78, 39 |
| Pyroblast direct and splash | 810, 405 | unchanged |
| Fission Bomb radius change | +20% on six searches | unchanged |
| Sun King's Fury | +35% on spread bombs | 190 extra on a qualifying basic attack, 4% per level |
| Gravity Crush | absent | +25% against a marked target for four seconds |

The [builder](../build_ten_kael_map_98858.py) adds seven named catalog entries. One reuses the recorded talent identifier and six are local reconstruction identifiers. No new unit or ability number is assigned. The active Arcane Power item retains its existing ability link.

* Gravity Crush uses the existing Gravity Lapse talent impact set. Its four-second mark requires ownership of the talent. A target validator checks the mark's origin player against the current caster. Nine damage effects consult it. Burned Flesh and Phoenix belong to the other player in TEN.
* The three spread damage modifiers are removed. A separate post-impact effect requires both the talent and the current caster's direct or spread bomb. The two added damage entries use the current spell model and scaling flags. This follows the Kael'thas spell bonus pattern. Historical damage classification, effect ordering, cross-caster interactions, exact rounding and activation on fatal hits remain unverified. The earlier base range, all modern passive effects, visual feedback and text have not been reconstructed. Gravity Crush uses the existing Gravity Lapse face.
* The Arcane Power item appears at loop 15,549 on the award tick. Its three explicit commands and one state-2 repetition lead to four recorder commands. Intervals are 2, 1,533 and 968 loops. The first interval is shorter than the 960-loop cooldown. No activation count is inferred. The current item still gives 400 mana and 15% spell power for ten seconds. Ability 49 remains a [catalog-order inference](ABILITY_ORDERS_98858.md). The trace verifies 18 source input frames, 19 tracker frames and four projected recorder frames.

## Checks and boundaries

Two runs with StormLib produced the same 2,257,915 bytes, SHA-256 `ec016457d56343fbb7c760c6a2e7de21a8a92b48c3b03a7d7b5c672f127f1f01`. The [audit](../audit_ten_kael_map_98858.py) checks all 73 MPQ members, 177 tree entries, 37 loaded records and 26 intentionally corrupted cases. The earlier attempt with an indexed Cost object left the retail mana and cooldown in force in Heroes.XmlData. This candidate uses one unindexed Cost. The resulting reader values are 85 and 13. The earlier map is excluded.

Resource binding checks 35 change probes. The unknown mod field remains a 32-bit hole. The source and derived maps, original recordings, extracted XML and intermediate setup fragments remain local. The catalog comparison does not verify simulation, synchronization or native playback.

## Reproduction

Use the [previous map](TEN_LOCUST_MAP_98858.md) as PARENT, the [51-choice recorder](TEN_LOCUST_TALENTS_98858.md) as RECORDER51 and the same roster, XML ZIP, English strings, reader libraries and WELLS resources. Use fresh private outputs. PRIVATE_FIELDS contains extracted XML.

```text
python ten_kael_trace_98858.py TEN ROSTER RECORDER51 > TRACE
python ten_kael_data_98858.py ROSTER XML_ZIP STRINGS > DATA
python3 build_ten_kael_map_98858.py PARENT ROSTER XML_ZIP STRINGS DATA TRACE NEW_MAP STORMLIB > REPORT
pwsh -File read_talent_paths_98785.ps1 -Map NEW_MAP -MapReceipt REPORT -Manifest MANIFEST -CatalogDirectory MEMBERS -LibraryDirectory LIB -MpqToolDll MPQ -CascLibDll CASC > AFTER
pwsh -File read_ten_fields_98858.ps1 -Map NEW_MAP -MapReceipt REPORT -Manifest MANIFEST -CatalogDirectory MEMBERS -LibraryDirectory LIB -MpqToolDll MPQ -CascLibDll CASC -Request observations/ten-kael-fields-98858.json > PRIVATE_FIELDS
python audit_ten_kael_map_98858.py PARENT NEW_MAP REPORT MANIFEST SELECTED observations/ten-locust-reader-98858.json AFTER PRIVATE_FIELDS
python ten_bomb_resources_98858.py WELLS NEW_MAP WELLS_RESOURCES NEW_RESOURCES --variant kael
python -B -m unittest test_ten_kael_map_98858 test_ten_locust_map_98858 test_ten_bomb_resources_98858 test_ten_bomb_map_98858
```
