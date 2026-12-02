# Anub’arak’s Bed of Barbs on build 98785

TEN’s Anub’arak selected Bed of Barbs at level seven, loop 4582, input ordinal 25196. The next tracker loop records the award. A genuine stock 98785 match records the same talent at level four, input ordinal 20570, loop 2770, again with a next-loop award. The original selector was 10 and the stock target selector is 3. Both pairs were checked against their physical replay bytes. [Replay evidence](../observations/anub-barbs-replays-98785.json)

The candidate places three named choices at their 41810 tier and column. The 21 talent IDs, array indices and prerequisites from the preceding custom map all survive. The remaining options at levels four and seven include modern choices. [Map build](../observations/anub-barbs-map-98785.json) and [resolved catalog reader](../observations/anub-barbs-reader-98785.json)

| Talent | 98785 array index | Parent level and column | Candidate level and column |
|---|---:|---|---|
| Bed of Barbs | 3 | 4, column 1 | 7, column 3 |
| Underking | 5 | 4, column 3 | 4, column 1 |
| Leeching Scarabs | 8 | 7, column 3 | 7, column 4 |

The source catalog describes 26 base damage per second with 4% level scaling, a 30% slow and spikes lasting 3.5 seconds. Blizzard subsequently moved Bed of Barbs away from level seven and raised its damage from 26 to 46. A later patch reduced it from 23 to 21, the value found in stock 98785. On the candidate map the damage effect declares 26. The resolved scale is 0.04, the slow is −0.30, and the search runs 28 periods of 0.125 seconds. The nonstructure damage behavior refers to the same damage effect on initial application and at its one-second period. The precise targets, damage rounding and original per-unit application timing remain unverified. [May 2016 patch notes](https://news.blizzard.com/en-us/article/20120032/heroes-of-the-storm-patch-notes-may-17-2016) and [May 2017 balance update](https://news.blizzard.com/en-us/article/20720245/heroes-of-the-storm-balance-update-may-10-2017)

Two builds produced identical 2,213,147-byte maps, SHA-256 `c35918857033c4746352e4b499d4595f5f4c5bba4f51b0c5f26dd91a857cd850`. The hero-tree and damage declarations occupy two map members. All other 71 content members matched the NovaPrereqs parent. The independent Heroes.XmlData reader compared the effective 21-row tree and verified both parent and candidate damage values over the authenticated 98785 catalog. Engine admission of the new level-seven selection remains open.

## Reproduce

Use the NovaPrereqs parent map, the 41810 hero catalog, build 98785 `anubarakdata.xml`, and the same StormLib implementation as the parent. The replay check uses the repository’s pinned protocols and MPQ reader.

```text
python build_anub_barbs_98785.py PARENT.s2ma HEROES-41810.json ANUBARAK-98785.xml NEW.s2ma --stormlib STORMLIB
pwsh -File read_anub_barbs_98785.ps1 -ParentMap PARENT.s2ma -CandidateMap NEW.s2ma -AnubarakCatalog ANUBARAK-98785.xml -LibraryDirectory XMLDATA_DLLS -MpqToolDll MPQTOOL_DLL -CascLibDll CASCLIB_DLL
python verify_anub_barbs_replays_98785.py TEN-41810.StormReplay CONTROL-98785.StormReplay
```
