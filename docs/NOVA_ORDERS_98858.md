# Additional orders on the original Nova

The [Nova selection](NOVA_SELECTION_98858.md) identifies the primary generation and its owner. TEN contains 16 implicit orders and 20 explicit attempts targeting that generation. The 26,125-event baseline already contains one Darkflight. This pass adds 25 complete orders.

| Command | 41810 link | 98858 link | Flags before → after | Added |
| --- | ---: | ---: | --- | ---: |
| Implicit unit order | absent | absent | 1048840 → 524552 | 12 |
| Greymane attack | 31 | 26 | 256 → 256 | 7 |
| Sonya Seismic Slam | 261 | 261 | 2097408 → 1048832 | 3 |
| Kael'thas Living Bomb | 572 | 387 | 2097408 → 1048832 | 2 |
| Brightwing Phase Shift | 125 | 269 | 256 → 256 | 1 |

Two implicit commands reuse the same issue key and two have conflicting target positions on the same tick. Six explicit attempts fall outside the five modes checked here. These include three link-115 orders, one each at links 274 and 365, and one Go for the Throat attempt without matching flags. No update, close or other manager event is inferred.

## Physical evidence

The generator verifies the original selection, its translated counterpart, the relevant source frames and all five mappings in the pinned baseline. Each added order has a unique positive issue key for its user and a corresponding translated selection for the acting hero. Both original primary generations must be living under recorded and independently predicted histories outside the known revival conflicts. Unit type, team relation, owners and same-tick coordinates must agree. Phase Shift targets an ally. The other four modes target enemies. The TEN position remains unchanged and its Z must equal the two-stage X-first height on the adapted map.

The [physical controls](../observations/nova-orders-98858.json) provide complementary evidence. Nova recording `95e82736` exhibits 42 implicit commands with flags 524552 and eight attacks with flags 256 against Nova. The underlying [selection observation](../observations/nova-selection-98858.json) also checks the 98858 type, map, lifetime, owner and generation. Three additional recordings verify command modes on living hero targets with selected casters and matching team relationships. The caster controls establish the mode independently of the precise target pairing.

| 98858 recording | Selected caster and mode | Physical examples |
| --- | --- | ---: |
| `d8e53192` | Greymane attack | 141 |
| `efae33cc` | Sonya Seismic Slam | 149 |
| `efae33cc` | Kael'thas Living Bomb | 36 |
| `4dc5914f` | Brightwing Phase Shift | 11 |

## Offline reproduction

Supply the historical gate layout, attackable-wells map, historical timer curve, extracted click catalogs, private revive intervals, baseline, Nova replay and its own map as in the Nova selection study. The final three control files can be supplied in any order.

```text
python nova_orders_98858.py TEN GATE WELLS CURVE CATALOGS INTERVALS observations INPUTS26125 FRESH 95E82736 NOVA_MAP D8E53192 EFAE33CC 4DC5914F --workers 2
python -m unittest test_nova_orders_98858
```

The 799-byte stream has SHA-256 `3e7cd84ac40c5b02165f5ed6c1687751bd4248060678ab84b246badaf5120cd7`. The 407-byte ordinal ledger has SHA-256 `2658191c5db4dbc0813bbe22ea332754810863e4ea839fc696608d725ecdf713`. Execution, simulated positions, synchronization and playback remain unverified.
