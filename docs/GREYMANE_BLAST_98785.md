# Concentrated Blast on the 98785 custom map

Both TEN Greymanes bought Concentrated Blast at level **16**, the sixth talent tier. Their game inputs were at ordinals 65374 and 67378, loops 11489 and 11908, with source selector 17. The tracker awarded the talent at loops 11490 and 11909. Rebuilding the original game-event member reproduced its bytes. The build-41810 hero catalog specifies an 80% Gilnean Cocktail damage bonus while Inner Beast is active. Blizzard later removed Concentrated Blast and introduced Eager Wolf, whose effect modifies attack speed. [Original purchases](../observations/source-talent-path-41810.json) and [July 2016 patch](https://news.blizzard.com/en-us/article/20164442/heroes-of-the-storm-patch-notes-july-12-2016)

The new map restores the original talent ID at tier six, column one, custom selector **15**. The three existing level-16 choices move one column right. Greymane retains all 22 earlier choices and their prerequisites. The native tree order remains intact. The new button uses the original icon, English name and English description. [Resolved map-wide tree](../observations/greymane-blast-tree-98785.json)

The primary and spread damage effects each receive a conditional 0.8 bonus. The combined validator checks ownership of this talent by the caster and the caster’s active Inner Beast buff. The reader followed Inner Beast from the ability through its cast effects to the buff. It also checked the earlier Incendiary Elixir direct-hit modifier and the spread’s existing target validator. The two base damage amounts remain 59 and 177. [Independent catalog reader](../observations/greymane-blast-reader-98785.json)

The implementation makes the Inner Beast check when each current damage effect resolves. The historical description establishes the state condition and bonus, while the actual 41810 sampling instant, especially if Inner Beast ends in flight, remains unknown. Both players also bought Incendiary Elixir. Their combined primary-hit modifier ordering, historical damage rounding, actual casts and units hit remain unverified. Only the English button text has been reconstructed.

Two builds produced identical 2,226,033-byte maps with SHA-256 `7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79`. Six map members changed and 67 matched the ordered-roster parent byte for byte. The released Heroes.XmlData library resolved both physical packages over the pinned hero catalog. The complete candidate roster contains 177 choices. Three regression tests cover ownership and active-buff gates, preserving Incendiary, ordered insertion, moving prerequisites, and rejection of conflicting definitions. [Map build](../observations/greymane-blast-map-98785.json)

## Reproduce

Use the ordered-roster map and reader receipt, the 41810 hero JSON, the 98785 TEN catalog manifest and extracted member directory, GameLib and the same StormLib implementation as the parent. The independent reader additionally takes the stock build-98785 Greymane XML and the released reader assemblies.

```text
python build_greymane_blast_98785.py PARENT.s2ma HEROES-41810.json CATALOG-MANIFEST.json CATALOG-DIRECTORY GAMELIB.galaxy PARENT-READER.json NEW.s2ma --stormlib STORMLIB
python test_greymane_blast_98785.py -v
pwsh -File read_greymane_blast_98785.ps1 -ParentMap PARENT.s2ma -CandidateMap NEW.s2ma -GreymaneCatalog GENN-98785.xml -LibraryDirectory XMLDATA_DLLS -MpqToolDll MPQTOOL_DLL -CascLibDll CASCLIB_DLL
```
