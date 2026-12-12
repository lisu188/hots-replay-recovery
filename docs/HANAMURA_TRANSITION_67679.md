# A public intermediate recorder and a new test of close ownership

[The upstream fixture](https://github.com/HeroesToolChest/Heroes.StormReplayParser/blob/d381dd9c273205c0fd7ac402c75eef98c6fa6c78/Tests/Heroes.StormReplayParser.Tests/Replays/HanamuraTemple2_67679.StormR) is 1,128,928 bytes. The [full inspection](../observations/hanamura-transition-67679.json) verifies the Git identity, SHA-256, three header build fields with two decoders, Blizzard's build-matched schema, and all 2,257,092 bytes of game events. The initial header survey did not test these event references.

Build 67679 has 35,439 orders with 35,439 different user and key combinations. Each of 28,558 state-zero managers, 42,185 point updates and 208 unit updates has a unique earlier order matching both fields. The [previous sample](PUBLIC_COMMAND_TRANSITION.md) had absent manager keys in 66488 and complete manager keys in 68509. This narrows the observed second change to **after 66488 and by 67679**. It does not identify a patch boundary across every mode. The upstream 67679 and 68509 protocol files have identical LF bytes.

## Masked references

No condition was tuned on this recording. The [pre-existing isolated order rules](ISOLATED_ORDERS_98858.md) predict a missing reference from the recorded order, with independent point references required for affected closes. The sets overlap.

| Rule | Frames | Different key |
| --- | ---: | ---: |
| one_per_tick | 6,494 | 0 |
| preceding_order | 6,288 | 0 |
| next_order | 3,159 | 0 |
| initial_update | 106 | 0 |
| no_points_next | 2,037 | 0 |
| no_points_three (previously rejected) | 785 | 1 |

At ordinal 151711 the manager refers to key 1957, issued at 151694 on loop 21918. Key 1958 was issued at 151709 on the manager's own loop 21921. The rejected three-loop rule picks 1958. No record is added from that rule. A quiet interval cannot identify the owner by itself.

## TEN recheck

Apply the same accepted rules again with the [25,087-event parent](CHECKPOINT_25087_98858.md) and its previously established points. This changes neither the original 23,790-input default nor the rule definitions. The [second pass](../observations/isolated-orders-25087.json) adds 18 closes through next_order only. Each is preceded by one to twelve already covered point updates on the same recorded order and followed by a physical order with the next key. The 48 updates supporting these additions existed before this pass. The [reverse walk](../observations/audit-isolated-orders-25087.json) checks 119 original frames and rejects four altered branch variants. The new reference supplies no TEN identifiers. Hidden issue targets, simulation, synchronization and playback remain open.

```text
python fetch_hanamura_67679.py PRIVATE
python hanamura_transition_67679.py PRIVATE REPORT
python isolated_orders_98858.py TEN INPUTS25087 FRAMES GATE WELLS observations/isolated-order-controls-98858.json RECHECK --parent-rows 25087
python audit_isolated_orders_98858.py TEN INPUTS25087 RECHECK --parent-rows 25087
```
