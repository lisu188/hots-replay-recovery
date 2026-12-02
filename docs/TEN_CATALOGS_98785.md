# Greymane and Abathur on the 98785 Dragon Shire conversion

The two Greymanes in TEN chose Go for the Throat. Build 98785 routes the initial and free cast through a new fractional Disengage cooldown effect. The previous map patched a switch that these calls no longer reach. The first map below redirects only those two calls to the prior conversion's five-second Disengage profile, keeping the caster and human-form checks. Five seconds is the original ability's documented base cooldown. The precise interaction between the heroic and Disengage in 41810 remains uncertain. [Earlier cooldown evidence](GREYMANE_COOLDOWNS.md)

Abathur chose Envenomed Nest at loop 681. The original hero catalog describes three seconds of bonus damage. In 98785 the mine also lowers armor by 15 for four seconds. The second map removes the armor effect from the impact sequence. The independent Heroes.XmlData reader finds direct damage, slow, poison and vision in that order. The base direct amount is 153 and the three poison ticks each deal 38.25 before modifiers. Their sum is 75% of base damage. Actual targets hit and damage at each hero level still require simulation evidence. Blizzard added armor reduction in 2020. [41810 catalog](https://github.com/nydus/heroesjson/blob/bd1723601cc1a7c05e9417bf76b7fe10297e7ba8/heroes.json) · [January 2020 patch notes](https://news.blizzard.com/en-us/article/23237905/heroes-of-the-storm-balance-patch-notes-january-22-2020)

| Private result | Bytes | SHA-256 |
|---|---:|---|
| Greymane cast correction | 2,205,583 | `14e5c1d281300c2947712a2e70e1335dadb977727ba24b329b434fb421ca21bf` |
| Greymane and Envenomed Nest | 2,206,738 | `0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35` |

Each map rebuilt identically from its pinned parent. Each step changes one effect catalog among 73 content members. A separate reader loaded the final physical MPQ over the two current stock hero catalogs and verified both heroic calls, the five-second cost, Abathur's second talent column, the impact sequence and the three poison ticks. [Greymane receipt](../observations/greymane-map-98785.json) · [Abathur receipt](../observations/envenomed-nest-map-98785.json) · [Independent reader](../observations/ten-map-reader-98785.json)

The catalog comparison covers 15 files including all eight distinct TEN heroes and shared hero and talent data. Ten files are byte-identical across the two client builds. Five files contain 26 changed declarations. The literal talent-tree cells for all eight heroes agree between 98348 and 98785. Of 70 purchases recorded by TEN, 40 have the same purchase identifier in the corresponding stock 98785 hero tree. The one directly changed selected talent declaration is Underking. Other changes occur in effects and behaviors reached through talent and ability links. [Catalog inputs](../observations/ten-catalog-inputs-98785.json) · [Per-declaration and purchase comparison](../observations/ten-catalog-delta-98785.json)

## Reproduction

Use the repository's Python environment, the pinned StormLib used by the earlier map builders, and fresh map output paths. The old and new member trees use CASC path names. The manifest supplies lengths and hashes for every catalog. `GENN_OLD`, `GENN_NEW` and `ABATHUR_NEW` are individual hero XML files from those trees. `HEROES_41810` is the historical hero JSON. `SEASONED` is the private parent map with SHA-256 `fa349ed928b649ea203133237999e8d4202a6e13b328224619eb1399cff23d6c`.

```text
python lift_ten_catalogs_98785.py OLD_MEMBERS NEW_MEMBERS observations/ten-catalog-inputs-98785.json observations/source-talent-path-41810.json
python build_greymane_98785.py SEASONED GENN_OLD GENN_NEW HEROES_41810 GREY_MAP --stormlib STORMLIB
python build_envenomed_nest_98785.py GREY_MAP HEROES_41810 ABATHUR_NEW NEST_MAP --stormlib STORMLIB
pwsh -NoProfile -File ./read_nest_map_98785.ps1 -Map NEST_MAP -StockMembers NEW_MEMBERS -LibraryDirectory READER_DLL_DIRECTORY -MpqToolDll MPQ_DLL -CascLibDll CASC_DLL
```
