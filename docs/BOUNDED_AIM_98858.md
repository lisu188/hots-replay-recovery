# Point orders followed by a single uninterrupted series of aim changes

The [26,125-event baseline](CHECKPOINT_26125_98858.md) gains 138 point updates and 28 closes. All 166 additions change only the missing sequence. Their issuers are already present. The [generator](../bounded_aim_98858.py) checks a physical order on either side or [a fresh state-two marker](ORDINARY_CLOSURES_98858.md) on the right. It emits no event for that marker.

## A wrong close and its consequence

The [first comparison](../observations/bounded-aim-controls-98858.json) masks every update and manager key. Require a gap of at least three loops before an ordinary point issue K, then only point updates, a close and the next unique issue K+1. Both keys must be fresh. For positive right gaps, all 945,588 points match K. One close disagrees.

In recording 23a579ac on 98785, order 68,462 uses flags 0x80100 on key 2166. Order 68,471 uses flags 0x100100 on 2167. After three loops, ordinary point issue 68,505 uses 2168. The update at 68,515 belongs to 2168, but the close at 68,517 belongs to **2166**. An update and close for 2168 occur after issue 2169. The intervening issue does not clear an older active order. A [regression test](../test_bounded_aim_98858.py) covers this exact distinction.

The [revised comparison](../clear_aim_controls_98858.py) requires a previous close. Only explicit abilities at flags 0x100 or 0x100100 may intervene before K. They lack the [hold bit](COMMAND_CREATOR_98858.md). Permit the new close and the following issue on the same loop in that physical order. The earlier counterexample fails the preceding-history check. These are calibration measurements on the same 75 recordings. They do not measure error on unseen data.

| Right boundary | Windows | Checked point keys | Checked close keys | Mismatches |
| --- | ---: | ---: | ---: | ---: |
| Same loop | 12,841 | 41,995 | 12,755 | 0 |
| Later loop | 222,402 | 844,881 | 219,965 | 0 |
| Total | 235,243 | 886,876 | 232,720 | 0 |

In 66488 the 2,523 qualifying closes omit the key. These contribute only point comparisons. See the [complete split](../observations/clear-aim-controls-98858.json).

## Application to TEN

Use the full per-user history of types 25, 27, 28, 29 and 101 through 105. After the preceding close, the only permitted orders before K are explicit abilities with old flags 0x100 or 0x200100. Allow a keyed update globally adjacent to a same-loop state-one manager on the same key after such an ability. The [legacy descriptor evidence](COMMAND_DESCRIPTOR_HISTORY_98858.md) supports this restriction. State one itself is never treated as an issued order. No intervening ordinary order or unkeyed update is allowed.

Require at least three loops since the last retained event. K must exceed the preceding maximum, occur only once in the entire original command family, and map to an existing ordinary point order. Require at least one keyless 104 then a keyless state-zero close. All must be absent in the baseline. The next retained event must be on K+1. Five series have an actual order there, 19 have an adjacent keyed update and state-two pair, and four have a bare state-two marker. No additional use of K+1 is allowed. Twenty right boundaries follow the close on the same loop. Original activations and their missing creators remain unresolved. The masked controls support the choice of key within an interval. They cannot directly verify a historical state-two boundary.

The selected hero must remain alive with the same owner up to the close, outside all known revival conflicts. The vehicle at issuer 48,411 fails the hero requirement. Aim coordinates remain exact across both map checks. The minimum consecutive squared XY displacement is 78,416, above 65,536. Z differs by −33 to +372 from ground height. The generator does not replace the recorded Z.

Two runs agree on the [receipt](../observations/bounded-aim-98858.json), 2,428 wire bytes, ordinal ledger and order links. The [reverse scan](../audit_bounded_aim_98858.py) independently starts at each close and [recovers every addition](../observations/audit-bounded-aim-98858.json). It rejects eleven mutations. Synchronization and native playback remain unverified.

```text
python bounded_aim_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json PUBLIC HANAMURA BROAD
python clear_aim_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json PUBLIC HANAMURA NARROW
python bounded_aim_98858.py TEN GATE WELLS INTERVALS INPUTS26125 BRANCH
python audit_bounded_aim_98858.py TEN GATE WELLS INTERVALS INPUTS26125 BRANCH
python -m unittest test_bounded_aim_98858 test_audit_bounded_aim_98858
```
