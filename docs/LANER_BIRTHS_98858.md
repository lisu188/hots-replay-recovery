# Dragon Shire mercenaries after capture

The earlier team transfer on the camp beacon predicts a capture one loop later. In all 25 games in the [opening wave inventory](WAVE_READY_98858.md) it also predicts the loop and both owners of the captured mercenaries. The [measurement](../observations/laner-births-98858.json) compares multisets of loop, type, integer coordinates, control and upkeep. The predictor receives only the opening beacons, neutral giant lifetimes and their ownership or death records. It never reads captured-unit births, defeat helpers, their removals or capture statistics.

| Build | Games | Captures | Giants | Knights and mages | All six values match | Wrong with fixed positions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 41810 | 4 | 39 | 44 | 68 | 112 | 5 |
| 98348 | 15 | 260 | 264 | 512 | 776 | 110 |
| 98785 | 1 | 21 | 18 | 48 | 66 | 5 |
| 98858 | 5 | 95 | 92 | 196 | 288 | 27 |
| Total | 25 | 415 | 418 | 824 | 1,242 | 147 |

For TEN alone all 38 captured units also match the fixed positions. The other recordings distinguish the two rules.

* The 98858 MapMechanics library uses the authored defender positions for three melee knights and one ranged mage. The corresponding 16 camp slots agree across the legacy map, retail Dragon Shire and the attackable-wells map.
* The two giant defenders instead use the cowering path. GameLib's `libGame_gf_CreepDies` creates an orientation helper at the defeated unit's position when it is passable. Otherwise the script moves the unit to its authored position and uses that point. The observed integer defeat coordinates correctly predict the unordered positions of both captured giants.
* MapMechanics' `libMapM_gf_JungleSpawnMercMinions` draws a helper from a random group and removes it after creation. All 418 giant births have an immediately following same-loop removal of a distinct live helper at matching integer coordinates. The helper is an independent check after the prediction. The script also has a fallback to the camp captain point for an invalid helper.
* Neither integer equality nor the helper removal witnesses recover the random state, fractional coordinates, target birth order, slot or generation. No tracker tag or input is emitted by this measurement.

```text
python merc_laner_births_98858.py PATHS observations/wave-ready-98858.json LEGACY STOCK WELLS MAPMECHANICS OUTPUT
python -m unittest test_merc_laner_births_98858
```

PATHS maps the replay digests to local files. Keep the two current libraries together as `mapmechanicslib.galaxy` and `gamelib.galaxy`. The reader verifies both libraries, three maps, recording hashes, build headers and map handles. The five 98858 cases additionally require the live root used by this checkpoint.
