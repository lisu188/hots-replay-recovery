# Full vector slot 47 and script object lifetimes

The [verifier](../galaxy_sync47_98858.py) reconstructs the input to one CRC on the stable, enabled mode-0 path. Its [receipt](../observations/galaxy-sync47-98858.json) leaves the value for TEN unset. The 308 original markers do not carry the full state. The [history selection](SYNC_HISTORY_98858.md) and 98858 instructions remain open.

## Native evidence

All addresses are RVAs from the length- and SHA-256-pinned 98348 text. The check covers 9,649 bytes in 29 ranges, including the 48-byte tail dispatch table of the string hash. Static IDA instruction exports were compared with the separate text capture. The 4,096-byte CRC table at 2648210 matches the 98858 table at 264B210. Thirteen unique unwind neighborhoods identify candidates on 98858. The pointer at string vtable +68 (hex) independently selects the corresponding trampoline in each PE.

The outer builder stores the result of the mode comparison at [RBP-5], four bytes above the CRC accumulator at [RBP-9], and calls 9707A0 at 987DFE. In mode 0 the flag is 1. Starting at 970B98 the primary builder seeds FFFFFFFF, calls 1FF1650, complements the DWORD and writes it at +C4. The [vector begins at +8](SYNC_VECTOR_SOURCE.md), so this is zero-based slot 47. The preceding slot 46 holds the [loader checksum](SCRIPT_SYNC_WORDS.md). A script file digest cannot determine slot 47.

## Byte sequence

All scalar widths below are in bytes and all multibyte scalars are little-endian. The model requires supplied state, with no reset, mutation of lengths, restoration or enable change during the read.

1. At 1FF1650, append the four-byte bytecode extent and bytes from 3B8C920, then the four-byte data extent and bytes from 3D0C920. Append the four-byte literal head at 4020924. Thus the words cached at [text offset minus four](GALAXY_LITERAL_CACHE_98858.md) enter the CRC.
2. The current thread handle comes from 4020940 indexed by the DWORD at 402096C. Lookup 1FF8F40 requires a matching 21-bit-generation handle. Append the extent excluding the final four bytes, then all used data stack bytes including those four. Repeat for the reference stack, with two extra bytes. The two buffer bases are 400C920 and 401C920. An absent thread still contributes zero logical extents and four and two bytes from those bases. The caller must supply those bytes. Then 1FF13F0 consumes eight DWORDs from 4020940.
3. At 1FF75B0 append the two DWORDs at 4120998 and 412099C. Iterate to the second bound using blocks of 42 records, stride 96. Each entry contributes +10 (4), +14 (2) and +16 (2). Below the first bound, if the high 11 bits match the index, 1FF79E0 consumes five DWORDs from +18, a halfword at +2C, a DWORD at +30, two optional buffers and the DWORDs at +58 and +5C. A one-byte presence flag precedes each buffer. Only a nonnull, nonempty buffer adds its four-byte count and contents. The final 20 bytes come from the table at 2FA7248 in **checksum order**. Use `trailer_fields` on memory order. The offsets are 00, 08, 0C, 02, 0E, 04, 10, 06, 12. Offset 08 is a DWORD and the rest are halfwords.
4. At 1FF5DB0 append registry DWORDs +10000C, +100004 and +100000. For each slot from 2 up to the exclusive +100004 bound append generation, link and reference count (two bytes each) and class (one byte). Include free entries. For a live object the virtual +68 method can append more bytes. The verifier supports cleared slots, ordinary string boxes and [five more live classes](GALAXY_REGISTRY_FIELDS_98858.md). Unsupported classes raise an error. Timer list order also contributes separately to [slot 43](GALAXY_SYNC43_98858.md). For class 17, AE8F00 leads to 1FF5FC0 then 2D2470. Hash one byte for inner pointer presence and, if present, its DWORD at +10. For the ordinary string path 1FF6BA9 and 2D3100 this is the seeded hash of the string. The 2,396 registrations give 2,187 distinct payloads. The payload-only digest omits registry headers, indices and interleaving and is never substituted for the vector word.
5. The enabled tail at 1FE60D0 visits buckets in order. 1FE57F0 consumes the bucket count and +20 DWORD. For each node in native chain order, 1FE5250 takes the name hash, DWORD at +68, two length-prefixed strings **including** their terminators, four DWORDs at +0, a counted halfword array at +10 and three DWORDs at +30. Finally the tail appends the number of records at 2FA70B0 and the hash of each string in the 88-hex-stride array. Hash helper 2826D0 with argument 1 selects seed 18273645.

## Checks and limits

Two synthetic inputs keep the same slots, reference counts and text values. Swapping only the two first-use handles changes bytes 21 and 37 in a 175-byte fixture. CRC32 changes from 01BC46CC to EABE698F. The PE table recurrence agrees with the independent zlib implementation on both and on every isolated string payload. The fixture isolates cache order. It does not characterize an actual startup snapshot.

```text
python galaxy_sync47_98858.py PE98348 TEXT98348 PE98858 TEN
python -m unittest test_galaxy_sync47_98858
```

Recover the remaining live class methods before supplying a mixed registry. Actual VM buffers, thread and bucket order, effective history path and the rest of the simulation vector are still required. No folded marker was altered, calculated for TEN or accepted as a full vector.
