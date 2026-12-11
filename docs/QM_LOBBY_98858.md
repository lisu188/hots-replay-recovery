# TEN's Quick Match lobby and the target matchmaking ID

The 635,140-byte original identifies a ten-player Dragon Shire Quick Match. Its actual global choices in both the attribute stream and the server BattleLobby are 3009 `Amm`, 4010 `stan` and 4018 `fcfs`. The two independent members agree on all 428 attribute assignments. The init member records matchmaking enabled and cooperative disabled. Build 41810 predates the numeric `m_ammId` field. The first 13,092 tracker bytes encode ten player setups and no draft event at loop zero. At build 41810 the historical parser decodes a non-custom, standard lobby as Quick Match. [Historical source](https://github.com/barrett777/Heroes.ReplayParser/blob/65d53c98714ea12ad51dec1afa48b32891438766/Heroes.ReplayParser/MPQFiles/ReplayAttributeEvents.cs)

The independent HeroesToolChest parser maps the 32-bit matchmaking ID 50001 to Quick Match. Physical recordings of builds 75589 (Garden of Terror) and 95301 (Hanamura Temple) both carry 50001 and the matching queue attributes. An earlier project check also found 50001 in a 98285 Quick Match. This supports 50001 as the historical-to-modern semantic mapping. Direct confirmation on build 98858 remains open. [HeroesToolChest matchmaking parser](https://github.com/HeroesToolChest/Heroes.StormReplayParser/blob/5b83c49e43010ffec9e3bac8f055335567015e92/Heroes.StormReplayParser/MpqFiles/ReplayInitData.cs) · [Earlier 98285 physical check](QUICK_MATCH_LOOP_ZERO.md)

Every one of 17 available native 98858 recordings has the full 98858 build triple, root `38e51a5494abb1b49d61d36343cf9ec3`, ten player setups, private tournament attributes `Priv/tour`, matchmaking disabled and a null ID. Reading these streams reproduces their physical loop-zero tracker bytes. Five are Dragon Shire matches, including one with a French map title. They cannot establish this queue's ID.

On December 11, 2026 a targeted GitHub search for active replay projects found six relevant public trees. Six published raw fixture headers had builds 75589, 92665, 93810 (two) and 97039 (two). HeroesToolChest's parser and Blizzard's heroprotocol had zero commits since December 8 in the inspected period. MercStats' published December 10 coverage listed 799 Quick Matches and a newest build of 98785. Heroes Profile documents the public match-page download and the authentication required by its current API. Its public replay search returned a JavaScript challenge during this check. The inspected local HotS Accounts tree had 2,106 replay entries, no current-patch date-prefixed filenames, and zero locally available files modified from December 8 onward. No raw target-build Quick Match was obtained. [MercStats coverage](https://mercstats.com/tools) · [Heroes Profile FAQ](https://redesign.heroesprofile.com/FAQ) · [Heroes Profile API migration](https://www.heroesprofile.com/Api/Migrating)

## Reproduce

The source and seventeen current recordings stay private. Use the two earlier public recordings listed by `public_qm_fixtures.py`. The first command checks source BattleLobby choices, raw queue and setup fields, and the complete current corpus. The second downloads at most the first 2,048 bytes of each raw recording from the six pinned Git trees.

```text
python qm_lobby_98858.py TEN_ORIGINAL GARDEN_75589 HANAMURA_95301 CURRENT_1 ... CURRENT_17 --report qm-lobby-98858.json
python qm_fixture_headers_98858.py --report qm-fixture-headers-98858.json
```
