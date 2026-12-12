# Greymane's attack attempts on Brightwing

The 26,057-input baseline omits twelve recorded event 27 attacks by Greymane on Brightwing. Each carries a complete physical target. The conversion retains its XYZ, loop, sequence, flags 256, command index zero, absent command data and both ownership fields. It maps ability 31 to 26, changes unit link 64 to 470, widens the generation field from 18 to 22 bits without changing its value and marks the new vector absent.

## Evidence

The [shared attack study](COMMON_ATTACK_ORDERS_98858.md) establishes the numeric ability mapping. Decoding the 41810 source again identifies 94 selected Greymane unit attacks, twelve of which target Brightwing. Replay `d8e53192` supplies 362 corresponding selected Greymane unit orders in 98858. Two further Dragon Shire recordings supply independent evidence for the target type.

| 98858 recording prefix | Attack orders on a live enemy Brightwing | Target flags | Timer | Recorded Z minus terrain |
| --- | ---: | ---: | ---: | ---: |
| `a5a1ea96` | 1 | 111 | 0 | 4096 |
| `3b8e4755` | 19 | 111 | 0 | 4096 |

These controls establish the caster and target roles separately. The twenty target examples use the same ability, index and flags. Both encoders reproduce their physical frames. Each target has a prior selection by its owner and matches the live tracker identity, owner pair, enemy team, unit link and terrain height plus one fixed-point unit. The [aggregate receipt](../observations/brightwing-attack-orders-98858.json) records the control and game-member digests.

Each TEN attack requires a translated selection adding exactly the original primary Greymane. Both primary generations must be alive before the issue tick. Recorded lives must agree with the historical predictions and avoid the current revive conflict windows. A differing position from any user on that tick excludes the attempt. The [Brightwing height evidence](../observations/brightwing-altitude-98858.json) and the two-stage X-first interpolation support the same 4096 difference on all twelve original targets. No coordinate is synthesized or adjusted. The issue key must be unique among the user's original events 27 and 103–105 and unused by the baseline.

## Offline reproduction

Use the historical gate layout, attackable-wells candidate, historical timer curve, extracted catalogs, private revive intervals, stock Dragon Shire map and parent projection. The control arguments can be supplied in any order. The optional `--altitude FILE` selects an explicit copy of the pinned height receipt.

```text
python brightwing_attack_orders_98858.py TEN GATE WELLS CURVE CATALOGS INTERVALS observations STOCK INPUTS26057 FRESH D8E53192 A5A1EA96 3B8E4755 --workers 2
python -m unittest test_brightwing_attack_orders_98858
```

The 404-byte order stream has SHA-256 `00e1be9a24a39c3b1c8a3b928f103e84db58dc820fcc611e84b320997b36bfae`. The 194-byte ordinal ledger has SHA-256 `59e90e4dd72d9a24561586abdd1be66238c57a5645eec6d5d89d17ce748f131e`. This projection preserves attempts. Attack execution, simulated positions, synchronization and playback remain unverified.
