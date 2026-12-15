# Two recorded positions of one hero in a single loop

[Projection](../hero_snapshot_orders_98858.py) · [Receipt](../observations/moving-snapshot-orders-98858.json) · [Independent replay audit](../audit_hero_snapshot_orders_98858.py) · [Audit receipt](../observations/audit-moving-snapshot-orders-98858.json)

The 26,763-input parent leaves out 21 ordinary type-27 orders in which the issuing user supplies another position for the same target in the next physical frame. Recover each order with its own first XYZ. The subsequent type 105 remains in the source with its sequence absent. This branch assigns no update key and never substitutes the later position.

## Why keep the two measurements separate?

The [historical study](../moving_snapshot_controls_98858.py) checks full replay, schema and game member identities, then re-encodes each pair against its original byte intervals. Group every type-27 unit target and type-105 update by nonzero tag and loop. Require exactly two such observations across all users, physically adjacent and from the same user. The first is a 0x100108 implicit unit order without other unit or group. The second is a keyless update. Count a change when XY differs and every field outside XYZ agrees.

| Cohort | Pairs | Identical | XY changed | Other | XY changed with hero birth, flags 111, timer 0 |
| --- | ---: | ---: | ---: | ---: | ---: |
| TEN | 137 | 105 | 32 | 0 | 30 |
| 23 other 41810 recordings | 2,888 | 2,314 | 569 | 5 | 505 |
| 6 recordings at 42178 | 778 | 621 | 149 | 8 | 135 |

In the last column, each tag has an earlier tracker birth or initialization with a name beginning with Hero. This screen alone cannot prove a living target. [Results by type](../observations/moving-snapshot-controls-98858.json) include all five admitted targets in the combined comparison cohort. Kael'thas has five observations in three matches at 42178 and none among the 23 independent 41810 matches. In the 41810 controls, 26 of 58 observations of these tags one loop earlier equal the order record and one equals the update. One loop later 56 of 315 equal the update and one equals the order. The exceptions prevent a fixed timing interpretation.

The [reference writer](UNIT_SNAPSHOT_SOURCE_98858.md) can draw from a resolved unit or the stored descriptor. Two wire measurements do not identify their precise simulation times or the cause of the displacement. There is no independent same-loop peer here. The [later comparison path](UNIT_TARGET_EQUALITY_98858.md) can suppress a same-tag update. This evidence supports retaining the recorded order. The behavior of the second frame needs separate verification.

## Admission for TEN

Use the [primary hero checks](HERO_SNAPSHOT_ORDERS_98858.md) on selection, ownership, life, revival windows, links and terrain. Replace the previous unique-position requirement only for the two-frame case above. Require a positive unique order key, matching full metadata and valid ground height at both points. Both physical frames must reproduce. Neither may already have a destination. The issuer, target generation and first XYZ stay tied to the original order. Only the tag layout, type link, command flags and absent vector representation change.

The projected targets are Sonya (7), Anub'arak (6), Greymane (4), Tyrande (3) and Kael'thas (1). The independent decoder reconstructs the same 649-byte stream and 343-byte ordinal file. It rejects 20 mutations. No unit movement, synchronization value or playback result is derived.

```text
python moving_snapshot_controls_98858.py TEN CONTROLS_JSON PUBLIC_FIXTURE_DIRECTORY
python hero_snapshot_orders_98858.py TEN GATE WELLS CURVE CATALOGS observations INTERVALS INPUTS26763 FRESH --moving
python audit_hero_snapshot_orders_98858.py TEN WELLS CURVE INTERVALS observations INPUTS26763 FRESH --moving
python -m unittest test_moving_snapshot_orders_98858 test_hero_snapshot_orders_98858
```
