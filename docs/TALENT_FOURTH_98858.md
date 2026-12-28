# TEN fourth-column purchases in 98858

[80-match census](../observations/talent-fourth-98858.json) · [13 extra selectors](../observations/talent-extension-98858.json) · [Independent 70-choice comparison](../observations/audit-talent-extension-98858.json)

The 98858 map projection now covers **41 of 70 historical purchases**. The first game in [Heroes Lounge series 27911](https://heroeslounge.gg/match/view/27911) supplies the previously missing level-four, fourth-column choice. The three direct matches unlock ten later purchases. The older 98785 recording is no longer an input to this branch.

## Why the index changes

The Lost Vikings in the public match have Mercenary Lord at flat index 7, tier 2, column 4. Each of the 70 physical selections in that recording was inferred from the next-loop award, owner, level, earlier choices and stock tree. The inferred selectors reproduce the actual frames. Reading the actual selectors in the other direction also gives the recorded awards.

The [previous 72 controls](TALENT_INVERSE_98858.md) cover 4,726 choices. Eight additional matches provide 541 with no exclusions and one observation of the missing cell. The 80 recordings contain no observation at tier 2, column 4, **index 6**. In the TEN map trees, both Greymanes have Draught Overflow there and Sonya has Mercenary Lord there. The raw indices for the three historical commands are 7. The [first-store model](TALENT_SELECTOR_GATE_98858.md) uses the resolved map array. The resulting index 6 is inferred for TEN. This does not establish a native execution of that exact combination.

| Ordinals in the original game member | Count | Consequence |
| --- | ---: | --- |
| 14242, 14854, 14911 | 3 | Resolve the previously missing coordinate |
| 23337, 25042, 36302, 40657, 50040, 56884, 65374, 67378, 84184, 85547 | 10 | Meet the preceding tier requirement for those owners |
| All other selections | 57 | Preserve 28 projected choices, 19 missing talents, two moved tiers and eight later choices behind gaps |

The [forward comparison](../audit_talent_extension_98858.py) uses the original six physical references plus the Vikings game, covering 447 pairs. Five of the 41 purchases have an exact hero, index, tier, column and name match in that seven-game subset. The broader census tests coordinate coverage. The forward check independently derives the same 309 game bytes, 680 ordinal bytes and 4,455 award bytes as the gate calculation. The extension alone spans 103 game bytes and 226 ledger bytes. It retains all loops, owners and source order. The combined files also match the earlier [conditional bridge](../research/casc-98858/TALENT_INPUTS_98858.md) byte for byte.

## Reproduction

The eight additions are games one and two of [27911](https://heroeslounge.gg/match/view/27911) and [27952](https://heroeslounge.gg/match/view/27952), game one of [27908](https://heroeslounge.gg/match/view/27908) and [27946](https://heroeslounge.gg/match/view/27946), game three of [27933](https://heroeslounge.gg/match/view/27933) and game two of [27939](https://heroeslounge.gg/match/view/27939). The control report and generator pin the complete recordings and game members. Use the same catalogs, tree reader evidence, map, 28-selection directory and six earlier recordings as the initial TEN projection. BASE_REPORT is `research/casc-98858/talent-inputs-98858.json`. The output directory has a combined stream and a disjoint `extension` subdirectory.

```text
python talent_fourth_98858.py ROSTER103 observations/talent-inverse-stock-98858.json CONTROLS EIGHT_FILES...
python talent_extension_98858.py TEN HISTORICAL WELLS MANIFEST CURRENT33 READER BASE_REPORT ORIGINAL28 CONTROLS FRESH
python audit_talent_extension_98858.py TEN HISTORICAL WELLS MANIFEST CURRENT33 ROSTER103 READER ORIGINAL28 FRESH AUDIT VIKINGS SIX_FILES...
python -m unittest test_talent_extension_98858 test_talent_inverse_98858 test_check_talent_selector_path_98858 test_talent_selector_gate_98858
```

All purchases assume the original levels, player ownership, enabled tiers and following-loop award timing. The gate's code reference is 98348. The 98858 files establish data and observed selections. Current simulation, award timing for the converted match, synchronization and playback remain unverified.
