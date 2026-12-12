# Two implicit commands targeting standalone towers

TEN's orders at source ordinals 93,565 and 95,350 target living `TownCannonTowerL3Standalone` structures at loops 17,560 and 17,813. Their original sequences are 2,677 and 3,233. The original source frames and tracker agree with the historical map's coordinates, terrain sample and owners. The target records use unit link 297 in place of historical link 534, preserve the tag components using 22 low bits, and map flags 0x100108 to 0x80108. The 63-byte standalone stream has SHA-256 `1c3e7b5db9e8dab67ec4be784e7a2e6e890f32c5a1a19c42fc45ec131c6e8d95`. The two ordinals are disjoint from the 23,049-input parent. [Generator](../standalone_tower_98858.py) · [Measurements](../observations/standalone-tower-98858.json)

Two original 98858 captures have eight verified orders each. Cursed Hollow contributes six implicit orders and Volskaya Foundry five. Three distinct placements have matching physical birth, rank, living ownership, map object, XY and exact terrain height. In each recording every independently identified live target carrying link 297 has the same tower type. All sixteen command frames reproduce under the native codec. The controls identify the type and command shape. TEN supplies the actual placement, team and sequence. [Cursed Hollow 27900](https://heroeslounge.gg/match/view/27900) · [Volskaya Foundry 27850](https://heroeslounge.gg/match/view/27850)

A separate audit compares the complete source and target orders and checks that event 27's unit choice and event 105's target resolve to the same structure in both the named grammar (91) and the recovered native graph (145). The original has 78 live unit updates targeting this type. Thirty repeat the complete target of the first earlier reconstructed order and 25 repeat the second. The other 23 have no earlier reconstructed order at the same target. This identifies a field representation only. The sample provides no live native event 105 witness of this exact type and the branch emits zero complete updates. [Independent audit](../audit_standalone_tower_98858.py)

```text
python standalone_tower_98858.py TEN GATE WELL HISTORICAL_TIMERS CURRENT_CATALOGS PARENT_23049 CURSED CURSED_MAP VOLSKAYA VOLSKAYA_MAP --output FRESH_BRANCH --report REPORT
python audit_standalone_tower_98858.py TEN REPORT FRESH_BRANCH
```
