# TEN lobby selections on 98858

The original contains 428 attribute assignments. Its separate BattleLobby member independently identifies every assignment, including the player slot and the selected index. Of these, 388 retain a valid four-byte value under the same namespace, attribute and scope in all 17 native 98858 recordings. The remaining 40 belong to four definitions absent from the current recordings. Both builds' BattleLobby layers were re-encoded byte for byte. [Measurements](../observations/lobby-choices-98858.json)

For 228 retained choices the value has a unique current index. A further 160 use team-selection tables that repeat the same value at several indices. Their whole ordered tables are identical across the original and the current recordings, so the original BattleLobby resolves the index. The routine checks every player scope against all its recorded attributes before using it. In the 17 current controls this accounts for 9,894 assignments.

The newer layout adds third-ban status and cosmetic fields. TEN's original Quick Match disabled bans and recorded four empty ban slots with their locks off. Two later physical Quick Matches have both third bans empty and unlocked. All 17 current lobbies define these same empty and unlocked values. TEN was recorded on 12 April 2016, before Blizzard introduced purchasable hero mastery rings. Preserving that visual state gives ten unequipped rings. Both equipped and unequipped encodings occur in the current recordings. [Parser's attribute definitions](https://github.com/HeroesToolChest/Heroes.StormReplayParser/blob/5b83c49e43010ffec9e3bac8f055335567015e92/Heroes.StormReplayParser/ReplayAttributeEventType.cs) · [Blizzard's mastery ring release](https://news.blizzard.com/en-us/article/23181746/heroes-of-the-storm-balance-patch-notes-october-15-2019)

Together these checks support 402 of the 582 entries in the measured modern layout. The other 180 cover player cosmetics, queue requirements and role choices. A separate mask records which bits are fixed by the observed current tables. An independent checker reconstructed all 5,235 sparse bytes from the original values and ten separate physical layouts. It checked the fixed bits of 1,800 withheld control values. The mask covers 58,290 of the 60,600 bits under this layout. The remaining values and a server-produced lobby for the custom map are still missing. A mask is kept separately from usable replay members.

```sh
python attribute_choices_98858.py ORIGINAL WELLS_MAP NEW_OUTPUT QM_75589 QM_95301 CURRENT_REPLAYS...
python audit_attribute_choices_98858.py ORIGINAL NEW_OUTPUT TEN_HELD_OUT_REPLAYS...
```
