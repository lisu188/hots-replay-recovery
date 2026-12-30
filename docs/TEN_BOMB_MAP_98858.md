# Living Bomb costs on the TEN map

The [map builder](../build_ten_bomb_map_98858.py) makes a separate copy of the [attackable-wells map](ATTACKABLE_WELLS_98785.md). It changes two indexed writes in the existing player effect. This is a match-specific hypothesis. It relies on the end effect running for each caster when Verdant Spheres ends on the first death. Native execution and the historical cause of each individual explosion remain unverified.

[Source and recorder comparison](../observations/ten-bomb-cost-98858.json) · [Map](../observations/ten-bomb-map-98858.json) · [Independent readback](../observations/audit-ten-bomb-map-98858.json) · [Resource fields](../observations/ten-bomb-resources-98858.json)

## Scope of the change

The [historical measurement](LIVING_BOMB_BUG_41810.md) and a [contemporary account](https://mein-mmo.de/en/heroes-of-the-storm-kaelthas-temporarily-banned-and-changes-to-balancing%2C74001/) support the zero-cost and zero-cooldown interpretation. Each TEN Kael'thas has exactly one Verdant Spheres issue in the complete match and no other explicit ability order through first revival. The command appears with the original user and number, on the same loop in both streams, changing link 577 to 393. Both players selected their own primary Kael'thas before the order.

| Player | Trait issue | Death | Revival | First Living Bomb attempt | All attempts | Present at the 101,866-input checkpoint | Starts under 160 loops alone |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 799 | 852 | 1,092 | 1,389 | 461 | 458 | 55 |
| 7 | 846 | 865 | 1,105 | 1,345 | 436 | 427 | 48 |

The counts correct the earlier claim about all 897 orders. This [recorder stream](RECORDER_FORM_98858.md) includes **885**, with link 572 translated to 387. Ten missing orders refer to soldiers born at loops 691, 693, 695 or 696. Two refer to the cloaked decoy born at 16,234. The checker verifies the recorded tag components and XYZ of every represented attempt. It re-encodes 1,542 source frames, 30 tracker frames and 889 current frames including two selections. The reader independently matches the two activations and all 885 projected bomb attempts against the physical records.

For a cooldown-only comparison, assume each player starts ready and the first attempt at or after the next available tick succeeds. Greedy scans from opposite ends agree on 103 opportunities under the ten-second rule and 897 with zero cooldown. This measures timing only. Range, cast time, visibility, the first empowered use, cooldown reductions, resources and actual hits require a simulation.

## Which fields change

In the pinned 98858 Kael'thas catalog, the base ability uses 50 energy and 10 seconds. Activating the trait applies the active behavior before a caster-specific effect sets energy cost to zero. A second effect sets cooldown to zero at preparation of the empowered cast. Both check the active behavior. Its final effect calls the Flamestrike modifier and then `KaelthasVerdantSpheresDeactivateLivingBombModifyPlayer`. That last modifier normally writes 50 and 10 to the caster's Living Bomb. The map sets the two existing EffectArray values to 0 and 0.000. The two references, operations and player selector come from the verified stock definitions. The map already uses the same indexed override form for Greymane.

Only `Base.StormData\GameData\EffectData.xml` changes. All 72 other content members, including the map script and ability catalog, are byte-identical. No additional effect, script, timer or player ID is installed. The change acts on **every** execution of this particular end effect in the derivative. It includes no death test. The builder requires the pinned single-activation evidence. Reusing the map for another match, an earlier cancellation or a further activation would exceed that evidence. If the end effect is skipped on death, this route will not establish the proposed cost state. The map preserves the existing rules for Flamestrike and Gravity Lapse.

## Readback

Two builds using Ubuntu libstorm9 9.22-1build1 produced identical 2,242,323-byte archives, SHA-256 `5ef348208cd767b73954e5881e722ecd7e60f6f36a5b6477fce4ed9eeca9584e`. StormLib and the separate MPQ reader agreed on all content members. The [audit](../audit_ten_bomb_map_98858.py) rejects 11 changed maps and independently resolves the affected fields against the retail catalog. The [resource projection](../ten_bomb_resources_98858.py) changes only the final EU map handle in details and in the setup template. The same layout still declares map word `0x2d44411f`. Two writers agree for 35 synthetic field probes. Only the fragments around the unknown 32-bit mod word are kept.

The original map, prior archives and all 308 historical sync records remain intact. Zero target sync values are established. None of these files establishes map availability through the depot or successful playback.

## Reproduction

Use the original 41810 TEN, the 101866 recorder ZIP, the pinned WELLS map and the 276,044-byte 98858 KaelthasData.xml. The WELLS resource folder supplies the known details and setup fragments. Generate the evidence on Python 3.11 with the exact upstream replay modules. Run the independent archive builder with the pinned Ubuntu StormLib and its dependencies. All destinations must be fresh. The private archives and their parent folders are local.

```text
python ten_bomb_cost_98858.py TEN RECORDER observations TRACE
python3 build_ten_bomb_map_98858.py WELLS KAELTHAS_XML TRACE NEW_MAP STORMLIB > MAP_REPORT
python audit_ten_bomb_map_98858.py TEN RECORDER WELLS KAELTHAS_XML NEW_MAP MAP_REPORT
python ten_bomb_resources_98858.py WELLS NEW_MAP WELLS_RESOURCES NEW_RESOURCES
python -m unittest test_ten_bomb_map_98858 test_ten_bomb_resources_98858 test_living_bomb_bug_41810
```
