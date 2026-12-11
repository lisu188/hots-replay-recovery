# Tyrande’s ordinary point commands across the patch

The original contains 39 Sentinel and 41 Lunar Flare point orders with command flags 256. Three further Sentinel orders carry 65792. The same player had their own living Tyrande selected for all 83. The original hero card describes Sentinel as the owl that travels across the battleground. In 98858 the W ability has range 500 and the E ability has the separately configured Lunar Flare range.

| Selected hero and build | Sentinel W | Lunar Flare E |
|---|---|---|
| TEN, 41810 | Link 242. 39 × 256 and 3 × 65792. | Link 352. 41 × 256. |
| Dragon Shire, 98785 | Link 672. 30 × 256 and 45 × 1048832. | Link 675. 36 × 256 and 43 × 1048832. |
| Volskaya Foundry, 98858 | Link 672. 42 × 1048832 and 10 × 1081600. | Link 675. 28 × 1048832. One further issue lacks a confirmed live selection. |

Both recent replays have their native build triple and content root. The Tyrande catalog from each build has identical bytes, 145,936 bytes with SHA-256 `13782a68b8966eb57122e1b30a776cac7dae514b7d39011061b4fdfd783a7bc0`. In 98858 this Tyrande user also issued 41 commands with flags 256 on other abilities, all with the empty target choice. The 69-map Heroes Lounge screen found Tyrande on three maps across two series. Two recordings predate the patch and the remaining map is this current control. [Current Tyrande match](https://heroeslounge.gg/match/view/27905) · [Earlier Tyrande series](https://heroeslounge.gg/match/view/27863)

The old and new native schemas agree on the wire representation. The native 98348 command constructor and its validator previously recovered from transformed text supply potential sites for checking the current command mode. Their corresponding 98858 unwind metadata identifies locations, while the 98858 instruction-level behavior of the relevant acceptance path remains unverified. For the 80 standard point issues, reading the identical catalog and the 98785 mode supplies a candidate combination. A current physical witness with exactly that mode or an independently established current command path would qualify it. The three source minimap variants also lack the corresponding current 33024 example. The report contributes zero complete source ordinals. [Native constructor and validator](NATIVE_COMMAND_TARGET_GATE_2026-10-27.md) · [Physical mode counts](../observations/tyrande-point-modes.json)

Reproduce with `tyrande_point_modes.py TEN REPLAY_98785 REPLAY_98858 TYRANDE_XML_98785 TYRANDE_XML_98858 REPORT`. Every counted command is re-encoded against its own original physical frame. The recent recordings are also checked by the separate native event encoder.
