# Point orders after a quiet interval

The [earlier isolation test](ISOLATED_ORDERS_98858.md) uses the smaller of the two surrounding time gaps. Separating them lets a command follow a previous close by three loops or more even if activity resumes one loop after its own close.

In each user's physical command history, require both neighboring events, an eligible point order with a unique nonzero key, one or more point updates, then a state-zero close. Require the previous event at least three loops before the order and the next event strictly after the close. Use flags 0x100108 on build 41810 and 0x80108 on the modern controls. Every old update and close must omit its key. The TEN order must already be in the [24,278-event projection](CHECKPOINT_24278_98858.md).

* Predict point keys from the order if update loops are strictly increasing. If any update loops coincide, require the last update strictly before the close.
* Predict the close only in an eligible run whose first update occurs on the issuing loop. All points in this TEN run must independently carry the same key in the parent. Newly projected points cannot support a close here.

## Masked tests

The [control report](../observations/gap-order-controls-98858.json) checks physical frames independently of the index. No current update or close key enters the decision. The first 59 modern replays informed the rules. Twelve further replays from the single-prefix study were withheld when choosing these rules. Their prior use limits their independence. Four old controls check key absence only.

| Class | 98785 | 98858 development | 98858 withheld | Wrong current keys | Added TEN |
| --- | ---: | ---: | ---: | ---: | ---: |
| Distinct update loops | 92,004 | 284,365 | 65,794 | 0 | 345 |
| Repeated loop with a later close | 46,883 | 171,362 | 29,308 | 0 | 46 |
| Close with initial update | 2,345 | 6,359 | 1,282 | 0 | 171 |
| Repeated loop and concurrent close, rejected updates | 52,422 | 184,998 | 27,669 | 1 | 0 |
| Other closes, rejected | 51,917 | 151,844 | 36,773 | 58 | 0 |

The [projection](../observations/gap-orders-98858.json) uses 411 existing orders. A [reverse walk](../observations/audit-gap-orders-98858.json) through the original 104,257 frames finds the same 562 additions and 1,455 matching parent events. It excludes 41 runs and rejects 14 mutations. Of the 88 original withdrawn closes, 24 had independent support in the parent and 58 qualify here. Six remain outside. The original failing rule stays disabled. These measurements support empirical references within the selected runs. The full command lifecycle remains open.

Use the same recording paths, index directories and report as [the single-prefix study](SINGLE_PREFIX_98858.md). Supply the original GateOrder and AttackableWells map copies for geometry verification.

```text
python gap_order_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE PREFIX_REPORT GAP_REPORT
python gap_orders_98858.py TEN INPUTS24278 FRAMES GATE WELLS GAP_REPORT GAP
python audit_gap_orders_98858.py TEN INPUTS24278 GAP
```
