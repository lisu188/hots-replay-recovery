# Dragon Shire controls and TEN messages on build 98858

Five public EU Dragon Shire recordings from Heroes Lounge carry build 98858 in the build, base-build and data-build fields. Each header carries data root `38e51a5494abb1b49d61d36343cf9ec3`. All five have the same six depot handles in both details and initData. The stock Dragon Shire package has SHA-256 `f557190f8aaab160789272ce086b8b69d6a8037b152de150332603dae3dc098f`. The match sheets link to each recording. Use the digest and byte length in the receipt to select the corresponding download. [27860](https://heroeslounge.gg/match/view/27860), [27852](https://heroeslounge.gg/match/view/27852), [27846](https://heroeslounge.gg/match/view/27846), [27841](https://heroeslounge.gg/match/view/27841), [27888](https://heroeslounge.gg/match/view/27888)

The pinned 96477 named schema decoded and reproduced all 879,551 game events across the five recordings. A second game encoder reproduced all 262 opening frames through loop 64. The sync decoder and encoder reproduced all 1,711 markers. Those values belong to the five recorded matches. [Native control receipt](../observations/native-controls-98858.json)

For TEN, the offline reconstruction reads the intact 41810 source and derives all 155 named message rows. The target writer produces 1,485 bytes with SHA-256 `39cf78b40e26cdbdfa593e47f2030c150b825299df6da07edb1829dc0a68d627`. The standalone message member equals the historical member byte for byte. An independent encoder reproduced all 15 chats, 49 map pings and 91 loading reports at their physical frame boundaries. The same encoder reproduced 48 chats, 266 pings and 480 loading reports from the five build-98858 recordings. The private file contains TEN's original chat text. [TEN message receipt](../observations/well-messages-98858.json)

All ten TEN senders still map to the same player and lobby slots in the historical-layout map with attackable wells. The two endpoints of the unresolved 32-bit mod-checksum parameter yield the same roster. The old and custom maps have byte-identical MapInfo, synchronized height map and terrain XML. All 49 TEN pings fall within their shared 248 × 208 bounds, as do all 266 pings on the five stock maps. Native playback remains unverified.

Set PYTHONPATH to the recovery repository and its pinned Python dependencies, then run with the five complete public files. Each private output directory must be fresh. The private ledger records half-open byte ranges, loop, numeric event kind and per-frame SHA-256 for all 155 TEN messages.

```text
python native_controls_98858.py --full-game --output native-controls-98858.json REF1 REF2 REF3 REF4 REF5
python well_messages_98858.py TEN_ORIGINAL ORIGINAL_MAP WELLS_MAP WELLS_RESOURCE_DIRECTORY REF1 REF2 REF3 REF4 REF5 --private-output PRIVATE_DIR --report well-messages-98858.json
```
