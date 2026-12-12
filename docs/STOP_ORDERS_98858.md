# Greymane primary stop orders for 98858

[Projection receipt](../observations/stop-orders-98858.json) · [Independent audit](../observations/audit-stop-orders-98858.json)

TEN contains 13 physical type-27 orders on historical link 23. All 13 come from a selected, living Greymane. Each has index 0, flags 256, an empty target, absent command data and no auxiliary unit or group. Each source key exceeds all preceding explicit references for that user and occurs once across 27/103/104/105. The 26,715-row parent contains the expanded actor selection, with no overlapping row or key.

Two other pinned 41810 matches show the primary order on Greymane, Medic and Abathur. The same historical link has indices 3 and 4 under flags 260. Four pinned 98858 matches distinguish links 23 (indices 0 and 1) and 22 (indices 3 and 4). The exact primary mode occurs on selected Greymanes three times in the historical controls and twelve in the current controls. Secondary Greymane witnesses include one historical index 4 and seven current index 1 orders. Counts describe the six selected controls only.

In current catalog XML, Greymane inherits the mounted hero card. Stop and Hold reference `HoldFire,Stop` and `HoldFire,HoldFire`. Dance and Taunt reference `stop,Dance` and `stop,Tease`. Core lists `stop`, `HoldFire`, `move` in that order. The first two default stop-family command indices are Stop and HoldFire. The pinned map XML check rejects conflicting definitions. Numeric attribution is an inference from observed command families, the card and the same-actor primary mode. No historical runtime table was recovered. Index 3 or 4 must not be copied to modern link 23 by this rule.

Preserve the complete ordinary primary issue, add an absent modern vector and re-encode deltas. The audit derives a unique candidate link separately in each control cohort from the index set, absence of targets and same-actor modes. It checks selections, ownership and life intervals, reproduces the source frames, compares the named and native encodings, and rejects mutations. This establishes an offline order projection. Successful execution, synchronization and playback remain unverified.

```text
python stop_orders_98858.py TEN GATE WELLS CURVE CATALOGS INTERVALS GLOBAL_CATALOGS GENN PARENT26715 BRANCH OLD1 OLD2 NEW1 NEW2 NEW3 NEW4
python audit_stop_orders_98858.py TEN CURVE INTERVALS PARENT26715 BRANCH AUDIT_JSON OLD1 OLD2 NEW1 NEW2 NEW3 NEW4
python -m unittest test_stop_orders_98858
```

The six control arguments are sets checked by whole length and digest. Supply the catalog members root for GLOBAL_CATALOGS and current genndata.xml for GENN. Use fresh output paths. Share only aggregate receipts.
