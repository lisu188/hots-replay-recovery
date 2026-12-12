# Galaxy callback indices from a supplied function table

The [model](../galaxy_callback_rank_98858.py) connects the function records in [slot 47](GALAXY_SYNC47_98858.md) to the callback field in [slot 43](GALAXY_SYNC43_98858.md). It requires the complete function table in its original bucket traversal order at index construction. It cannot derive TEN indices from a list of source declarations alone. The strict `bind_snapshot` entry point also checks that all emitted symbol positions agree, allowing the observed synthetic initializer at offset 4.

## Lookup and naming

All RVAs here refer to 98348. The [static receipt](../observations/galaxy-callback-rank-98858.json) checks 14,200 bytes from the hash-pinned reference disassembly, 23 matching target neighborhoods, a relocated method pointer and equal data in the two PEs. The 98858 instructions remain unverified.

* AC242F calls 1FECE20 and stores the result at trigger +120. A name is hashed using seed 18273645. Table 2FA70C8 uses 1FF05B0 to select bucket hash AND (capacity − 1). The node at +70 points back to its owner by subtracting the link offset at 2FA7180. Search compares the DWORD at +68, the lengths and the bytes at +58 using the inline or external string layout. The byte comparison at 1A2B860 has a fallback through 2816D0 with argument 1 to 19D8140. For the supported nonempty names without embedded zeros this is exact equality. Equal hashes alone are insufficient. Success returns DWORD +50. A null name or miss yields FFFFFFFF. Binding an unresolved trigger fails.
* 1FF0040 and 1FECCA0 use the bare name for scope FFFFFFFF. Other scopes append the observed separator at 2667058 and unsigned decimal digits via 280B90. This matches the name field, first C string and first tail word of a supported slot 47 record. The ordinary trigger lookup does not append a scope.
* In the nonempty-table path, 1FEBDD5 looks for `$GIStackInit#0`. The construction branch on a miss assigns offset 4. A supplied complete snapshot for this path must already include the resulting record. The model never inserts one into an incomplete capture.

## How +50 is produced

1. Parser handlers at 2016A17 and 2016A2D append non-null nodes to two separate arrays through 1FF2100 and 1FF20E0. The loop beginning at 1FF26B0 visits the first in ascending order, 1FEC350 emits opcode 44 hex, and 1FF27A0 visits the other. The node at 201746B selects vtable 29B4138. Entry +10 reaches 1FEA660, whose call at 1FEA6C2 registers a function before its body. The emitted marker is stored in the function record at +78.
2. 1FF2B2D runs a transformation pass before 1FEC590. At 1FF0730 the byte cursor starts at 4. Nodes write the current cursor at +14. Only type zero advances by the byte length indexed by the opcode at +8. The 143 lengths at 2FA6FF0 match those at 2FA9FF0 in 98858. Pass already optimized nodes to `offsets`, excluding removed fallthrough jumps and all non-emitting nodes except entry markers. The loop at 1FF0900 copies each marker's +14 to record +8.
3. 1FEBD20 builds the index only if its cached count is zero. It walks the hash table in bucket and chain order and inserts pointers by **signed** DWORD +8. The search at 1FEC190 stops at the first equal midpoint and inserts immediately after it. Equal positions can change the result of a stable sort. The loop at 1FEC321 writes the zero-based slot to record +50. The table restore path also calls 1FEBD20 at 1FE6387. A later snapshot with a changed chain order is insufficient for ties.
4. Type-four relocation at 1FEC5FF uses the qualified symbol and rejects unresolved position FFFFFFFE. For opcode 2 it searches by position and adds the 2016 returned at 200E730. The reverse dispatch at 1FED320 subtracts this bias for script functions. Trigger +120 receives the unbiased name lookup. With equal positions even the two unadjusted lookups can differ.

## Reproduction and limits

```text
python galaxy_callback_rank_98858.py PE98348 TEXT98348 PE98858 MEMBERS CATALOG ADAPTED_MAP
python -m unittest test_galaxy_callback_rank_98858
```

The [source inventory](GALAXY_CALLABLES_98858.md) has 4,605 distinct definitions. All bare names have distinct full hashes. Only 1,045 distinct low-12-bit buckets cover the 1,202 direct callbacks. The callback name digest matches the separate slot 43 study. For 1,018 direct names the ordinal among all distinct first declarations differs from the ordinal among definitions. These are comparison cohorts only.

The tests cover a real full-hash collision between two synthetic identifiers, signed keys, tied positions, name scope, native bias, missing records and a two-function example crossing both slots. Exact included code generation, optimization, extra compiler symbols, active table order and the full TEN program are still unresolved. No script index, checksum or input from these experiments is promoted to the conversion.
