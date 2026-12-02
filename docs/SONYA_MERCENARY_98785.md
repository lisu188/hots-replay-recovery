# Sonya’s Mercenary Lord on the 98785 custom map

TEN’s Sonya reached level four and chose Mercenary Lord at loop 2854, game-event ordinal 14911. The tracker awarded it at 2855. Rebuilding the original game-event member from the tracker and the 41810 hero catalog reproduced the original bytes. The historical catalog puts the choice in tier two, column four. Blizzard listed both Sonya and the Lost Vikings when it introduced these two effects at level four, and documented the later removal from Sonya’s tree in 2018. [Replay evidence](../observations/sonya-mercenary-replays-98785.json), [August 2015 patch](https://news.blizzard.com/en-us/article/19818499/heroes-of-the-storm-patch-notes-august-18-2015) and [March 2018 patch](https://news.blizzard.com/en-us/article/21594628/heroes-of-the-storm-patch-notes-march-6-2018)

In the genuine 98785 Garden of Terror control the Lost Vikings player selected the identical talent at level four, column four, loop 2725. The tracker awarded it one loop later. Both that stock hero and historical Sonya have four level-one options, giving Mercenary Lord array index 7. The custom 98785 Sonya has three level-one options, so its fourth level-four choice is **index 6**. The map inserts the talent in tier order, shifting 15 later entries by one. The independent Heroes.XmlData reader verified that all 21 prior options retained the same names, positions within their tiers and prerequisites, including both heroic upgrades. [Stock fourth-column control](../observations/fourth-column-98785.json) and [effective tree and effects](../observations/sonya-mercenary-reader-98785.json)

The shared talent grants the carrier behavior directly. Its armor table gives 50 against basic and ability damage from Minions and Mercenaries. Every 0.5 seconds the behavior searches for eligible nearby Merc units with radius 9 and the ExtendByUnitRadius flag. The search excludes neutral, enemy and summoned units, among other filters. Its combined validator rejects four specified boss unit types and units with the MapCreature flag. Eligible units receive a two-second buff with a 0.5 damage bonus in the Basic, Ability and Splash categories. These declarations implement the two percentages in the historical description. Exact stacking, unit eligibility and damage during TEN’s actual camp fights remain open.

Two builds produced identical 2,217,976-byte files with SHA-256 `1bf4d31a2e5994817c87ef15411cf40415673fa2dc4d66424bdf91b84d8f6af1`. Only the hero catalog changed from the sorted Greymane map. The 72 other content members matched byte for byte. The previous and new map both passed the separate resolved-catalog read. [Map build](../observations/sonya-mercenary-map-98785.json)

## Reproduce

Read the five CASC members in the path list with the existing 98785 extractor. The reader pins every catalog and all seven released reader assemblies by SHA-256. Use the same StormLib implementation as the parent map.

```text
python build_sonya_mercenary_98785.py PARENT.s2ma HEROES-41810.json BARBARIAN-98785.xml NEW.s2ma --stormlib STORMLIB
pwsh -File read_sonya_mercenary_98785.ps1 -ParentMap PARENT.s2ma -CandidateMap NEW.s2ma -StockMembers CASC_MEMBERS -LibraryDirectory XMLDATA_DLLS -MpqToolDll MPQTOOL_DLL -CascLibDll CASCLIB_DLL
python verify_sonya_mercenary_replays_98785.py TEN-41810.StormReplay HEROES-41810.json VIKINGS-98785.StormReplay
```
