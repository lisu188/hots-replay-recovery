# Catalog declarations and Kael'thas's Phoenix on build 98858

The decoded 98785 encoding table and retained installation archives supplied the original bytes of all eight changed GameData XMLs. Each old and new member matches the corresponding MNDX content key and size. Across those eight XMLs all 61 direct ability declarations and all 51 direct unit declarations keep their order, ID, parent and default. The 22 new direct declarations belong to other types. Comparing every field of those 112 definitions found one change, to MedivhForceOfWill. Its command fields remain identical. Content-defined catalog order alone does not determine wire link values.

The 98858 Infernal Shrines recording below supplies native Phoenix evidence. Kael'thas chose Phoenix at loop 6574. Of eight complete Phoenix lifetimes, seven have precisely one owned explicit cast at the recorded end cell shortly before birth. Those seven independently identify ability link 388, command index 0 and flags 1048832. One lifetime has multiple matching issues. The unchanged Kael'thas XML and the selected independent-well map pass the spawn, retarget, timing and geometry checks. [Public match sheet](https://heroeslounge.gg/match/view/27860)

In TEN, eight casts satisfy the same caster, award, birth and end-cell checks. The ninth source candidate lacks a matching lifetime. The eight rebuilt frames total 192 bytes; the physical wire matches SHA-256 `e158d356c6d273d2bd47f3869c2ef2e4b16aad3588ab3b0777c7f5eb4add3f6a`. The branch uses the source times, owners and points. It supplies no target simulation state or synchronization records.

## Reproduction

1. Run `compare_catalog_order_98858.py <HeroesData/data> <full-delta.tsv> <98858-extraction>` using the pinned full delta and local extraction from CASC_LIFT_98858. It reads the retained local index and archive records, checks the full BLTE EKey and chunk digests, and verifies decoded XML hashes.
2. Run `phoenix_issues_98785.py TEN NEW_CONTROL HISTORICAL_CATALOG CURRENT_KAEL_XML ATTACKABLE_WELLS_MAP FRESH_DIRECTORY --target-build 98858`. The prior build remains the default. The native control has SHA-256 `efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892`. [Replay download](https://heroeslounge.gg/storage/app/uploads/public/6b1/b1f/45f/6b1b1f45f4042911030740.stormreplay)
3. Use `verify_phoenix_issues_98785.original(TEN, FRESH_DIRECTORY, PARENT_21052)` to check the eight source ordinals, exact emitted bytes, withheld ninth frame and historical composition overlap independently.
