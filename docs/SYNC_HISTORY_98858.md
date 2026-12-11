# Inherited state across the first synchronization markers

The original TEN replay and five authentic Dragon Shire recordings from build 98858 contain folded type-2 markers at loops 64, 128, 192, 256 and 320. None of these markers carries its simulation vector. Across the five current recordings, **no pair of four-marker sequences** can be explained by changing only the starting 32-bit accumulator, the projected recorded command inputs, and a constant contribution per 64-frame interval under the model below. [Reproduction results](../observations/sync-history-98858.json)

## What survives from earlier frames

The recovered 98348 context hashes the previous accumulator as four little-endian bytes. It then hashes a four-byte queue count, ten bytes per queued node, and three 16-byte lookup spans. The publisher combines the serialized vector CRC with this register and advances it another four bytes. Consider two runs with equal subsequent operands and an isolated difference in the incoming accumulator. A frame shifts that difference by **60 + 10q bytes** under the linear part of CRC-32, where q is the number of nodes at the checksum read. The shift depends only on total queue occupancy over the intervening publications. Queue contents and their order still affect the absolute checksum.

On the 98348 tick path the mode-4 gate checks the class-2 queue at `0x132dcec`. A nonempty queue re-enters the dispatch loop. The exit to publication at `0x132dcfb` requires this queue to have tested empty in mode 4. Under a stable mode 4, with no refill from callbacks or another writer between that gate and the read at `0x131cf30`, q is zero. Empty at the gate and empty at the later CRC read are distinct conditions. Context mode 4 here is separate from the world sampling mode used by the vector builder. The old instructions provide the semantics. Five matching unwind neighborhoods in the original 98858 image identify candidate locations for the gate, drain, context hash, queue hash and final mix. [Current native metadata](DISPATCH_LAYOUT_98858.md)

For 64 consecutive ordinary publications at q = 0, the inherited-state difference advances by 3,840 bytes. With other contributions held equal, a folded marker supplies 16 independent bits about this difference. Two consecutive markers supply 30, leaving four possible differences for any compatible pair. Three supply all 32. This describes the relative state carried from the first observed marker. It does not identify the underlying pregame vector, initial selector, or TEN's target value. The verifier checks 160 one-bit differential cases over queue lengths 0, 1, 2, 5 and 13.

## Independent recording test

The five current observer-free recordings have the same six ordered resource handles and the same map and mod words. The verifier decoded and re-encoded all **8,615 physical game frames** through loop 320. It derives the initial user mapping for each recording from its lobby and tracker, and hashes every physical game input once at its recorded loop in file order. It also reproduces each complete synchronization member byte for byte.

The test subtracts the contribution of that specific dispatch model by XOR. In the 98348 field order the per-frame shift for the dispatch-register difference is 64 bytes when q = 0. For every pair, allow an arbitrary 32-bit state difference at loop 64 and an arbitrary constant 32-bit contribution on each later 64-publication interval. The latter also covers a recurring constant per-frame difference when the propagation is fixed. The test asks whether **any** choices can reproduce the observed differences.

| Markers through loop | Rank for an inherited state alone | Rank with the extra constant | Compatible stock pairs out of 10 |
|---:|---:|---:|---:|
| 64 | 16 | 16 | 10 |
| 128 | 30 | 32 | 10 |
| 192 | 32 | 46 | 3 |
| 256 | 32 | 48 | 0 |
| 320 | 32 | 48 | 0 |

Thus a changing contribution is required under the stated model, even allowing a different initial state and constant for each pair. The comparison cannot distinguish a different dispatch admission or timing, queue refill, or time-varying simulation input. The original TEN archive supplies the observed marker cadence only. The test uses no recorded CRC as a proposed TEN value.

## Which zero-history hypothesis is excluded

For the recovered full builder, slot 68 hashes the four bytes of the hero leader panel scalar. The clean native initial value is 1. Its two resets write 1 and its setter writes a zero-extended byte. All 256 byte values give nonzero DWORD CRCs, including both legitimate Boolean settings. Therefore no sequence of these operations can produce 72 all-zero words through the full builder, regardless of which scripts operate the switch. Slots 1 and 68 each hash one DWORD. The only possible four-byte little-endian scalar with CRC zero is `0x6dd90a9d`, so both scalar inputs would have to equal it for an all-zero full vector even to be possible. The old panel stream reader copies four raw bytes with no normalization, and a separately hydrated vector can bypass this builder. Fast mode clears slot 68 and allows an all-zero vector if its independent slot 0 also hashes to zero. A freshly allocated vector is zero before the full builder runs. [Panel producer and resets](SCRIPT_SYNC_WORDS.md) · [History selection](REPLAY_HISTORY_SELECTION.md)

The mod checksum and the gameplay publisher both consume the canonical counted vector. For an isolated replacement of that vector at one publication, with the same remaining frame inputs, the XOR difference of its two hypothetical mod checksums equals the XOR difference in the final 32-bit gameplay state. Both advance the serialized CRC difference by four bytes. This equivalence applies to the same candidate vectors passed explicitly to both consumers. The mod selector and the gameplay selector can refer to different entries. The actual history at TEN's loop 64 and all its target checks remain unresolved.

Run the verifier with the repository and protocol dependencies on the Python path. The arguments are the original 98348 PE, pinned 98348 static reference, original 98858 PE, original TEN replay and the five pinned 98858 Dragon recordings. It reads the archives and prints aggregate measurements and input hashes.

```sh
python sync_history_98858.py PE_98348 STATIC_98348 PE_98858 ORIGINAL_TEN DRAGON_1 DRAGON_2 DRAGON_3 DRAGON_4 DRAGON_5
```
