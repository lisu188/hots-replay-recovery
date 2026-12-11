# Targeted unit clicks in TEN on build 98858

The original match contains 2,756 event-39 clicks. Of 1,702 earlier source-bound candidates, 1,494 have a matching current catalog unit, positive native clicks during that unit type's lifetime, and the applicable map or hero-life witness. Their standalone stream is 10,529 bytes with SHA-256 `24b7611fa725dba2ea66e3416b25dc4f88ed49e2cc37f7d836d3a611f377afb1`. The private ledger records source ordinal, loop and event type in original order. [Projection counts](../observations/target-clicks-98858.json)

The converter derives the target tag from the projected TEN opening, checks source lifetime and ownership, and checks each ordinary hero's player-death history against the historical respawn curve. The candidate map and GateOrder predict the same 172 placements. Objects, Regions, MapInfo and four opening/respawn routines match. The local UnitData changes only TownMoonwellL2 and L3, explicitly clearing invulnerability and removing the two invulnerability behavior entries. Two admitted clicks refer to level-two wells. Thirteen refer to the first Dragon Knight, with the original pilot, ownership transition and retirement constrained by the objective model. Reproducing original lifetimes, allocations and Dragon Knight activations on the custom map remains conditional. [Projection counts](../observations/target-clicks-98858.json)

Six physical build-98858 recordings supply 9,030 clicks, totaling 63,210 frame bytes at their recorded deltas. Only a 22-bit generation field maps all their packed click tags to tracked units. On all five Dragon Shire recordings the independent startup calculation predicts 170 of 170 stock-map placement births in order. All five have a witnessed Dragon Knight activation. Three of the six recordings reproduce all ten ordinary hero starts. The cohort verifies complete ordinary hero life histories for Anub'arak, Sonya, Brightwing, Greymane and Kael'thas. These five types account for 1,236 accepted TEN clicks. [Physical controls](../observations/click-controls-98858.json)

The first release withholds the 208 candidates targeting Nova (50), Tyrande (70), TownCannonTowerL2Standalone (49), TownGateL3BRULTRVisionBlocked (8), TownGateL3VerticalRightVisionBlocked (19), TownWallRadial18L3 (1) and TownWallRadial4L2 (11). Independent named and native-derived encoders reproduced the accepted stream. Removing these ordinals from any merged projection should recover its prior contents. [Projection counts](../observations/target-clicks-98858.json)

Read the fourteen catalog members from the current CASC root with the repository's offline extractor and the published path list. Use the same six replay controls as the opening-input projection. The stock Dragon Shire package has SHA-256 `f557190f8aaab160789272ce086b8b69d6a8037b152de150332603dae3dc098f`. Supply a fresh private output directory.

```text
read_casc_98785.ps1 -TargetBuild 98858 -Installed HOTS_DIR -CascLib DLL -PathsJson click-catalog-paths-98858.json -OutputDirectory CATALOGS
python click_controls_98858.py CATALOGS STOCK_DRAGON REF1 REF2 REF3 REF4 REF5 REF6 --report click-controls-98858.json
python target_clicks_98858.py TEN_ORIGINAL GATE_MAP WELLS_MAP HISTORICAL_TIMERS CATALOGS click-controls-98858.json PRIVATE_DIR --report target-clicks-98858.json
```
