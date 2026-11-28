# Opening descriptor bit 31 is the hidden state

Bit 31 of the build-98348 spatial descriptor is set when any of these holds:
- the signed byte at unit `+0x4c` is positive (the builder seeds `esi` with zero and compares the byte against it);
- bit 4 of unit `+0x3c` is set;
- bit 4 of unit `+0x41` is set.

These are the three hide sources. **For all 172 opening births the bit is zero at creation.** With bits 28–30 resolved earlier, the private ledger now knows 96 of 96 bits for 18 slots and 95 of 96 for the other 154 slots, where only footprint bit 29 remains. [Receipt](../observations/opening-hidden-bit.json)

## Hide and unhide

The hide setter at `0x99E2B0` takes a source argument:

| Source | Field set |
| --- | --- |
| 1 | `+0x3c` bit 4 |
| 2 | `+0x41` bit 4 |
| any other | increments the `+0x4c` counter |

The setter refreshes the footprint and calls the spatial update at `0x9AA400` only when a visible unit becomes hidden. The unhide setter at `0x99ECF0` clears the same field, and runs both calls only once all three sources are clear. Hiding a visible unit therefore folds a fresh descriptor with bit 31 into the fast sync CRC.

The engine registers `c_unitStateHidden` as 10. `UnitSetState` is native index 1501, with handler `0x2005424 → 0x20577D0`. Its jump table entry for state 10 passes source 1 to the hide and unhide setters.

## Opening units are created visible

- **Map placements.** The placement parser maps each `Flag Index` to its position in a 14-entry name table, where `UnitHidden` is index 4 and `ForcePlacement` is index 5, then sets `1 << index` in the record flags. The loader copies flag bit 4 into creation-request bit 8, which makes the unit initializer hide it with a counter source. After creation, the loader also hides it with source 1. All 165 placed units in both Dragon Shire packages carry only `ForcePlacement`, so none is hidden.
- **Galaxy creations.** Galaxy `UnitCreate` starts its request flags at `0x204`. `Construct` replaces them with `0x203`, and bit 9 is then cleared, so creation-request bit 8 is never set. The engine registers only three creation flags: `Construct` 1, `IgnorePlacement` 2 and `IgnoreIslands` 4. The seven script-created opening units, five `LootBannerSconce` camp flags and two `DragonballCaptureBeacon` shrine beacons, pass `c_unitCreateIgnorePlacement`, which also skips the placement query.
- **Scripts.** The 22 pinned 98348 libraries and both map scripts were scanned. The only uses of `c_unitStateHidden`, `libNtve_gf_ShowHideUnit` or `libNtve_gf_ReplaceUnit` are NativeLib's own definitions and the read-only `libNtve_gf_UnitIsHidden`. Nothing calls `libNtve_gf_ReplaceUnit`, and no `UnitSetState` call takes a variable state.

## Remaining conditions

A whole-text rel32 scan finds seven direct hide callers and six unhide callers. Beyond creation, placement and Galaxy, the remaining hide callers are:
- three counter hides inside order or effect handling, at `0xBB8788`, `0xBCBBCF` and `0xBD350C`;
- one source-2 pair at `0xC4ED78`/`0xC4EDB2`, gated on a catalog flag at `+0x168`. It is reached through a handler registered in a 43-slot table during map load.

None of these is shown to act on an opening unit before loop 64, and indirect dispatch outside the scan is not excluded. The result does not give the handles, the create, update and release order, footprint bit 29 for 154 slots, or the loop-64 synchronization value.

```text
python opening_hidden_bit.py EXE STATIC_TEXT LIBRARY_DIR GATEORDER_MAP SEASONED_MARKSMAN_MAP BASELINE_LEDGER --private-output NEW_PRIVATE_LEDGER
```
