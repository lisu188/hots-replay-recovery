# Point updates across explicit orders

The [26,517-row checkpoint](CHECKPOINT_26517_98858.md) supplies the initial ordinary
order in each of 29 intervals. The [projection](../observations/interrupted-aim-98858.json)
adds 84 point updates and 27 recorded state-zero closes. It reproduces 33 existing
updates exactly and omits those duplicates. The two remaining intervals end with an
explicit ability. They contribute 54 new points and no invented close.

## What qualifies

Use the same per-user event filter as [bounded aim](BOUNDED_AIM_98858.md).
Since the preceding close, require at least one explicit ability with original flags
`0x100` or `0x200100`. The only other allowed events in this prefix are globally
adjacent 104/105 and state-one pairs after an ability, sharing a fresh unique key
and tick. The [descriptor history](COMMAND_DESCRIPTOR_HISTORY_98858.md) records
1,030 and 408 state-one cases for these two flags in TEN. This restriction lets
us test shorter gaps than [two-loop aim](TWO_LOOP_AIM_98858.md).

Require a projected ordinary point or unit issue with a fresh, unique key K,
then consecutive physically keyless 104s. Preserve earlier projections and require
no other uses of K. Check the original and mapped target, actor lifetime and
selection, ownership, revive conflicts, terrain, and every source frame. Across
117 points the smallest squared XY change was 67,106, above 65,536. The stored Z
values differ from the terrain by −16 to +178 and remain unchanged.

* With a physical keyless close, accept a unique following order K+1 or the
  previously defined state-two boundary K+1, bare or paired. State two only
  bounds the interval. Its original command remains unresolved.
* Without a close, require the next event to be a projected explicit ability
  with those same non-hold flags and unique K+1. Retain the physical order
  when the last 104 and next ability share a tick. The private anchor records
  a null close ordinal.

## Masked controls

The [control study](../observations/interrupted-aim-controls-98858.json) uses 71
recordings of builds 98785 and 98858 plus 66488, 67679, 68509 and 75589. Hide all
update and close keys before choosing the interval. Use ordinary physical orders
with unique keys K and K+1 as boundaries. For the explicit prefix the corresponding
flags are `0x100` and `0x100100`. No gap minimum applies.

| Initial target and end | Intervals | Points | Labelled closes | Longest run |
|---|---:|---:|---:|---:|
| Point, close | 65,490 | 248,539 | 64,912 | 555 |
| Unit, close | 2,437 | 4,062 | 2,404 | 40 |
| Point, interruption | 2,953 | 45,368 | 0 | 309 |
| Unit, interruption | 100 | 291 | 0 | 16 |

All 298,260 point keys and 67,316 available close keys matched K. Build 66488
omits 611 close keys in this subset. The analogous closed intervals starting
directly after a close with no intervening explicit order yielded 79 wrong
points and six wrong closes. They are excluded here. This study tests a modern
analogue of the attribution. It cannot verify the historical state-one and
state-two substitutions independently.

**Longest interruption.** TEN issue #52342 has 53 point updates before the
next explicit ability. This exceeds the longest run of 16 for a unit issue
with the same prefix. Across all prefixes the 850 interrupted unit intervals
have 2,863 correctly predicted points, including one run of 187. Attribution
of these 53 points extrapolates beyond the narrow group. The other interrupted
issue already had its first update in the parent and adds one point.

## Reproduction

Use the pinned control lists from the bounded study, the historical archive,
both map packages, the life intervals and the exact parent projection. Supply
fresh paths for the control file and output directory.

```text
python interrupted_aim_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json PUBLIC HANAMURA CONTROLS --workers 3
python interrupted_aim_98858.py TEN GATE WELLS INTERVALS INPUTS26517 CONTROLS FRESH
python audit_interrupted_aim_98858.py TEN GATE WELLS INTERVALS INPUTS26517 FRESH
python -m unittest test_interrupted_aim_98858
```

Two emissions agree on all four files. The [reverse audit](../observations/audit-interrupted-aim-98858.json)
starts at K+1, reconstructs the stream, ledger and anchors, and rejects ten
mutations. Seven synthetic tests cover selection and failure cases. Simulation,
synchronization and native playback remain unverified.
