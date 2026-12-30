# TEN's Abathur locusts at 98858

The [map derivative](../build_ten_locust_map_98858.py) changes five existing catalogs on a separate copy of the [two-hero variant](TEN_HERO_MAP_98858.md). It is tied to TEN's choices, including Bombard Strain and the absence of Assault Strain and Survival Instincts. The older match's health, damage, exact positions, combat outcomes and synchronization remain unresolved.

[Historical evidence](../observations/ten-locust-trace-98858.json) · [Retail comparison](../observations/ten-locust-data-98858.json) · [Map](../observations/ten-locust-map-98858.json) · [Reader](../observations/ten-locust-reader-98858.json) · [Audit](../observations/audit-ten-locust-map-98858.json) · [Resource fields](../observations/ten-locust-resources-98858.json)

## Recorded time versus cooldown

In the [41810 roster](https://github.com/nydus/heroesjson/blob/bd1723601cc1a7c05e9417bf76b7fe10297e7ba8/heroes.json), Locust Brood was the third option at level 16. The [July 2026 patch](https://news.blizzard.com/en-us/article/24291432/heroes-of-the-storm-live-patch-notes-july-20-2026) moved it to level 1, increased its cooldown from 45 to 75 seconds and moved Survival Instincts in the opposite direction. Both old and new names for the active talent resolve to the same button title. The 98858 catalog still has a three-spawn persistent and a separate nest ability with a 45-second cooldown.

The [trace](../ten_locust_trace_98858.py) identifies each of the two historical active items by the original owner, purchase award, birth on the award loop, and full item tag. Nine original item orders lead to ability 197 in the [existing translation](ABILITY_ORDERS_98858.md). Four nest orders lead to ability 206. One targeted evolution leads to ability 196. All fourteen target records have independent wire checks. The two active-item numbers remain inferred from catalog order and older physical references.

* All nine brood orders have a corresponding three-unit group 5 to 24 loops later. All eight order intervals permit the old 720-loop cooldown. Six are shorter than the current 1,200 loops. This is a timing constraint. The order and group alone cannot establish cause, travel time or random offsets.
* Each nest appears in the ordered cell on its order loop. The four nests have 4, 4, 4 and 1 subsequent single spawns in those cells. The first is 17 loops later, the others every 240 loops. Two replaced nests disappear one loop after their successor's arrival. The third disappears before the fourth is placed. Core destruction at 19,521 precedes the next expected spawn at 19,629. Later scoreboard records do not extend the spawning window.
* The 114 actual locusts comprise 34 normal and 80 bombard units. Of these, 49 disappear at age 400 loops, 59 have an earlier external killer, one becomes a Monstrosity and five are still within the 25-second window at core destruction. The 290-loop removal of the transformed unit has the same owner credit as the 400-loop removals. All six evolution orders target a specific generation. Each new Monstrosity appears at the source's final cell on the issue loop. The former target disappears on the following loop.

## Change accounting

1. Keep all 24 Abathur identifiers and every tree coordinate. Move Locust Brood to index 18, tier 6, column 3 and Volatile Mutation to index 19, tier 6, column 4. These reproduce the two historical level-16 columns. Move unselected Survival Instincts to the vacated index 3, tier 1, column 4 to preserve the earlier TEN choice at index 1. This last location is a layout decision and differs from its 41810 column. Locust Nest stays at index 23.
2. Restore 45 seconds for Locust Brood. Retain the current targeting, delay and offset generator. Leave the automatic 15-second cooldown and nest ability in place.
3. Set LocustTimedLife to 25 seconds. The stock parent defines the expiration effect. The core catalog defines the timeout and kill flags of TimedLifeFate. Set the parent unit and the bombard unit's negative regeneration rates to zero. The normal unit inherits its rate. Restore the earlier absence of weapon leech on normal and bombard damage and of the 20% death-response heal. The map retains the current base health 225, damage 36, damage modifiers and level scaling. No evidence here establishes the older numerical combat results. This variant does not cover an Assault Strain selection.

The 2,251,375-byte archive has SHA-256 `7550db3c8c88bf27a997228b561f3fdabe082c4889318f3d90186497793f25d0`. Two independent builds produced identical files and receipts. The MPQ comparison checks all 73 members. A second reader agrees on 177 cells across eight heroes. The [field audit](../audit_ten_locust_map_98858.py) tests 16 loaded entries and rejects 11 single-field changes. The reader does not flatten normal unit inheritance. The parent relationship and expiration path come from the separate stock XML inspection. Neither the timing nor stat arithmetic has been verified in the client.

## Offline reproduction

Use the same 98858 extraction, 41810 roster, XML ZIP, English strings, StormLib and reader dependencies described for the [parent map](TEN_HERO_MAP_98858.md). RECORDER49 is the archive produced by the [49-purchase stage](TEN_HERO_TALENTS_98858.md). Keep local XML readbacks and game data private. Use fresh destinations and UTF-8 output.

```text
python ten_locust_data_98858.py ROSTER XML_ZIP STRINGS > DATA
python ten_locust_trace_98858.py TEN RECORDER49 > TRACE
python3 build_ten_locust_map_98858.py PARENT ROSTER XML_ZIP STRINGS DATA TRACE NEW_MAP STORMLIB > REPORT
pwsh -File read_talent_paths_98785.ps1 -Map NEW_MAP -MapReceipt REPORT -Manifest MANIFEST -CatalogDirectory MEMBERS -LibraryDirectory LIB -MpqToolDll MPQ -CascLibDll CASC > AFTER
pwsh -File read_ten_fields_98858.ps1 -Map NEW_MAP -MapReceipt REPORT -Manifest MANIFEST -CatalogDirectory MEMBERS -LibraryDirectory LIB -MpqToolDll MPQ -CascLibDll CASC -Request observations/ten-locust-fields-98858.json > PRIVATE_FIELDS
python audit_ten_locust_map_98858.py PARENT NEW_MAP REPORT MANIFEST SELECTED observations/ten-hero-reader-98858.json AFTER PRIVATE_FIELDS
python ten_bomb_resources_98858.py WELLS NEW_MAP WELLS_RESOURCES NEW_RESOURCES --locust-map
python -m unittest test_ten_locust_map_98858 test_ten_hero_map_98858 test_ten_bomb_resources_98858
```

The resource binding changes only the final map reference. All three map variants pass the two-writer comparison on 35 probes each. The 32-bit mod word and all 308 target sync values are still unknown. No private map or replay is published.
