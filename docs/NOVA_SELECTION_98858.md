# Nova selection and Darkflight

The 26,099-row stream omits the primary Nova's initial selection and one independently supported Darkflight attempt against that generation. This projection contributes both physical commands. It is disjoint from the [four Brightwing attempts](DARKFLIGHT_TARGETS_98858.md).

## Selection evidence

In TEN and native control `95e82736`, the owning human selects the primary Nova one loop after her recorded birth. The first selection uses bank 10, subgroup index zero, no removals and one added unit. Both subgroup priorities match at 15 and 1, with count one. The complete owner history contains one selection in TEN. The native reference has one selection followed later by event 101. Neither recording has an earlier reset or group operation for that owner.

The tracker binds the original primary generation through the spawn, birth, type and owner. The 41810 lobby and map model must predict the same TEN generation. The 98858 control validates the selection shape, type link and ordinary lifetime independently. Its recorded birth seeds a lifetime calculation from player deaths, levels and the current timer table. The calculation agrees with the recorded transitions through the core horizon.

| Live, owner-matched primary snapshots | TEN, link 75 | 98858 control, link 112 |
| --- | ---: | ---: |
| Implicit unit orders | 16 | 42 |
| Explicit unit orders | 20 | 27 |
| Unit target updates | 165 | 4 |

The reference plays on a different map. Its 73 snapshots have flags 111 and timer zero and match X-first terrain sampling on its own pinned map. Both encoders reproduce the control selection and these physical frames. The selection output uses the TEN index and generation with 22 bits for the generation and unit link 112. No control coordinates, player values or allocation numbers enter the output.

## Targeted command

The selected Greymane, the owning players and the two primary generations must remain valid at the issue tick, outside the revive conflicts. Control `d8e53192` independently supplies 48 qualified Darkflight orders with flags 256. The baseline confirms the same mapping from ability 551 to 354. The TEN target is the exact Nova generation in the converted selection. Its XYZ matches the attackable-wells map and agrees with all same-tick snapshots. No new position is computed for the simulation. The other physical attempt against Nova, Go for the Throat with flags 256, lacks a matching mode and stays outside this projection.

## Offline reproduction

Use the [Darkflight inputs](DARKFLIGHT_TARGETS_98858.md) and supply the Nova control with its original map, SHA-256 `60f3737b16c5f687d214ad90746b0e32900ab796ddf4a907a380a7cd6037d672`.

```text
python nova_selection_98858.py TEN GATE WELLS CURVE CATALOGS INTERVALS observations HISTORICAL_ROSTER GENNDATA_XML INPUTS26099 FRESH D8E53192 95E82736 NOVA_MAP --workers 2
python -m unittest test_nova_selection_98858
```

The [receipt](../observations/nova-selection-98858.json) records a 50-byte stream with SHA-256 `6b82288a69eded6f15637167502dd73f13cdb487c3209834948a9b4b59d557ee`. The 30-byte ordinal ledger has SHA-256 `578abd58169a8cf68c6221b39884dab5fab12056d0c707e846943d9c11646b2a`. Ability execution, simulated positions, synchronization and playback remain unverified.
