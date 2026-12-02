# TEN's complete message stream for build 98785

The complete `replay.message.events` member for the Cocktail map is **1,485 bytes** with SHA-256 `39cf78b40e26cdbdfa593e47f2030c150b825299df6da07edb1829dc0a68d627`. Its target encoding matches the original 41810 member byte for byte. It contains **155 messages**, comprising 91 loading reports, 49 map pings, and 15 chats. All original payloads, recipient fields, senders, loops, frame boundaries and message order survived the target decode. The public receipt contains counts and digests. [Message receipt](../observations/messages-98785.json)

The original TEN recording and the older private R8 projection carry the same message bytes. Their sixteen setup slots agree on user ID, team, controller, observer status and working-set slot. The ten complete player rows agree across the original details, R8 details and the projected 98785 Cocktail details. All message senders map to those ten human players.

The map handle in the original replay locates its historical Dragon Shire package. The handle in the projected details identifies the custom Cocktail package. Their MapInfo, synchronized height map and terrain XML are physically byte-identical. All 49 TEN ping positions are within the shared 248 × 208 map bounds in 1/4096 units. A genuine 98785 stock Dragon Shire control contributes 132 additional in-bounds pings.

Eight genuine build-98785 recordings supplied 1,297 physical messages over complete matches. Each member re-encoded to the original bytes. A separate encoder with explicit layouts reproduced all 1,245 frames in TEN's three message families, at their actual enclosing time deltas. The other 52 control messages use the player-announcement family. TEN has zero of these. This evidence covers the message member. Gameplay inputs, simulated state, synchronization records and full replay playback have separate validation requirements.

Run the helper with the repository and pinned Blizzard protocol dependencies on PYTHONPATH. Supply the original TEN replay, the private R8 template, the projected Cocktail details, the Cocktail custom map, a local depot cache containing the historical map, and all eight hash-pinned 98785 replays. The optional output path must be fresh. The emitted member contains the original chat and belongs in private storage.

```text
python rebuild_messages_98785.py TEN R8 COCKTAIL_DETAILS COCKTAIL_MAP CACHE REF1 REF2 REF3 REF4 REF5 REF6 REF7 REF8 --output TEN.messages.private.bin
```
