# Trigger and timer checksum in primary slot 43

The [offline model](../galaxy_sync43_98858.py) accepts an ordered snapshot and emits the input bytes for one CRC. The [static receipt](../observations/galaxy-sync43-98858.json) checks 6,792 bytes of reference instructions and jump data, 18 target neighborhoods and six event vtable entries. The reference is 98348. The neighborhoods and pointers provide structural evidence for 98858. Target instruction equivalence, the TEN snapshot and the target checksum remain unresolved.

## Input order

In the reference, 970CC6 calls ABF0D0 with the CRC state initialized to FFFFFFFF. The complemented result goes to +B4 in the vector whose first word is at +8. Multi-byte scalars are little endian. Offsets and addresses below are hexadecimal RVAs or structure offsets.

1. ABF0D0 counts active event links at 3674978, then visits them again in list order. It follows +8 links, handles tag bits with AC1200 and AC11E0, and subtracts the offset at link +10 to find the owner. Supply the resulting ordered tuple. The DWORD count precedes its encoded events.
2. AEE0F0 adds the DWORD timer count at 2F72670 and the DWORD array at 2F72680 in its existing order via 2D71A0. Creation appends at AEE690 and release reaches AEE780 to erase a matching element. This list is separate from the [per-object timer payload](GALAXY_REGISTRY_FIELDS_98858.md) in slot 47.
3. ABDF30 consumes limit and extent at 3673D40 and 3673D44. Slots are addressed in blocks of 12 with 320-byte stride. Each supplies a DWORD tag and two halfwords. A slot contributes a body exactly when its index is below the limit and equals the tag shifted right by 20. The thread table in [slot 47](GALAXY_SYNC47_98858.md) uses 21. The final 20 bytes come from the table at 2F71858 in the same permuted field order as the thread trailer.
4. ABE360 processes an active trigger inline after its header. It takes DWORDs at +8, +C, +10 and +14, hashes the name at +18 via 2826D0, takes the compiled index at +120 and emits the subscription count at +128 with events in the order of the array at +138. AC2410 writes the callback lookup result. A source ordinal cannot stand in for it. Active-list order and each subscription array must be supplied separately.

## Event records

A36430 encodes a known null as FF. An object contributes one type byte from virtual +20 and its body from virtual +18. Unresolved event types fail. The three supported factory cases are checked against the data tables in both executables.

| Type | Reference constructor path | Body |
| --- | --- | --- |
| 0 | ACF2F0 to A38BF0 via ACF40E | A3CA30 adds a second zero byte for map initialization |
| 4 | 20DC3C0 to A38BF0 via 20DC4F9 | BFB080 hashes the interned name and an optional property table |
| 40 | C2AF00 to A38BF0 via C2B019 | BFAA60 hashes the timer handle at +20 and listener DWORD at +24 |

BF7C10 encodes property-table presence as a DWORD. A present table supplies its count, word at +20 and ordered entries. BF7DA0 hashes each string, the low byte at +14, then DWORDs at +10 and +18. Supply the actual traversal order. The model emits checksum bytes only. It does not simulate table resizing or signed writeback at +14.

## What the adapted source fixes

All 1,202 direct callback names have distinct hashes. Concatenating only those DWORDs in source order produces CRC32 32F85C4A under both the pinned table and zlib. Four map initialization hooks are at zero-based source positions 121, 1051, 1172 and 1194. The [301 timer subscriptions](TIMER_REGISTRATION_98858.md) span 65 callbacks. No compiled index, live handle or actual listener state is derived from these counts. The source-order CRC omits all other fields and never enters a TEN checkpoint.

```text
python galaxy_sync43_98858.py PE98348 TEXT98348 PE98858 MEMBERS CATALOG ADAPTED_MAP observations
python -m unittest test_galaxy_sync43_98858
```
