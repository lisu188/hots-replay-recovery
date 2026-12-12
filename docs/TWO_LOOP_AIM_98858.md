# Point updates after a two-loop gap

The [26,365-event baseline](CHECKPOINT_26365_98858.md) gains **31 point updates and 22 state-zero closes**. Every addition retains its original user, loop and payload. The only changed field is the absent sequence, assigned from the projected order that started the run. Twenty initial point orders account for 27 updates. Two initial unit orders on Brightwing account for four more updates. The initial orders remain unchanged.

## Masked calibration

The [75-recording comparison](../observations/two-loop-aim-controls-98858.json) hides all update and close sequences before admission. A state-zero close must precede one or more explicit non-hold orders at flags 0x100 or 0x100100. No other retained events may intervene before the new order. The new ordinary order at flags 0x80108 must have a unique fresh key K and follow the last explicit order by exactly two loops. A preceding close by itself does not qualify.

Require at least one consecutive type 104 update, then a state-zero close, then the next unique issue K+1 of any shape. Only after selecting the interval does the scorer compare the concealed point and close keys with K. The earlier [bounded study](BOUNDED_AIM_98858.md) uses the same recordings. These results describe calibration on known cases.

| Initial target | Next issue after close | Intervals | Point keys | Available close keys | Mismatches |
| --- | --- | ---: | ---: | ---: | ---: |
| Point | Same loop | 1,175 | 2,846 | 1,172 | 0 |
| Point | Later loop | 7,468 | 19,159 | 7,427 | 0 |
| Unit | Same loop | 65 | 77 | 65 | 0 |
| Unit | Later loop | 330 | 508 | 327 | 0 |

Build 66488 lacks 47 close keys in this subset. They contribute no close confirmations. The broader point sample outside this rule reproduces one wrong close in recording `1cd9a1f8` at ordinal 50,233. The preceding command at ordinal 50,225 has flags 0x2080100 and fails the non-hold restriction. The generator requires zero errors within both calibrated target classes.

## Historical boundaries

Use the original per-user stream of types 25, 27, 28, 29 and 101–105. The source non-hold flags are 0x100 and 0x200100. The two-loop gap runs from the preceding retained event. Nine point-origin histories include 45 intervening state-one pairs. Each pair is a keyed 104 or 105 immediately followed in the global stream by a state-one marker on the same loop and fresh key. That key occurs nowhere else in the original command family. Only a preceding explicit attack or Living Bomb at flags 256 qualifies. A bare state-one marker never qualifies.

The [historical descriptor comparison](COMMAND_DESCRIPTOR_HISTORY_98858.md) supports using the preceding physical command to classify state one. The masked point cases include 141 examples after repeated current attacks and one after repeated Living Bomb commands at flags 256. The modern recordings do not directly expose historical state-one creators. No hidden order, target or manager event is supplied for these pairs. The two unit-origin cases use a directly preceding explicit command and allow no such pair.

K exceeds every preceding command-family key and occurs only on the physical issue. The projected order must preserve the initial target. For a unit this includes the [verified Brightwing mapping](BRIGHTWING_SNAPSHOT_ORDERS_98858.md), generation, owner and position. The exact K+1 boundary is a physical order in one interval. The other 21 use the [state-two restriction](BOUNDED_AIM_98858.md). The controls support attribution inside the interval. They cannot establish the omitted state-two creators. Both boundaries remain outside this projection.

The selected primary hero remains alive with its original owner through the close and outside the known revival conflicts. Both map packages agree on all terrain samples. The minimum consecutive squared XY displacement is 95,009, above 65,536. Recorded Z differs from the terrain by −23 to +52. The converter keeps those values.

Two runs agree on the [receipt](../observations/two-loop-aim-98858.json), 669 stream bytes, 933 ledger bytes and 1,107 anchor bytes. An [independent reverse scan](../audit_two_loop_aim_98858.py) reconstructs all three files and [rejects ten mutations](../observations/audit-two-loop-aim-98858.json). Six focused tests cover masked scoring, conflicting examples, key reuse and both target classes. Synchronization and native playback remain unverified.

```text
python two_loop_aim_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json PUBLIC HANAMURA CONTROLS --workers 3
python two_loop_aim_98858.py TEN GATE WELLS INTERVALS INPUTS26365 CONTROLS FRESH
python audit_two_loop_aim_98858.py TEN GATE WELLS INTERVALS INPUTS26365 FRESH
python -m unittest test_two_loop_aim_98858
```
