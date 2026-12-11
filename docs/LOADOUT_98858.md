# Starting equipment for TEN on build 98858

The original match predates player loadouts. Its 41810 lobby contains the heroes and skins, including Brightwing’s random skin, and has no equipment fields for banners, sprays, voice lines or announcers. Blizzard introduced these in April 2017 and specified the automatically equipped Nexus banner, spray and hero voice line. The conversion uses those starting selections and keeps the battleground announcer. These choices describe the target lobby. In particular, banner effects introduced after the source match can still affect simulation. [Blizzard's launch notes](https://news.blizzard.com/en-us/article/20721900/heroes-of-the-storm-2-0-launch-notes-april-25-2017)

| Target selection | Original slots qualified | Evidence on 98858 |
|---|---:|---|
| Nexus banner | 10 | BannerDefault maps to BN17. Observed in 25 player slots. |
| Nexus spray | 10 | SprayStaticFluidDefault maps to SYDF. Observed in 23 slots. |
| Battleground announcer | 10 | NoAnnouncerPack maps to NoAP and supplies no voice override. Observed in 41 slots. |
| Starting voice line | 9 | The current script consults the chosen skin and then the hero. Slot 1's random skin remains unresolved. |

Every named GameData XML in the measured 98858 inventory was rechecked against its content key and uncompressed length. The 5,518 files total 79,275,585 bytes. The separate historical-layout map is included when resolving the catalog. The current script chooses the first eligible voice entry. Among Brightwing skins, at least one can supply an alternative. The other nine source slots resolve to specific voice-line names. In the 17 current recordings, each checked physical occurrence of the chosen name has the expected four-character code. Two historical Quick Matches supply additional witnesses, including Nova's default voice. The 98858 selection tables include Abathur’s AB01 at two indices. Its exact link and four-character code are known; the table index is omitted. [Measurements](../observations/loadout-98858.json)

These are 39 fields in the player slots of the setup template and 39 additional attribute assignments. The `m_userInitialData` banner and spray fields stay empty, as observed in 190 slots, even where the corresponding player-slot values are populated. The revised setup occupies 4,943 bytes for any supplied mod checksum. Across 35 test values for that unknown word, independent encoders agree on every byte. The original 402 qualified choices remain individually accounted for in the updated 441 of 582. The mask fixes 59,303 of 60,600 bits in the measured layout. The remaining 141 assignments and the custom server-produced lobby remain unresolved.

## Reproduce offline

Use the existing pinned current content inventory, four Galaxy members from the current script extraction, the previous 402-choice directory and setup parts. The catalog archive command reads the local CASC installation through the project's read-only reader and verifies each XML. The current controls are the 17 recording hashes used for the lobby choices. Supply the older 75589 and 95301 Quick Match controls first. [Previous lobby choices](LOBBY_CHOICES_98858.md)

```text
python archive_game_xml_98858.py CURRENT_INDEX research/casc-98785/read_casc_98785.ps1 CASCLIB_DLL INSTALLATION XML_ZIP
python loadout_98858.py ORIGINAL WELLS_MAP CURRENT_INDEX XML_ZIP CURRENT_GALAXY PRIOR_LOBBY PRIOR_SETUP_PARTS FRESH_OUTPUT QM_75589 QM_95301 CURRENT_1 ... CURRENT_17
```
