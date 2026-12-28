# Dragon Shire target links for defenders and soldiers

Five independently indexed recordings of build 98858 contain 11,119 labelled ordinary snapshots for these ten types. The [control reader](../mobile_target_controls_98858.py) checks whole replay identity, map, root, game stream and decompressed index. It resolves a live unit at its exact index and generation using the tracker before reading the type link. Control and upkeep owners must agree. Each admitted snapshot has target flags 111, timer zero and a byte-exact physical frame. A second reader checks the bit layout of each type-105 update. The inverse link test includes other identified types in the same games. [Measurements by recording and command](../observations/mobile-target-controls-98858.json)

| Unit type | Link | Matching terrain | Of which updates |
| --- | ---: | ---: | ---: |
| MercDefenderMeleeKnight | 290 | 1,623 | 45 |
| MercDefenderRangedMage | 291 | 442 | 4 |
| MercDefenderSiegeGiant | 315 | 1,187 | 13 |
| MercLanerMeleeKnight | 318 | 648 | 31 |
| MercLanerRangedMage | 292 | 331 | 12 |
| MercLanerSiegeGiant | 314 | 526 | 21 |
| WizardMinion | 200 | 979 | 42 |
| FootmanMinion | 201 | 2,032 | 119 |
| RangedMinion | 335 | 2,781 | 137 |
| CatapultMinion | 159 | 411 | 4 |

All ten types have a matching sample in every game. Of the 10,960 matching samples, 5,419 have no interpolation remainder and 5,541 use the two-step [X then Y rule](FRACTIONAL_SLAM_98858.md) on the stock terrain. The reader excludes 108 samples with unverified height sign and 51 different elevations. Twenty of the differing elevations belong to defenders. The stored XYZ must be checked for each proposed source target.

These links describe types. They give no evidence for a particular target-side slot or recycle value. [First-wave reuse](WAVE_READY_98858.md) already shows why the latter requires separate work. The controls supply no donor position, player, command key or synchronization value.

```text
python mobile_target_controls_98858.py ALL76 observations/single-prefix-controls-98858.json FRAMES STOCK_DRAGON OUTPUT_JSON
python -m unittest test_mobile_target_controls_98858
```

Use the earlier [indexed controls](ORDINARY_COMMAND_CENSUS_98858.md) and the 2,228,175-byte stock map whose content hash starts with f557190f. The current-build inventory selects all five Dragon Shire games.
