# Ordinary hero orders between two independent reports

The [25,259-event baseline](CHECKPOINT_25259_98858.md) leaves 657 recorded implicit unit orders unresolved. [Three](../observations/bracket-orders-98858.json) have exactly matching hero snapshots in full orders by two other users on opposite sides of the issue loop. These are physical type 27 records. The selector makes no use of inferred state-two starts.

| Source ordinal | Target | Earlier order | Later order | Loops before / after | Matching frames |
|---|---|---:|---:|---:|---:|
| 28,164 | Tyrande | 28,032 | 28,172 | 24 / 1 | 4 |
| 88,674 | Sonya | 88,602 | 88,817 | 9 / 15 | 21 |
| 88,691 | Sonya | 88,602 | 88,817 | 11 / 13 | 21 |

Endpoints must be type 27 orders from different users, both distinct from the original issuer. Their loops strictly bracket the candidate. Every type 27 unit target and type 105 snapshot on the same tag throughout the interval, including both entire endpoint loops, must agree on every field. The Sonya windows share the same 21 reports. The two qualifying orders share a user and key and remain separate events. The later endpoint in each interval is already in the baseline and its translated target must match exactly.

The predicted and tracker life histories, generation and both owner fields must agree at every loop in the interval. Require the historical type link to be unambiguous in snapshots and selections, flags 111, timer zero and exact terrain height. The [independent audit](../observations/audit-bracket-orders-98858.json) reads the original tracker and all four terrain corners directly. The observations support the recorded target fields. They do not prove that the target never moved between reports.

The current issue and update evidence follows the [earlier hero checks](FRACTIONAL_UNIT_ORDERS_98858.md). The [57-recording study](../observations/paired-unit-links-98858.json) independently finds ordinary orders for both links. Tyrande has 235 orders in three recordings on 850. Sonya has 214 orders in **one recording** on 542. The stricter two-recording filter used for hypothetical [unit starts](UNIT_OVERLAY_98858.md) is not applied to these physically recorded orders.

Each order changes four fields. Translate flags from 0x100108 to 0x80108, add an absent vector, repack the same tag components from 18 to 22 recycle bits and translate link 84 to 850 or 63 to 542. Preserve the sequence, issuer, loop and original snapshot coordinates. Two builds and the independent reconstruction agree on 92 wire bytes and a 51-byte ordinal index. This detached contribution does not establish command execution, synchronization or native playback.

## Reproduction

Use the gate, wells, timer, catalog and issue/update evidence from the fractional study. BASE is the unmodified 25,259-event directory. Choose an unused output path. The interval receipt gives the candidate, earlier and later ordinals, loop gaps and frame count.

```text
python bracket_orders_98858.py TEN GATE WELLS CURVE CATALOGS ISSUES UPDATES BASE BRANCH
python audit_bracket_orders_98858.py TEN WELLS ISSUES UPDATES BASE BRANCH --links observations/paired-unit-links-98858.json
python -m unittest test_bracket_orders_98858
```
