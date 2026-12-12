# Galaxy registry payloads in primary slot 47

The [slot 47 model](GALAXY_SYNC47_98858.md) now accepts five additional classes. Each occupied slot hashes its seven header bytes, followed by its class-specific fields. The [checker](../galaxy_registry_fields_98858.py) binds 4,335 reference instruction bytes and compares vtable offsets 18, 20, 50 and 68 (hex) against 24 independent matches in the 98858 PE. Only 98348 instructions are verified. See the [receipt](../observations/galaxy-registry-fields-98858.json).

## Object-relative offsets in checksum order

Offsets and RVAs are hexadecimal. Widths in parentheses are decimal byte counts. A range excludes the right endpoint.

| Class | Virtual +68 entry | Fields in checksum order |
|---|---|---|
| 11 player group | ACF750 to AE17A0 | +10 (4) |
| 15 sound | AE9340 to AC55E0 | descriptor at +98 (2), A0..AF (15), B0..C9 (25), CC..D4 (8) |
| 16 sound link | AE8EC0 to 5EC660 | descriptor at +10 (2) |
| 17 string | AE8F00 | presence and conditional hash as established by the earlier study |
| 19 timer | AE9380 to AEDD20 | 10, 14, 11, 12, 13 (one each), 18..24 (12) |
| 22 unit group | AE9400 to AE1860 | +10 (8), +18 count (4), then one DWORD per member via the pointer at +28 |

The two descriptor calls read a halfword at +40 in the supplied pointed-to object, or FFFF for an observed null pointer. A nonzero pointer with no captured descriptor fails. AC5760 consumes the inner sound, including two DWORDs via 2D71A0. The virtual method writes the signed byte at C8 back as a DWORD. The timer has the same side effect at 14. Only the low byte contributes to the CRC. `after_hash` returns the changed bytes separately. `capture` accepts only snapshot data, with no process reads. The caller must bind the catalog and array lookups to that snapshot.

## Immediate constructor results

PlayerGroupEmpty calls +50 and clears its mask. TimerCreate uses C29B30 and +50 at AEE690, writing 00000100 to +10, 1 to the QWORD at +14 and zero to the QWORD at +1C. It appends the handle at +8 to the timer list. Its checksum bytes start with 00 01 01 00 00. UnitGroupEmpty has a no-op +50. Fresh construction clears the QWORD and count at AE3260. For a cached group, release at AE4410 calls AE7090, which clears +10 and uses 6E4360 to clear the count before returning it to the cache. No timer or group lifetime after that point is inferred.

The [ordered initialization](GALAXY_INTERLEAVING_98858.md) contains 358 empty player groups, 713 newly created timers and 747 empty unit groups. Concatenating only their immediate bodies gives 22,517 bytes with CRC32 72D760A5. The PE table recurrence agrees with zlib. This experiment excludes the 288 conditional links, other classes, intervening operations and registry headers. It does not set the synchronization word. Existing application state, callback writes, thread scheduling and unresolved object classes are still required.

```text
python galaxy_registry_fields_98858.py PE98348 TEXT98348 PE98858 MEMBERS CATALOG ADAPTED_MAP
python -m unittest test_galaxy_registry_fields_98858 test_galaxy_sync47_98858
```
