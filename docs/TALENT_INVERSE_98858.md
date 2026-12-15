# Predicting 98858 talent input indices from awards

The [72-recording audit](../observations/talent-inverse-stock-98858.json) recovers 4,726 input indices from the next-loop award names. These cover 1,064 distinct hero, selector, tier, column and talent combinations on 80 heroes. The original [29 recordings](TALENT_CONTROLS_29_98858.md) contribute 1,809 pairs on the standard trees. Another 28 in the [command inventory](../observations/single-prefix-controls-98858.json) contribute 1,758. Fifteen additional recordings contribute 958. The same files contain another 123 Chromie and 78 Varian choices previously excluded by the standard decoder.

For each recording, verify the whole file, all three 98858 build fields and the content root. Parse the 91 trees from the stock catalog, including Chromie's levels 1, 2, 5, 8, 11, 14 and 18 and Varian's explicit heroic-tier overrides at levels 4 and 10. Read input ordinals, loops and users into a separate list with the selector omitted. Resolve owner and hero from setup and spawns, then read the unique purchase name at that owner's following loop. Check the known prior level, preceding tier path, named prerequisites and the unique slot for that talent in the current tier. Only then compare each predicted ordinal in the tree to the recorded selector. Verify the physical selector with two encoders and independently reconstruct the corresponding tracker bytes at their original offsets.

The 72 files have distinct game members. The 15 additions include the [twelve December recordings](UNIT_CLOSURES_98858.md) plus a Rexxar from [27859](https://heroeslounge.gg/match/view/27859) and two Zarya games from [27843](https://heroeslounge.gg/match/view/27843) and [27894](https://heroeslounge.gg/match/view/27894). Those three players chose column two on reaching level four. Replays, participant information and individual chat and input histories are excluded from this report.

## What this tells us about TEN

The same nine of the 28 projected TEN purchases have an exact stock witness. There are 720 choices at tier two, and 109 choices in column four across other tiers. No 98858 control combines tier two and column four. Selector 6 occurs 24 times at tier two, column three and 238 times at tier three, column one. Its interpretation depends on the selected hero's tree.

The [98785 example](FOURTH_COLUMN_98785.md) remains the physical reference for tier two, column four. The [existing conditional calculation](../research/casc-98858/TALENT_INPUTS_98858.md) retains that dependency for ordinals 14,242, 14,854 and 14,911. This audit adds no TEN event, synchronization claim or native playback evidence.

## Reproduction

Use an extracted 98858 roster, the repository observations folder, the six-recording projection report and 72 raw recordings identified by the report. Recordings may be supplied in any order. The output must be a fresh path.

```text
python talent_inverse_98858.py ROSTER observations TALENT_INPUTS_JSON REPLAYS... --output NEW_REPORT
python -m unittest test_talent_inverse_98858
```
