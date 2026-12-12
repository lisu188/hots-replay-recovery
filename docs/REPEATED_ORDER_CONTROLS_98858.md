# Repeated point orders in modern recordings

The [development sample](../observations/repeated-order-development-98858.json) contains 14 games on 98785 and 45 on 98858. The separate [validation sample](../observations/repeated-order-validation-98858.json) contains twelve more games on 98858. The two samples have 71 distinct game members. Each history index, replay and game member matches the [earlier pinned inventory](../observations/single-prefix-controls-98858.json).

Use the per-user history of event types 25, 27, 28, 29 and 101 through 105. The nearest prior type 27 must be an implicit 0x80108 point or unit order with no ability, vector, group or other unit. The candidate type 27 is an implicit 0x80108 point order with a unique, nonzero key. Its immediately preceding filtered event must be a state-zero close at least one loop earlier. Require zero or more consecutive point updates and a state-zero close. The next filtered event must be at least one loop later. The order and its close may share a tick. The predictor receives no update or manager keys. Those fields are read for physical verification and scoring after selection.

The forward condition requires the immediately following filtered event to be a type 27 with the next key. The backward condition requires the nearest prior type 27 to have the preceding key. The table counts physical frames, with errors shown as points / closes.

| Minimum gap before order | Other conditions | Development points | Development closes | Development errors | Validation points | Validation closes | Validation errors |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | None | 1,303,917 | 843,404 | 72 / 250 | 230,308 | 164,292 | 0 / 37 |
| 1 | Backward | 1,271,961 | 817,672 | 72 / 247 | 224,015 | 159,335 | 0 / 35 |
| 3 | None | 479,519 | 209,292 | 1 / 30 | 76,512 | 39,077 | 0 / 7 |
| 2 | Forward | 706,549 | 406,135 | 3 / 0 | 113,107 | 74,945 | 0 / 0 |
| 2 | Forward, zero points | 0 | 144,873 | 0 / 0 | 0 | 27,221 | 0 / 0 |
| 2 | Forward, at least four points | 405,982 | 26,462 | 0 / 0 | 58,179 | 3,853 | 0 / 0 |
| 3 | Forward | 463,122 | 205,118 | 0 / 0 | 72,233 | 38,239 | 0 / 0 |

These are overlapping comparisons. All three development point errors under the two-loop forward condition occur in runs of one to three points despite a consecutive preceding key. In 49512a22, issue 99,661 has key 2041 but update 99,673 addresses 2037. In 7e4a58a2, issue 95,667 has key 1805 but update 95,672 addresses 1801.

Receipt summary keys encode minimum gap, required backward condition, required forward condition and update count band. A zero condition bit means unrestricted. Per-recording cells encode the exact prior target class P or U, preceding gap capped at three, observed backward and forward booleans, then length code 0, 1 or 4 for zero, one to three or at least four updates. Count vectors contain runs, updates, wrong update keys, wrong close keys and runs with any wrong key. Error examples give the issue and event ordinals, predicted key and recorded key.

This tests ownership after an actual recorded order. It does not establish how to synthesize an unrecorded order from a historical state-two event, whether a previous issue supplied its missing fields, or whether the converted simulation would authorize the command.

```text
python repeated_order_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json DEVELOPMENT
python repeated_order_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json VALIDATION --validation
```
