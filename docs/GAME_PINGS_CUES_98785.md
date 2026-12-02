# TEN game pings and cutscene reports on build 98785

The ordered Dragon Shire candidate supports 72 of TEN's 81 game ping inputs. The sparse stream is 1,409 bytes, SHA-256 `508fe29ab13ab7857790a571f897d1530f1147e5bddc570c26eb8a38adee01d3`. Its 1,200-byte ledger gives the original game-event ordinal, loop and event ID for each row, SHA-256 `0b953fb6b47f4fe2e2680605a249876372295e917e2d6402b9b12ec415bf45d1`. Both target encoders reproduce the stream and the target reader consumes every bit. [Projection](../observations/game-pings-98785.json)

| TEN input | Emitted | Basis |
|---|---:|---|
| World or minimap point without an explicit unit | 56 | Same world-coordinate system, recorded point, player, option and minimap flag |
| Opening building | 3 | Two town hall pings and one core ping within the original placement's lifetime |
| Opening primary hero | 13 | Six hero generations across one first-life ping and twelve after revival |
| Later-allocated unit | 0 of 9 | Five Dragon Knight pings across two later generations, one each for an infantry minion, ranged minion, mercenary knight and Abathur Monstrosity |
| Cutscene end report | 0 of 121 | Historical scene handle and per-player schedule lack an equivalent in the target controls |

Game event 36 carries a point, explicit-unit tag, minimap flag and signed option. In the actual 98785 UI library, `TriggerAddEventPing` registers `libUIUI_gt_PingListenForPlayerPing` for every player. The listener reads the four values independently. It can look up a nearby contextual ping target when the explicit unit is empty. The reconstructed rows model the player's input. Their resulting UI effect depends on world state.

All 980 event-36 frames in eleven native 98785 matches reproduce their physical bytes using both encoders. Each of the 197 nonzero unit words identifies a prior tracker birth at the 22-bit split. Four also accidentally identify a unit at the 18-bit split. TEN's 25 nonzero words all identify a prior birth at 18 bits. Every TEN combination of option, minimap flag and explicit-unit presence occurs in the modern controls. All 980 recorded native points and all 81 TEN points fall within their lobby and tracker map bounds. [Physical controls](../observations/game-ping-cue-controls-98785.json)

The exact coordinate join is independent of tracker tag reconstruction. For all 49 separately recorded TEN message pings the same user generated a game ping at the identical fixed-point x and y. Five game pings share the message's loop, 28 occur one loop later and 16 occur two loops later. Under the identical one-to-one rule, 528 of 539 modern message pings match, distributed 39, 313 and 176. Seven have no candidate in this window and four have ambiguous candidates. The game stream and the message stream each retain their own events.

The generator checks the ordered map's bounds, height grid, regions, placed objects, opening script functions and historical respawn callback against the GateOrder parent. Map and roster inputs predict 172 map and ten hero generations, which match TEN's recorded opening through loop 82. The lifetime model uses historical death and level events plus timers independently inferred from three other build-41810 recordings. Playback and future target allocation remain unverified. [Opening placements and native target clicks](TARGET_CLICKS_98785.md)

TEN recorded 121 cutscene end reports with handle 131196. They follow all 47 victim deaths, 28 within one to three loops and 93 within 88 to 94 loops. Eleven physical build-98785 replays contain 319 reports across 17 handles and 305 victim deaths. None uses 131196. Zero followed the reporting player's death within one to three loops and one followed it within 88 to 94 loops. The stock Dragon Shire recording contains 34 deaths and no cutscene-end reports. The native control handle depends on scene allocation, and the callback identity for TEN's old death-effect schedule remains open. [Earlier scene-handle analysis](CUTSCENE_DEATH_REPORTS.md)

Run the physical scanner with the original replay and eleven SHA-256-named controls. Store the JSON output, then run the sparse producer with the GateOrder and ordered maps, current extracted trigger-library directory, original reference directory and an unused output path.

```text
python ping_cue_controls_98785.py TEN.StormReplay CONTROL_1 ... CONTROL_11 > game-ping-cue-controls-98785.json
python game_pings_98785.py TEN.StormReplay GATE.s2ma ORDERED.s2ma TRIGGER_LIBRARIES HISTORICAL_REFERENCES game-ping-cue-controls-98785.json PRIVATE_OUTPUT
```
