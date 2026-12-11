# TEN talents on the 98858 independent-well map

The original records 70 selections. Rebuilding the source from named tracker awards reproduces its physical game-event bytes. The current stock extraction covers 103 XML files. Heroes.XmlData and an independent Python reader agree on all 177 effective talent cells for TEN's eight distinct heroes on the physical candidate map. Six native 98858 replays supplied 377 byte-checked pairs of game selections and next-loop tracker awards.

| Private projection | Choices | Game bytes | Conditional award bytes |
|---|---:|---:|---:|
| Current references only | 28 | 213 | 2,988 |
| With the older second-tier, fourth-column witness | 41 | 309 | 4,455 |

Five projected purchases match a current native reference by hero, selector, tier, column and talent. Other selections in the first projection combine a current physical tier/column witness with the effective map tree, source level, owner, prerequisites and original purchase. The award timing and eventual gameplay effects remain conditional.

No reference among the six current recordings exercises the fourth column of tier two. The 98785 Lost Vikings control physically records selector 7 and an award of Mercenary Lord one loop later. Its entire Viking XML matches 98858. On the candidate map the two Greymanes' Draught Overflow and Sonya's Mercenary Lord occupy the fourth column at flat index 6. These three direct purchases and ten later choices gated by their earlier purchases account for the difference between the two projections. With the older witness included, 19 source purchases lack a target talent, two moved tier, and eight are blocked by earlier unresolved purchases. [Earlier native fourth-column recording](https://heroeslounge.gg/match/view/27786)

The 98858 GameLib enumerates the effective `TalentTreeArray`, reads each zero-based entry's tier, column and talent, and stores the talent under its declared column. Its selection callback obtains the column from the engine's `TalentTreeGetSelectedHeroTalentTreeColumn` and uses it to write the award. The checked Galaxy code does not implement the conversion from the replay event's flat selector to the column returned by that native function. The 13 extra choices retain that explicit build-transfer condition. The standalone verifier checked every emitted source ordinal, owner, index, original fields, encoded game bytes and sparse award bytes. The 28-choice branch reproduced byte for byte in a second run.

## Reproduce

1. Extract the current 103 files with `read_casc_98785.ps1 -TargetBuild 98858` and the existing `observations/tier-column-paths-98785.json`. Use the 33-member extraction from CASC_LIFT_98858 for the TEN catalogs and GameLib.
2. Run `read_talent_paths_98785.ps1` on the independent-well map with its original build receipt, the prior TEN manifest, the current 33-member catalog directory and the pinned reader assemblies. The resulting tree report has 177 cells and resolved SHA-256 `e3649ded29efbcd3ae43a956cb5f6b003206835231184f473ddac3dbf0e446d7`.
3. Run `talent_inputs_98858.py SOURCE HISTORICAL_CATALOG WELL_MAP TEN_MANIFEST CURRENT_33 CURRENT_103 TREE_REPORT FRESH_OUTPUT CONTROL_1 ... CONTROL_6`. Use the five published Dragon Shire recordings and the Infernal Shrines recording from the Phoenix comparison. Add `--prior-column LOST_VIKINGS_98785` and a second fresh directory for the separately qualified 41-choice branch.
4. Run `verify_talent_branches_98858.py SOURCE OUTPUT_28 OUTPUT_41 observations/blast-talent-inputs-98785.json`. The three private outputs per branch contain game events, original ordinals and sparse tracker awards. Neither projection derives a target synchronization record.
