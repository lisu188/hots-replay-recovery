# Fourth talent choice at level four on build 98785

The Lost Vikings player in a public Garden of Terror replay reached level four and selected Mercenary Lord. The build, base build and data build are 98785. The replay advertises the same data root as the installed catalog. In that catalog `CHero LostVikings` uses `HeroLostVikingsController` and places `GenericTalentMercenaryLord` at flat index 7, tier 2, column 4. The replay's own lobby, player setup, hero spawn and level records tie the input to this player. [Heroes Lounge match sheet](https://heroeslounge.gg/match/view/27786) and [public replay](https://heroeslounge.gg/storage/app/uploads/public/6b0/896/3dc/6b08963dc5a67296566533.stormreplay)

| Recorded event | Zero-based ordinal | Game loop | Bytes |
|---|---:|---:|---:|
| Talent input, selector 7 | 25,116 | 2,725 | 7 |
| Named Mercenary Lord award | 1,188 | 2,726 | 104 |

Two independent game-event encoders reproduced the recorded input. The tracker encoder reproduced the complete next-loop award frame at its physical offset. The replay has 1,191,738 bytes and SHA-256 `b00e19355789b907882858a13b8fcf980f859088e5a07ed6f84c9ce0051def18`. [Verification receipt](../observations/fourth-column-98785.json)

The installed data root supplied 90 primary hero catalog files and 13 files named `herodata.xml`, including Garden of Terror overrides. Across those files, 91 distinct hero trees directly declared 1,941 talent cells. Every tree ordered its cells strictly by tier and column. The observed four-choice second tiers belong to Abathur, The Lost Vikings, Rexxar, Valeera and Zarya. Rexxar has three first-tier cells and four second-tier cells, placing the fourth choice at index 6. The Lost Vikings have four first-tier cells, placing their fourth second-tier choice at index 7. These observations support using stock ordering on the custom Greymane map. The original custom layout with an additional level-four cell at index 21 still lacks a native analogue in the checked trees. [Catalog member list](../observations/tier-column-paths-98785.json)

## Reproduce

Read the listed catalog members from the specified build with the repository's `read_casc_98785.ps1`. Its output directory contains `members.json` and `members.private`. Multiple output directories can be supplied if the list was split during extraction. The verifier checks the complete set of 103 names, lengths and SHA-256 values before reporting the result.

```text
python verify_fourth_column_98785.py MATCH-27786.StormReplay CASC_OUTPUT
```
