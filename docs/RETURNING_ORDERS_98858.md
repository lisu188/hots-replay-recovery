# Which order returns after a nonzero manager event?

[Audit](../returning_orders_98858.py) · [Aggregate counts](../observations/returning-orders-98858.json) · [Descriptor evidence](COMMAND_DESCRIPTOR_HISTORY_98858.md)

For each wire user, retain events 27, 103, 104 and 105 in physical order. A manager window starts at a keyed state 1 or 2 with a later event 27 on the same key K and ends at the **first** such order. Count each qualifying manager once. An order window runs between consecutive orders on K, so three orders give two windows. The two populations can include the same match and key.

Across the 33 historical recordings through 65006, all 2,060 qualifying managers have state 2. None has an earlier order on K. In 1,895 cases the only prior record on K is the immediately preceding point or unit update at the same loop. The other 165 have no prior record on K. No intervening event uses K. After the returning order, 228 windows have at least one more order on K. No other event type follows on K. The remaining 1,832 have just one returning order, as counted in the descriptor study.

| Recordings | Manager windows | Paired updates | Changed paired targets | Further orders on K | Order windows |
|---|---:|---:|---:|---:|---:|
| TEN | 40 | 39 | 27 | 0 | 43 |
| 23 other 41810 | 1,260 | 1,161 | 864 | 104 | 2,231 |
| 6 at 42178 | 350 | 328 | 260 | 25 | 796 |
| 47479 | 27 | 18 | 15 | 0 | 24 |
| 59799 | 278 | 253 | 247 | 59 | 201 |
| 65006 | 105 | 96 | 94 | 40 | 225 |
| 66488 | 0 | 0 | 0 | 0 | 381 |
| 68509 and 75589 | 0 | 0 | 0 | 0 | 0 |

All 2,060 historical manager windows contain a different-key order. Four contain more than one. In every case the last interposed order differs in descriptor from the returning order, which exactly restores the descriptor preceding the manager. All 3,520 historical order windows show the same pattern relative to their opening order. Two manager windows and six order windows have different intervening descriptors despite equal flag words. The descriptor includes flags, full ability, other unit, unit group and vector.

## Target evidence

Target equality requires the same type and complete payload. TEN has 13 changed points, nine changed snapshots of the same unit, three changed unit tags, two unit-to-point changes and 12 identical unit records. All 40 windows contain one other order. Its key is K+1 in 39 windows.

Among the 27 changed TEN pairs, three contain a state-zero close, 15 contain an unkeyed target update and ten contain neither. One contains both. None of the 27 returning targets matches any intervening unkeyed update or the next explicit update for that user. Among the 12 unchanged pairs, three match an intervening unkeyed update and 11 match the next explicit update, always on another key.

Across historical recordings, 1,507 pairs change target. Of 987 with intervening unkeyed updates, 40 match at least one. Of 1,505 with a later explicit update, 38 match the first one. These counts compare the returning order against other target records. They do not measure equality to an unrecorded creator.

For a narrower comparison, the `clean_` counters require K to start with the paired update or first order, one intervening order on K+1 and no other intervening event or further order on K. Even here 210 of 222 point updates differ from the returning order. With a recorded opening order, 221 of 246 initial point targets differ from the returning order. TEN contains four changed points in each comparison. This demonstrates that target changes after an interruption can occur with a directly observed first order.

In 66488 all 381 consecutive same-key order pairs retain their descriptors. Only 133 have an interposed order. Of those, 85 also have an explicit update on K after the last interposed order. The earlier pattern therefore cannot be assumed across the transition. These observations support descriptor reuse and leave the exact original targeting and creation operations unresolved. No replay events are added.

## Reproduction

Use the same TEN replay, private manifest, public fixture directory and pinned reference receipts as the descriptor study. The audit checks all 36 distinct game-member fingerprints and complete bit consumption. Omitted counters are zero.

```text
python returning_orders_98858.py TEN CONTROLS_JSON PUBLIC_FIXTURE_DIRECTORY --workers 4
python -m unittest test_returning_orders_98858
```
