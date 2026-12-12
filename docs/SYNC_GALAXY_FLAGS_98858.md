# Two startup settings in the fast synchronization input

The pinned 98348 switch maps Galaxy native 701, `GameSetSpeedLocked`, to the setter at RVA `989F30`. A true argument sets bit 1 of the DWORD at world offset 4. Native 640, `GameTimeOfDayPause`, sets bit 0 via `989A00`. Both preserve unrelated bits. The [receipt](../observations/sync-galaxy-flags-98858.json) checks the string registration, switch case, adapter and flag replacement for eight writers. A separate native caller at `D01FD3` also passes true for the speed lock. That caller's reachability is not assumed.

The map with attackable wells registers `gt_InitializeMap` for map initialization and requests the storm-mod trigger. The current Heroes library's actions lock speed at line 4915 and request the game systems trigger at 4923. The latter request ends in `false`. Its completion before a specific sample is not established. In the Game library, the actions pause the time of day at line 12747. The verifier checks the 22-library closure against the build-98858 catalog. A separate cinematic helper includes an unlock call.

If both actions completed, the [opening option settings](WORLD_STARTUP_FLAGS.md) have applied, the old semantics hold and no later writer changed these bits, then `world_flags & 0x1fb == 3`. Bit 2 remains outside this mask. The world flags are the fourth of five little-endian inputs on the recovered [fast path](SYNC_HISTORY_CADENCE.md).

| Bits toggled with all other inputs fixed | Slot 0 XOR | Serialized vector CRC XOR |
| --- | --- | --- |
| 0 | 0xccaa009e | 0x7f5b97ca |
| 1 | 0x4225077d | 0x66bf2525 |
| Both | 0x8e8f07e3 | 0x19e4b2ef |

Each difference was checked on zero and the 158 other individual basis bits using the PE lookup table and zlib. The serialized vector comprises count 72, slot 0 in big-endian byte order and 71 zero words. These differences precede the frame accumulator and fold. Applying them to a recorded marker directly would be incorrect.

The 98858 unwind metadata gives candidate locations for seven setters. The eighth, `GameSetPauseable`, lacked a unique mapping. The 98858 instruction bodies, the sampled flags, history selection and the actual simulation state remain open. No target synchronization record is generated.

```text
python sync_galaxy_flags_98858.py PE98348 TEXT98348 PE98858 CATALOG98858 LIBRARIES WELLS TEN OUTPUT
```

Use the same catalog, included library directory, custom map and original replay as in [the first-marker study](FIRST_SYNC_STATE_98858.md).
