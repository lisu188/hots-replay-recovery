# Static Galaxy literal cache

The [startup constants](GALAXY_CONSTANT_SLOTS_98858.md) and string literals follow different allocation paths. The [checker](../galaxy_literal_cache_98858.py) verifies 2,858 bytes of disjoint code and a 572-byte table in the pinned 98348 text. It checks the emitter vtable against both PE images. The seven 98858 RVAs in the [receipt](../observations/galaxy-literal-cache-98858.json) are unwind matches. They do not prove instruction equivalence.

## Representation and lifetime

All instruction addresses are 98348 RVAs. At `20188DA` the parser constructs a node with vtable `29B4290`. It requests eight bytes at `200FE40` and appends the value plus terminator at `2010340`. Both check the new extent is strictly below 0x300000. The data arena starts at `3D0C920`. Relative to the resulting text offset, -8 contains the previous text offset and -4 initially holds zero. The head at `4020924` changes after a successful append. This ordinary path advances the cursor even for equal strings.

Node vtable +8 selects `1FE9630`. It tests the first character, emitting opcode 1 for an empty value and opcode 3 with a little-endian 24-bit offset for a nonempty one. Dispatch reads a byte at `1FF9527`, checks it against 142 and uses the table at `200AA90`. The table has eight handlers using the cache. Byte indices below count the opcode as byte zero.

| Opcode | Literal offset begins at byte | Creation call |
| --- | --- | --- |
| 3 | 1 | 1FF966B |
| 78, 79 | 3 | 2009E34, 2009EEE |
| 114, 118 | 3, 5 respectively | 1FFA777, 1FFA8BE |
| 125 | 3 | 1FF96F6 |
| 126 | 1 and 4 | 1FF978B and 1FF97CD |
| 132 | 4 | 200A5BD |

Each hit skips the class 17 creation call. On a miss the VM calls `1FF6B50`, checks the error state through `1FF65A0`, increments the cache reference and writes a full handle at -4. The ordinary push at `1FF96B1` also increments the stack reference. The teardown at `1FF49AC` follows the linked list in reverse compilation order, skipping zero handles. It decrements each cache reference and calls `1FF71B0` only at zero. The harness returns that traversal order. It never assumes the absence of other references.

## Impact on sound reconstruction

The adapted map has 1,202 different callback names in direct trigger creation calls. Other literal arguments in those same functions add 731 occurrences, including four empty values. Trigger identifiers have a separate pool. Their nonempty name arguments can still occupy ordinary slots. The model uses a synthetic arena starting at 1 solely to exercise the representation. It checks zero allocations on append, one allocation per first nonempty touch, stable handles on a second pass and the exact teardown order.

Assume the 4,214 prior references remain live, the indicated sites are reached before the sound under normal startup, and no restoration or reset intervenes. Each row makes a different assumption about the emitted and used sites. The rows are alternatives.

| Conditional model | New boxes | Live together | Next never-used slot at least |
| --- | ---: | ---: | ---: |
| Callback names alone | 1,202 | 5,416 | 5,418 |
| One site per distinct nonempty value | 1,806 | 6,020 | 6,022 |
| Separate site per nonempty occurrence | 1,929 | 6,143 | 6,145 |

The distinct-value case explores possible sharing. The observed append path itself shows no deduplication. No claim is made about optimization, unvisited sites, allocation order outside these calls, snapshots or the actual free list. These are conditional counts, never replacements for TEN's sound handle. Input 33 at loop 68 remains open. Zero synchronization values were inferred.

```text
python galaxy_literal_cache_98858.py PE98348 TEXT98348 PE98858 MEMBERS CATALOG ADAPTED_MAP TEN
python -m unittest test_galaxy_literal_cache_98858 test_galaxy_constant_slots_98858
```
