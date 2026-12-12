# First unit switch after a reconstructed implicit unit order

One TEN event 105 at ordinal 103,563 on loop 19,406 follows order 103,555 in the filtered history of the same user. The order and its unique key are present in the 24,111-input baseline. The first update changes both unit tag and position. Both target records have flags 111 and timer zero. Only unit updates intervene between the order and a state-zero close. The source update omits its reference. Its target is independently present in the [2,195-field audit](FRACTIONAL_TARGET_FIELDS_98858.md). Only the first update is added. No close is inferred.

The [reference check](../observations/first-switch-controls-98858.json) masks the update key and reads the physical frames. All 2,868 qualifying first updates across 45 current recordings use the order key. All 1,085 build-98785 cases agree. The 20 historical controls across four matches lack that reference. All 18 TEN cases also lack it. Seventeen lack a projected order. The close itself uses a different key in 14 of those current runs and three build-98785 runs. Anchoring the final close to this order would be unsafe.

In the control receipt each score gives update count, incorrect update keys, close count, incorrect close keys and maximum burst length. Historical scores test absence. R means an unchanged snapshot, M a different snapshot with the same tag and U a change of tag compared to the immediately preceding target. None of the exact R, RR, RRR, M, RU or UR histories of the 70 unprojected candidates occurs in the modern controls. The accepted test uses the first change of unit only. It supplies no rule for the later repeat in this UR run. The [result](../observations/first-unit-switch-98858.json) is conditional on the reconstructed issue, historical layout and lifetimes. Synchronization and native behavior remain unverified.

Use the same recording map and command indices as [the isolated orders](ISOLATED_ORDERS_98858.md). Pass the 2,195-field directory for FIELDS.

```text
python bound_unit_controls_98858.py ALL64 FRAMES ADDITIONAL FINAL6 observations/isolated-order-controls-98858.json REPORT
python first_unit_switch_98858.py TEN INPUTS24111 FRAMES FIELDS REPORT SWITCH
python audit_first_unit_switch_98858.py TEN INPUTS24111 FIELDS SWITCH
```
