# Brightwing at a one-unit elevation

[Height checks](BRIGHTWING_ALTITUDE_98858.md) · [Projected orders](../observations/brightwing-snapshot-orders-98858.json) · [Independent replay audit](../observations/audit-brightwing-altitude-98858.json)

Of the 33 type-27 implicit orders on Brightwing, 31 satisfy the selection, issue key, life and position consistency checks of the [earlier hero branch](HERO_SNAPSHOT_ORDERS_98858.md). Thirty have Z exactly 4,096 above terrain. The remaining one is 4,114 above terrain and is excluded. No coordinate is adjusted. The offset is a test of a physically recorded field. The independent audit finds two same-tick confirmations by another player. The other 28 positions have only the issuer's evidence.

The [26,057-input parent](CHECKPOINT_26057_98858.md) supplies two corresponding selections on link 470. The [two map controls](../observations/brightwing-altitude-98858.json) supply the same link, with 87 of 111 ordinary orders exactly at the specified offset. The generator and audit use separate terrain calculations. Both keep the original tag components, owner pair, target flags, timer, tick, sequence and wire user. They replace the source link 64 with 470, widen the tag's generation field to 22 bits, translate flag bit positions and encode the vector as absent. The historical catalog height, runtime position and effect of each command remain unverified.

Use the same original, maps, historical timer curve, catalog directory and normal revival intervals as the earlier hero branch.

```text
python hero_snapshot_orders_98858.py TEN GATE WELLS CURVE CATALOGS observations INTERVALS INPUTS26057 FRESH --brightwing observations/brightwing-altitude-98858.json
python audit_brightwing_altitude_98858.py TEN WELLS CURVE INTERVALS observations INPUTS26057 FRESH
python -m unittest test_audit_brightwing_altitude_98858 test_brightwing_snapshot_height_98858
```

Two runs reproduced the 916-byte stream and 494-byte ledger. The audit rejected 20 corruptions. The previous 151 ground-level orders and their aggregate results remain byte-identical.
