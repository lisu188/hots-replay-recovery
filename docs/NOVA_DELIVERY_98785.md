# Nova's Remote Delivery and Explosive Round on build 98785

The original TEN player selected Remote Delivery at loop 2,910 and Explosive Round (catalog ID `NovaMasteryExplosiveShot`) at loop 9,535. The new Dragon Shire map restores both choices at their historical levels and selectors. An independent catalog reader follows all seven of Nova's original choices in order, including Triple Tap before Fast Reload.

| Selected talent | Historical description | Effective values on the new map |
|---|---|---|
| Remote Delivery, level 4, selector 4 | Double Holo Decoy's cast range and increase its sight by 50% | Cast range and targeting indicator increase from 8.5 to 17. Decoy sight increases from 12 to 18. The stock talent still added 8, 8 and 3 to the respective fields. |
| Explosive Round, level 13, selector 14 | Snipe deals 50% damage to nearby enemies | The Nova branch uses 115 splash damage relative to 230 direct damage. The decoy branch uses 11.5 relative to 23. Both pairs retain their matching level scaling and damage modifiers. The area search excludes the primary target. |

The 41810 hero catalog determines all twelve choices and columns at levels 4, 7, 13 and 16. The map uses the retained current CTalent definitions for Remote Delivery and Snipe Master. Covert Mission and Ionic Force Field, two additional 98785 options, occupy column four in their existing tiers. The earlier Lethal Decoy, Fast Reload and Precision Barrage prerequisite corrections carry forward. Among the eight hero types, 163 of the parent’s 173 complete menu rows are XML-identical, ten change and two are added.

The change reproduces the selected talent percentages against current base attributes. The historical Snipe description gives 310 base damage with 4% level scaling, while the current direct branch has 230. The historical Holo Decoy description says it appears to attack. The modeled current decoy has its own damage branch. The historical absolute decoy range, sight, entire Snipe and decoy behavior, and unchosen talent effects remain unverified. The current 3.5 area radius is retained.

Two independent packings on top of the Barbs map produced the same 2,215,779-byte archive, SHA-256 `d40d0de0d6ba816e2d0cedb5ca04e5afe93ca2dd9759aa7f711273f284ebe519`. The hero, talent and effect XML change. All 70 other map member payloads compare byte-for-byte. The Heroes.XmlData 1.1.1 reader resolved 175 menu rows and the actual decoy and splash declarations from the packed child plus authenticated 98785 data. Engine playback remains unverified.

## Reproduction

Use the Barbs parent, immutable 41810 hero catalog, installed 98785 Nova XML and the common unit XML extracted for the unit-click milestone. The Nova prerequisite verifier checks the seven original source inputs and their next-loop tracker awards. The reader independently checks their selectors and prerequisite order against the packed map.

```text
python build_nova_delivery_98785.py BARBS_MAP HISTORICAL_HEROES_JSON NOVADATA_XML SHARED_UNIT_XML NEW_PRIVATE_MAP --stormlib STORMLIB
pwsh -File read_nova_delivery_98785.ps1 -ParentMap BARBS_MAP -CandidateMap NEW_PRIVATE_MAP -HistoricalCatalog HISTORICAL_HEROES_JSON -SharedUnitCatalog SHARED_UNIT_XML -Manifest CATALOG_MANIFEST -CatalogDirectory CURRENT_CATALOGS -LibraryDirectory READER_DLL_DIRECTORY -MpqToolDll MPQ_DLL -CascLibDll CASC_DLL
python verify_nova_prerequisite_choices_98785.py ORIGINAL_TEN HISTORICAL_HEROES_JSON
```
