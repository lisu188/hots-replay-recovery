# Gilnean Cocktail on the historical-layout 98785 map

The April 12, 2016 TEN replay uses build 41810. Its matching hero catalog gives Gilnean Cocktail 59 base damage on the first enemy hit and 177 base damage on the spread, with 4% level scaling for each effect. The ability costs 70 mana and has an eight-second cooldown. Blizzard independently documented the mana cost and cooldown on January 27 and both damage values and scaling rates on March 9. [January balance update](https://news.blizzard.com/en-us/article/20021838/heroes-of-the-storm-balance-update-notes-january-27-2016) and [March balance update](https://news.blizzard.com/en-us/article/20058183/heroes-of-the-storm-balance-update-notes-march-9-2016)

| Resolved catalog field | Parent custom map | Patched custom map |
|---|---:|---:|
| Initial target damage | 55 | 59 |
| Spread damage | 220 | 177 |
| Base mana cost per cast | 55 | 70 |
| Per-level coefficient of each damage effect | 0.04 | 0.04 |
| Base cooldown, seconds | 8 | 8 |
| Perfect Aim conditional mana refund | 50 | 50 |

The builder checks the pinned historical catalog and the 98785 stock Greymane XML. It follows the initial impact and spread effect references and checks both Greymane hero level-scaling entries. They already select the correct `Effect.Amount` fields and coefficient. The new map sets only the primary and spread base amounts in `EffectData.xml` and adds the Energy vital cost to the existing ability correction in `AbilData.xml`. For a successful Perfect Aim refund the two declared mana amounts give a net cost of 20 before other effects. The refund depends on the existing hit conditions.

Two builds produced identical 2,208,125-byte files with SHA-256 `d01ac4fa183303b9b91481b7cff0849d26c5051db589476e3d9622346261bdc2`. The parent SHA-256 is `0aecf5c80bce7b34581e0ba4665cd5cbfb76910d9f7bd3f546ef253efa1e4d35`. Independent MPQ readers accounted for 73 content members and 75 live blocks. The other 71 content members matched the parent exactly. The released Heroes.XmlData library loaded both physical files over the stock catalog and resolved every value in the table. [Map build receipt](../observations/cocktail-base-map-98785.json) and [reader receipt](../observations/cocktail-base-reader-98785.json)

The reconstruction covers the base cast cost and damage declarations. TEN's actual cast feasibility, projectile collisions, enemy selection, miss explosions, damage modifiers, talent and quest effects, damage rounding and resulting sync checksums still require separate evidence. Blizzard's April 19 change to Incendiary Elixir postdates the replay. [April patch notes](https://news.blizzard.com/en-us/article/20099322/heroes-of-the-storm-patch-notes-april-19-2016)

## Reproduce

Run the builder with the recovery repository on the Python import path and the same StormLib implementation as the parent map. Supply the parent map, the hash-pinned 41810 hero catalog JSON, the 98785 `genndata.xml`, and a fresh output filename. The second command exercises the three scalar edits and rejection of conflicting overlays. To verify the effective values, use PowerShell 7 with the released Heroes.XmlData assemblies pinned inside the reader.

```text
python build_cocktail_base_98785.py PARENT.s2ma HEROES-41810.json GENN-98785.xml NEW.s2ma --stormlib STORMLIB
python test_cocktail_base_98785.py -v
pwsh -File read_cocktail_base_98785.ps1 -ParentMap PARENT.s2ma -CandidateMap NEW.s2ma -GreymaneCatalog GENN-98785.xml -LibraryDirectory XMLDATA_DLLS -MpqToolDll MPQTOOL_DLL -CascLibDll CASCLIB_DLL
```
