# Explicit spell attempts on fractional terrain

The 25,044-input checkpoint omits 43 physical orders that pass the [two-stage height check](FRACTIONAL_SLAM_98858.md) and the original caster, owner, life and target tests. The new stream consists exclusively of historical event 27 commands. Each retains the user's recorded target XYZ, loop, sequence and command index.

| Spell | Link change | Added | Verified current orders by command flags |
| --- | --- | ---: | --- |
| [Living Bomb](KAEL_BOMB_TARGETS_98858.md) | 572 → 387 | 14 | 83 at 256, 81 at 1,048,832 |
| [Darkflight](GREYMANE_UNIT_ORDERS_98858.md) | 551 → 354 | 13 | 24 at 256, 57 at 1,048,832 |
| [Go for the Throat](GREYMANE_UNIT_ORDERS_98858.md) | 555 → 357 | 1 | 10 at 1,048,832 |
| [Phase Shift](BRIGHTWING_SUPPORT_98858.md) | 125 → 269 | 7 | 15 at 256 |
| [Polymorph](BRIGHTWING_SUPPORT_98858.md) | 410 → 186 | 6 | 63 at 256 |
| [Pixie Dust](BRIGHTWING_SUPPORT_98858.md) | 126 → 270 | 2 | 81 at 256 |

The generator reconstructs the six historical families with their established physical source checks. It requires an unambiguous ability and flag mapping as well as a target type mapping already exercised by complete orders in the pinned parent. Owners, selection, lifetime predictions and physical tracker state must agree. Each accepted target has a corresponding verified current life history. The target unit tag retains its original index and generation with the generation field widened from 18 to 22 bits. The vector is absent.

For each submitted point, X interpolation on both neighboring rows truncates before Y interpolation. This empirical filter agrees with the submitted Z on the 43 admitted attempts. One final truncation instead disagrees on 13. Three orders have an independent confirming position from another user on the same loop. For the other 40, the evidence is the original explicit spell snapshot together with the lifetime, type and terrain checks. The procedure does not extrapolate motion. Among the remaining slope matches, three with conflicting other-user positions, one targeting Nova without a qualifying current life witness and one Go for the Throat with unwitnessed flags stay out.

The separate audit derives native ability and target signatures from nine 98858 recordings. It checks living casters, teams, ownership, explicit current type labels and source positions against the raw terrain grid. It reconstructs the same 43 orders and checks the full event bytes. Targets are Greymane (17), Kael'thas (8), Anub'arak (8), Sonya (6) and Tyrande (4).

```text
python fractional_spell_orders_98858.py TEN GATE WELLS CURVE CATALOGS observations/click-controls-98858.json observations/extra-target-clicks-98858.json INPUTS25044 FRESH
python audit_fractional_spell_orders_98858.py TEN WELLS INPUTS25044 FRESH CONTROL1 ... CONTROL9 --workers 4
python -m unittest test_fractional_spell_orders_98858
```

Use the historical layout, attackable-wells map, historical timer curve and catalog files from the unit-order projection. The audit requires the exact digest union of the Living Bomb and Greymane controls plus the two current Brightwing supports. The nine prefixes are `efae33cc`, `dfd8454e`, `61eb4dbe`, `24227a65`, `ba284ffc`, `d8e53192`, `d7f881b8`, `4dc5914f` and `a5a1ea96`. The full digests and sizes are checked in code. The order of the reference arguments is immaterial.

Two runs produced identical 1,451-byte wires, 694-byte ordinal ledgers and aggregate receipts. Wire SHA-256 is `8454f5d2273a7fa480b5db9c0b83c0a5e682b7cf2fae0847db0f448efec7b715`. The later simulation's actual positions, successful casts, synchronization values and playback remain unverified.
