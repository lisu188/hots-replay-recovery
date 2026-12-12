# Six implicit unit-target orders on slopes

TEN contains 740 physical event-27 orders with a unit target and no explicit ability. The 25,038-input baseline contains 77. Six more satisfy the [fractional terrain checks](FRACTIONAL_TARGET_FIELDS_98858.md) and have independently witnessed [98858 implicit order signatures](UNIT_ISSUES_98858.md).

| Target | Orders | Current unit link | Matching current implicit orders |
| --- | ---: | ---: | ---: |
| Greymane | 2 | 614 | 387 |
| Anub'arak | 2 | 468 | 979 |
| Kael'thas | 1 | 632 | 41 |
| Sonya | 1 | 542 | 214 |

The generator reconstructs the original live generation, predicted and reported lifetime, ownership, selection label, original and current type links and exact recorded XYZ. For each of the 16 remaining implicit hero orders that reached the terrain exclusion, it tests X then Y interpolation with truncation after each step. Six pass. The original XYZ stays unchanged. All six commands have their own physical sequence, player and issue loop. Their target generation layout expands from 18 to 22 bits and command flags change from 0x100108 to 0x80108.

Seven physical updates from other users corroborate the six orders on the same loops. Every other user's observed position must agree. Six of these updates supplied previously encoded fields for five of the orders. The Sonya order at loop 12,400 has an independent peer update with the exact same target. The issuing user then recorded a different position in a subsequent update on the same loop. This accounts for the asymmetry in the peer check. The Sonya order has a consistent independent witness, while that witness itself sees two positions reported by the order's user. The order retains its own original snapshot. No update is added or assigned an inferred sequence.

The generator checks the bytes of six previously encoded target fields. The independent audit scans all 663 absent implicit unit orders, reads the candidate height grid directly, derives the peer observations again and decodes the six corroborating fields to compare their values. The ordinary and independent encoders agree. Two fresh runs produced identical 185-byte streams, 100-byte ledgers and aggregate receipts. Wire SHA-256 is `270c36956ccb946869ab671035496e826804637c979b85190b4db0132f534084`.

```text
python fractional_unit_orders_98858.py TEN GATE WELLS CURVE CATALOGS ISSUES UPDATES FIELDS2195 INPUTS25038 FRESH
python audit_fractional_unit_orders_98858.py TEN WELLS ISSUES FIELDS2195 INPUTS25038 FRESH
```

Use the maps, timer curve, catalogs and reports from the [field calculation](UNIT_TARGET_FIELDS_98858.md). The projection leaves 657 implicit unit-target orders out. It establishes recorded input attempts only. Target allocation during a converted match, simulated positions, synchronization and playback remain unverified.
