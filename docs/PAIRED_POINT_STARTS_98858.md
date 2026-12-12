# Collapsing a point update and state 2 to one candidate order

The [25,038-input baseline](CHECKPOINT_25038_98858.md) stays unchanged. This branch tests a historical compression hypothesis. A point update followed immediately by an activation may encode what a modern client would write as a single order. A retained 104/103 pair alone would reference an object with [no recorded creator](COMMAND_MANAGER_LOOKUP.md).

## Evidence and limits

* In [33 legacy recordings](LEGACY_RESET_HISTORY_98858.md), consecutive orders for a player never repeat the full descriptor across 148,765 intervals without a manager reset. All 18 exceptions occur across a leave, rejoin and reset. In 1,153 point starts with a later same-key order, the later descriptor agrees with the preceding ordinary one. The key may return with a [different target](RETURNING_ORDERS_98858.md).
* In [the 98348 producer](COMMAND_TARGET_WRITER_98858.md), point updates and full orders serialize the target at the same object offset using the same routine. A manager transition can follow an update in the same pass. These findings support retaining the actual update coordinates. The 41810 producer has yet to be verified.
* The missing-order cases have no original event 27 to compare. The hypothesis assumes the previous descriptor still applies and a full order can replace those two frames at their recorded tick. Neither that dispatch decision nor its simulated effects follow from byte inversion.

## Exact transformation

Traverse events in physical order for each wire user, retaining 25, 27, 28, 29 and 101 through 105. Invalidate the prior order at 25, 101 or 102. Require a keyless state-zero close at least one loop before the pair with no intervening retained event. The nearest prior type 27 must be represented in the baseline. Require an implicit point or unit target with flags 0x100108 and no ability, group, other unit or vector. Its modern descriptor is checked against the baseline. Never copy its target.

The pair comprises globally consecutive ordinals with matching loop, player and nonzero key. The key must be one greater than this user's preceding maximum among events 27, 103, 104 and 105 and must occur exactly twice in that entire history. Use the update's exact X, Y and Z, the pair's key, loop and player, and the previous order's mapped descriptor in the candidate 27. The two source ordinals share one destination. Inversion expands the candidate to 104 with its target and 103 with state 2. Both regain the key. Physical replay comparison also uses their original incoming tick deltas.

Of the 10,508 eligible-shaped pairs, 13 have another use of the key, 38 have another descriptor, 1,771 lack a projected prior order, 211 fail the key increment and 188 fail the close boundary. Exclusions are sequential. The [candidate](../observations/paired-point-starts-98858.json) contains 8,287 orders supported by 986 preceding order ordinals. The [independent reverse walk](../observations/audit-paired-point-starts-98858.json) reproduces the 165,742-byte order stream and inverts 16,574 original frames totaling 190,601 bytes. It rejects 17 mutations.

Use the original and the GateOrder and AttackableWells copies checked in [the earlier projection](GAP_ORDERS_98858.md). The ledger uses the first ordinal of the pair. Each link has update ordinal, manager ordinal, prior order ordinal, key, wire user and loop. The generator refuses an existing output.

```text
python paired_point_starts_98858.py TEN INPUTS25038 GATE WELLS PAIRS
python audit_paired_point_starts_98858.py TEN INPUTS25038 PAIRS
```
