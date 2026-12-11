# TEN match statistics on build 98858

The target projection contains **227 sparse tracker records** on the original match timeline: 210 level notifications, 13 camp captures and four Dragon Knight activations. Its 15,594 bytes have SHA-256 `7ae1ce706520184f6d6b8e0862c43c221fed950fac38cbb8d2a9a16e6e9baf09`. The conversion assumes the original team levels and objective transfers occur at their recorded ticks. It leaves the continuous tracker prefix at loop 690. [Projection and native controls](../observations/match-objectives-98858.json)

The captured camp's clock uses the beacon transfer. The statistic is emitted one tick later. The Dragon's clock and notification use the pilot transfer tick. In both cases each tick after the gate opens contributes 256 fixed-point units. The verifier derives camp identity from the map's authored camp and the initial unit birth. It derives pilot team from the actual lobby and player setup. The level clock uses the first and last teammates as independent anchors and tests the resulting five notifications in source order. Two simultaneous team advances in one control exceed this ordering rule, so that recording contributes objective controls only. Seven current Dragon Shire recordings supplied 154 camp, 30 Dragon and 1,340 level frames with full physical byte comparisons. [Earlier timing model](CLOCKED_OBJECTIVE_STATS.md)

For the six destroyed forts and keeps in TEN, the target statistic adds the building type and game clock. Each dying unit traces to an initial hall of the same type, location and faction in the adapted map. All 45 current town statistics agree on these fields. The 14 historical participation entries are retained separately. The six target participation lists remain unresolved because the participants' positions in the target simulation at the death tick are unknown. [Town credit radius](TOWN_RADIUS_98858.md)

Three final-score columns are recoverable if the original level, globe and town history is preserved. `TeamLevel` uses each hero's final level. `RegenGlobes` uses the recorded recipient of each globe effect. `LessThan3TownStructuresLost` tests whether the opposing team destroyed at most two halls. These are 30 scalar values absent from the source scoreboard. The seven current recordings validate 210 cells and include 3,103 globe notifications. One recording with a spectator skips working-set slot 5 in its score columns. Player numbers 6–10 there use working-set slots 6–10. The full target scoreboard and its send time remain unresolved. [Score evidence](../observations/match-score-values-98858.json)

An independent source check rebuilt the 227 target frames, all six partial town records and the three score columns. It used the original objective statistics as an alternative to the beacon and pilot transitions. A one-tick camp timing error, reuse of a historical town list as a target list, and a changed score value were all rejected. [Independent result](../observations/match-stats-audit-98858.json)

Reproduce with the two pinned map packages, authenticated Galaxy extraction and seven native Dragon Shire replays listed in the receipt. Each generator requires a fresh output path.

```text
python match_objectives_98858.py ORIGINAL WELLS_MAP STOCK_MAP CURRENT_GALAXY OUTPUT_DIR DRAGON_REPLAYS...
python match_score_values_98858.py ORIGINAL WELLS_MAP STOCK_MAP CURRENT_GALAXY SCORE_JSON DRAGON_REPLAYS...
python audit_match_objectives_98858.py ORIGINAL OUTPUT_DIR SCORE_JSON
```
