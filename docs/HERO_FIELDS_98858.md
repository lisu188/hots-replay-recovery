# Detached hero targets on build 98858

The [26,099 input set](CHECKPOINT_26099_98858.md) supplies the overlap check. Of 10,851 original unit updates, 4,786 now have a separate 154-bit target. Only 27 are also represented as complete updates. The other 4,759 have no new command attribution. No sequence value or owner of a command is inferred from this file.

The [generator](../hero_fields_98858.py) retains all 2,195 previous fields. A new one must refer to a live primary hero by index and generation with matching physical and predicted lifetime intervals, owner pair, selection, unique old and current links and the expected flags and timer. Among 17 current controls each admitted hero must have a matching type 105 witness. A single observed link alias in either direction stops the build. Every position reported for this tag in this loop, including the issuer's, must equal the recorded XYZ. Heights use X then Y interpolation with exactly 4,096 added only for [Brightwing](BRIGHTWING_ALTITUDE_98858.md). Widen the generation field from 18 to 22 bits, translate the unit link and retain the recorded position. No motion is simulated.

| Hero | Link | New fields | Current control updates |
| --- | ---: | ---: | ---: |
| Greymane | 614 | 614 | 22 |
| Kael'thas | 632 | 552 | 1 |
| Anub'arak | 468 | 415 | 40 |
| Sonya | 542 | 367 | 10 |
| Brightwing | 470 | 379 | 20 |
| Tyrande | 850 | 264 | 5 |

Of the 2,591 additions, 25 for Brightwing have agreement from another issuer. The other 2,566 are supported only by their issuer for that position. 1,509 lack a physical sequence and 1,082 carry one. Both groups still require [attribution](UNIT_UPDATE_OWNERSHIP_98858.md). The new comparison also identifies 18 prior fields with multiple positions from their own issuer despite an agreeing peer. These remain in the detached history for reversibility. Packaging rejects any complete input at those ordinals with this receipt.

The [independent checker](../audit_hero_fields_98858.py) determines eligibility from the source and controls, repacks the fields directly, decodes the target bytes, checks the entire index and restores both prior files exactly. Two runs produced identical field, index and report bytes. See the [receipt](../observations/hero-fields-98858.json) and [audit](../observations/audit-hero-fields-98858.json).

```text
python hero_fields_98858.py TEN GATE WELLS CURVE CATALOGS observations INTERVALS CONTROLS_FRAMED INPUTS26099 PRIOR2195 FIELDS
python audit_hero_fields_98858.py TEN WELLS CURVE INTERVALS observations CONTROLS_FRAMED INPUTS26099 PRIOR2195 FIELDS
python -m unittest test_hero_fields_98858 test_audit_hero_fields_98858
```
