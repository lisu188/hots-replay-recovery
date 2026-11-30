# The 98785 client keeps the 98348 replay protocol

Live Heroes of the Storm moved to **2.57.1.98785** on 2026-11-25. The conversion targets 2.57.0.98348, so the first lift question is whether the replay wire format changed. It did not: every protocol structure the native codecs read is byte-identical in 98785, apart from code pointers into `.text`. [Receipt](../observations/lift-protocol-98785.json)

| Structure | Bytes | 98348 RVA | 98785 RVA | Result |
| --- | --- | --- | --- | --- |
| Native schema table, 8,330 types | 391,633 | `0x292C510` | `0x292C620` | identical, `ce3b1f76…` |
| Native schema table, 7,892 types | 374,767 | `0x2A23430` | `0x2A23540` | identical, `be18239c…` |
| Replay protocol program, 1,192 types | 13,744 | `0x27C6960` | `0x27C6A70` | identical, `245aba71…` |
| Protocol window, `replay.details` to the end of the later protocol tables | 56,304 | `0x27BDE20` | `0x27BDF30` | 4,967 words identical, 2,071 relocated code pointers |

The whole `.rdata` protocol block moved up by `0x110`. Inside the protocol window, every 8-byte word is either identical or a pointer into `.text` in both builds. Any other difference would be refused.

The relocated pointers shift by seven distinct amounts:
- 1,791 by −13,600;
- 66 by −12,144;
- 2 by −5,792;
- 12 by +208;
- 39 by +2,512;
- 130 by +2,864;
- 31 by +4,464.

The 3,989-word protocol accessor table inside the window has 2,801 identical words and 1,188 relocated pointers.

These also hold in 98785:
- **Member names.** The 14 replay member names (`replay.details` through `replay.tracker.events`) are present and identical.
- **Anchor slots.** The six slots that existing verifiers read keep their values: 303 (selection payload), 775 (setup), 815 (map and mod comparison), 933 and 970 (tracker Born and Init), and 138 (game event IDs).
- **Version resources.** They read `2.57.0.98348` and `2.57.1.98785`.

## Consequence

The native codecs remain applicable to 98785 replays through this receipt:
- The ClientInfo, MapInfo, start-game and lobby-value schemas derive from bytecode `ce3b1f76…`.
- The game-event and setup schemas derive from program `245aba71…`.

Their 98348 pins are unchanged. A 98785 replay is decoded by the same schemas because the bytes they came from did not change.

## Not established

- The relocated pointers execute equivalent code. The pointer targets moved by different amounts, so `.text` changed.
- Catalog, script or map data are unchanged.
- The map, mod and dependency handles or checksums of a 98785 replay.
- Synchronization behaviour or native playback.

Neither executable was loaded or run. The verifier reads both as bytes and refuses any other file identity.

```text
python lift_protocol_98785.py RESTORED_98348_EXE INSTALLED_98785_EXE [--output RECEIPT]
```
