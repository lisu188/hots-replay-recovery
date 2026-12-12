# Which world word goes into the fast checksum?

[Verifier](../world_header_98858.py) · [Results](../observations/world-header-98858.json) · [History selection](SYNC_HISTORY_CADENCE.md) · [First measurement](FIRST_SYNC_STATE_98858.md)

The first four bytes in the examined world save stream come from a separate global at RVA `0x2f3d130`. The third 32-bit operand of the fast checksum comes from the first field of the world object. Reading the first word of the stream cannot establish this operand.

## Static evidence from 98348

The verifier checks the length and SHA-256 of both the original 53,573,840-byte PE and the 36,581,376-byte derived static text before checking code ranges. Addresses below are RVAs in this build. IDA was used for static inspection only.

* The allocation request at `0x97db59` is for 0x310 bytes. On success the constructor at `0x977910` sets the first word to 0xffffffff and clears the following two words. The reset at `0x9873de` repeats these writes. The pointer stored at `0x34f01d0` uses an XOR on the low half and modular addition on the high half. The restore, save, getter, reset and fast paths recover it with the same two global keys and the inverse high-half adjustment.
* The restore routine at `0x975cf0` reads four bytes and, on success, writes them to the global at `0x975d16`. The save routine at `0x976320` reads the same global at `0x97632f`. The tick path writes this location at `0x983ca8` and the full vector routine reads it at `0x975559`. Both stream paths next address offsets 4, 8, 12 and 16 of the world, then delegate offset 20 to separate helpers. The paired prefix skips offset zero.
* The getter at `0x9795f0` returns the first world word. Its callers at `0xdb9d14` and `0xdba022` store the result at offset 0x9c in their destination records. The fast path reads the first word directly at `0x985d70`, followed by the flags at `0x985db9`.

## Consequence for offline validation

The table shows synthetic XOR differences relative to a first word of 0xffffffff, holding the other four operands fixed. The first column describes deliberately substituted test values. The last column covers the 289 serialized bytes before any outer frame operations.

| Replacement | Slot 0 XOR | Counted vector CRC-32 XOR |
|---:|---|---|
| 0 | 842a3990 | 6e7105a4 |
| 64 | b4498e60 | 7946d06d |

The verifier checks each difference with all other operands zero, all bits set, and each of the 128 other bits set individually. A separate bitwise CRC implementation checks a mixed tuple. The ten altered instruction cases are rejected.

These comparisons do not establish which writes may occur through other aliases, the sampled TEN word, the selected history record or the behavior of build 98858. No target synchronization record is generated.

Run `python world_header_98858.py PE_98348 STATIC_TEXT_98348`. Set `HOTS_98348_PE` and `HOTS_98348_TEXT` to those paths for the optional local binary checks in `python -m unittest test_world_header_98858`.
