# Nova's heroic talent prerequisites on build 98785

The original 41810 catalog assigns Fast Reload to Triple Tap and Precision Barrage to Precision Strike. Lethal Decoy has no prerequisite. An earlier map added the historic Covert Ops choice and shifted later talent rows by one. The installed stock catalog supplies nested prerequisite entries by array index, so three shifted rows inherited the wrong entry or lost their own.

| Effective selector | Talent | Draught parent | Corrected map |
|---:|---|---|---|
| 17 | Lethal Decoy | Triple Tap | None |
| 18 | Fast Reload | Precision Strike | Triple Tap |
| 19 | Precision Barrage | None | Precision Strike |

The correction changes child index zero in three existing Nova rows inside `Base.StormData\GameData\HeroData.xml`. Selector 17 removes that child, selector 18 replaces its value and selector 19 adds it. Two builds from the same 2,210,550-byte Draught map produced identical archives. The resulting 2,211,210-byte private map has SHA-256 `d05bf75cc5f3d636b3c25929f749a6e4375fa374c07743d54f567dc9d3cfa942`. StormLib checked every member and compared the payload of each of the 72 other members.

An independent Heroes.XmlData 1.1.1 reader resolved the complete effective trees of all eight TEN hero types on both maps. Of 173 rows, 170 are XML-identical. The other three match after removing the single prerequisite child from each side. The normalized target-tree digest is `fb5a8bb9292ef298179106df13b37860d630ecdf4ddaff75ea1c9d47700cfd26`.

All seven original Nova selection inputs and their next-loop tracker awards re-encode at their physical offsets. TEN selected Triple Tap at loop 7,060 and Fast Reload at loop 14,860. The restored relationship alone yields zero additional continuous Nova purchases. The original level-four choice Remote Delivery is absent from the current tree, and the original level-thirteen Explosive Shot is at level sixteen on the candidate. Full-match execution remains unverified.

## Reproduction

Run the builder against the Draught parent, the public historical hero catalog and the authenticated 98785 Nova XML. The private destination must be fresh. The independent reader takes the same current catalog manifest and DLLs as the prior talent-path stage.

```text
python build_nova_prerequisites_98785.py DRAUGHT_MAP HISTORICAL_HEROES_JSON NOVADATA_XML NEW_NOVA_MAP --stormlib STORMLIB
pwsh -File read_nova_prerequisites_98785.ps1 -ParentMap DRAUGHT_MAP -CandidateMap NEW_NOVA_MAP -Manifest CATALOG_MANIFEST -CatalogDirectory CURRENT_CATALOGS -LibraryDirectory READER_DLL_DIRECTORY -MpqToolDll MPQ_DLL -CascLibDll CASC_DLL
python verify_nova_prerequisite_choices_98785.py ORIGINAL_TEN HISTORICAL_HEROES_JSON
```
