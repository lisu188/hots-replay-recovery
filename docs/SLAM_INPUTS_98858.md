# Seismic Slam orders with complete unit snapshots

The two private streams reconstruct 32 of Sonya's 182 original Seismic Slam attempts for build 98858. They retain the source user, loop, sequence, command index, target flags, timer, owner IDs and three recorded coordinates. The command flags change from 2097408 to 1048832, the generation field grows from 18 to 22 bits, and each snapshot uses the independently observed target unit link. The target vector field is absent. The native Sonya control supplies 300 matching orders, including four against the enemy core and 149 against five enemy hero types.

| How the coordinates were established | Target | Orders |
|---|---|---:|
| Authored placement and terrain on the candidate well map | Level-two healing well | 3 |
| Authored placement and terrain on the candidate well map | Level-two town hall | 2 |
| Different TEN user reports all three coordinates at the same loop | Anub'arak | 2 |
| Original input with exact height on the candidate terrain | Anub'arak / Kael'thas / Greymane | 13 / 7 / 5 |

The seven rows with independently corroborated coordinates occupy 235 bytes. The other 25 occupy 834 bytes. Every row refers to a strictly live, enemy-owned target in the source history. The opening placement and historical respawn models supply the projected tags. Six authentic 98858 recordings validate the generic typed snapshot. Seven explicit orders target the level-two well with unit link 299, 387 target the level-two hall with link 324, and 241 target Anub'arak with link 468. These counts include explicit abilities outside Seismic Slam. Independent event-105 target updates identify the same links.

Slam's native filter excludes allied, dead, hidden, stasis and invulnerable targets among other exclusions. On the candidate map the well clears the invulnerability flag and removes both stock invulnerability behaviors. The source unit generation survives all three issues and its separate fort lasts longer. All five structure inputs reproduce the physical map's exact coordinates. For the other 27 orders the converter verifies primary hero ownership and life, the recorded XYZ and the matching target height at the recorded XY. Target visibility, actual hero motion, well health, successful casting, damage and complete simulated lifetimes remain open. No target synchronization record is derived here.

| First unresolved check | Source orders |
|---|---:|
| Original target generation or owner | 18 |
| No projected target instance, including mercenaries, minions and clones | 101 |
| Nova's current ordinary life model lacks a positive reference in the cohort | 3 |
| Recorded height lacks exact corroboration on the target terrain | 27 |
| Another user reports a conflicting position at the same loop | 1 |

The independent audit matches all 32 encoded orders to their original physical frames and all 32 old identities to the translated tags. It samples the actual candidate terrain, rereads the five fixed placements, checks the other users' coordinates for both moving-unit groups, and reproduces both streams. The two sets of ordinals are mutually disjoint and add 32 rows to the 20,843-input baseline.

## Reproduce

Use the six physical controls from the click projection. The Sonya control is the Infernal Shrines recording. The click projection also supplies the authenticated fourteen current catalogs and its physical-control receipt. Use the actual well map, original GateOrder package, historical Sonya roster, current Barbarian XML and historical respawn curve. Set the repository and Python dependencies on the import path and provide a fresh output directory.

```text
python slam_snapshots_98858.py CONTROL_1 ... CONTROL_6 --report slam-snapshots-98858.json
python slam_inputs_98858.py TEN_ORIGINAL INFERNAL_CONTROL HISTORICAL_ROSTER BARBARIAN_XML WELL_MAP GATE_MAP HISTORICAL_CURVE CLICK_CATALOGS slam-snapshots-98858.json click-controls-98858.json FRESH_OUTPUT --report slam-inputs-98858.json
python audit_slam_inputs_98858.py TEN_ORIGINAL WELL_MAP FRESH_OUTPUT PRIOR_20843_ORDINALS --report slam-inputs-audit-98858.json
```
