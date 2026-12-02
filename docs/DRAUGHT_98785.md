# Draught Overflow on the historical-layout 98785 map

Both TEN Greymanes bought Draught Overflow at level four. Their input ordinals 14242 and 14854 used source index 7 at loops 2688 and 2841. The tracker recorded the purchases one loop later. In the 41810 hero catalog Draught is the fourth choice after Thick Skin, Eyes in the Dark and Insatiable. The first three survive in that order on build 98785. The stock tree has dropped Draught, although its talent and effect declarations still exist. [Source purchase reconstruction](../observations/source-talent-path-41810.json)

The map adds Draught as the fourth choice of tier two at the end of the Greymane talent array, index 21. The other 21 rows keep their indices and prerequisites. Two builds produced identical 2,210,550-byte maps, SHA-256 `b099caf05554cc2ba8c28ca6e2fffb0c5bde7201a4eeaf7b9bbb802507bcce36`. Only the hero catalog changed from the Incendiary parent. The other 72 content members matched byte for byte. The released Heroes.XmlData library loaded both physical maps over the authenticated 98785 Greymane catalog and verified the effective talent trees. Target input admission, awards and resulting hits still require separate evidence. [Map build](../observations/draught-map-98785.json) and [independent reader](../observations/draught-reader-98785.json)

| Declaration in the 98785 catalog | Base | Retained Draught modification |
|---|---:|---:|
| Search period count | 5 | −2 |
| Search arc, degrees | 64.995 | +10 |
| Search radius bonus | 1.125 | +1 |
| Search radius | 1.5 | +1 |

Two further talent declarations replace the spread model and impact-arc shape. The ownership validator checks the caster. A separate talent-conditional visual effect and these numeric changes cannot establish which units the historical attack hit.

The build-matched 41810 catalog describes a 35% increase in explosion **length**. In February 2018 Blizzard removed Draught and increased the base explosion **area** by approximately 15%. Those descriptions leave the old scan positions and hit geometry underdetermined. The candidate uses the retained 98785 modifiers and leaves the exact 41810 talent geometry unresolved. [Blizzard's February 2018 patch](https://news.blizzard.com/en-us/article/21509171/heroes-of-the-storm-patch-notes-february-6-2018)

## Reproduce

Use the Incendiary map, the pinned 41810 hero JSON, build 98785 `genndata.xml`, and the same StormLib implementation as the parent. The independent reader checks the seven released assemblies by hash and compares the effective catalog before and after the edit.

```text
python build_draught_98785.py PARENT.s2ma HEROES-41810.json GENN-98785.xml NEW.s2ma --stormlib STORMLIB
pwsh -File read_draught_98785.ps1 -ParentMap PARENT.s2ma -CandidateMap NEW.s2ma -GreymaneCatalog GENN-98785.xml -LibraryDirectory XMLDATA_DLLS -MpqToolDll MPQTOOL_DLL -CascLibDll CASCLIB_DLL
```
