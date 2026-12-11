# Four Greymane ability orders on 98858

The original's two Greymane players issued 321 verified point or instant commands from their selected living heroes. Their detached stream occupies 6,974 bytes, SHA-256 `16ade6d48e1516f5714b2bae942149c9ab34a84ce49d6bcb58c16bfd1015e257`. All 321 source ordinals are disjoint from the 21,338-input checkpoint. A separate verifier reconstructs each original frame and checks every field and both projected files.

| Ability | 41810 link | 98858 link | TEN orders |
|---|---:|---:|---:|
| Gilnean Cocktail | 548 | 351 | 126 |
| Razor Swipe | 549 | 352 | 107 |
| Inner Beast | 550 | 353 | 55 |
| Disengage | 552 | 355 | 33 |

Build 41810's Greymane card identifies Cocktail as human Q, Razor Swipe as worgen Q, Inner Beast as W, Darkflight as human E and Disengage as worgen E. The authenticated 98858 Genn catalog declares the five abilities consecutively, binds them to these slots, and gates their form-specific buttons. The candidate well map edits Cocktail's cost, setting its base cooldown to eight seconds and its energy cost to 70. All four reconstructed abilities retain their original target point or instant payload. Two physical command modes occur in TEN. One retains flag word 256 and the other changes 2097408 to 1048832. Four native recordings collectively supply 756 strictly live selected orders in those four ability families, and each required ability and flag combination occurs in at least one such recording.

The order sequences independently distinguish the three point abilities. Before each player's heroic selection, the unit-targeted Darkflight is identifiable from the command card. Before each first Darkflight the only observed point family is Cocktail (three such source inputs and nine current inputs). After removing instant Inner Beast orders and collapsing repeated attempts, Darkflight → Razor Swipe → Disengage → Cocktail appears ten times in TEN and 24 times in the four controls. Exchanging the two worgen point labels yields zero such cycles in either corpus. This identifies the input families while allowing individual orders to fail. The data do not establish attack-speed uptime, hits, damage, exact positions after a dash or target synchronization.

One additional TEN Razor Swipe at ordinal 21,243 occurs at loop 3,936, the same loop in which the selected Greymane is recorded dead. Its source frame is included in the independent accounting. The 321-row stream uses only strictly living selections. The 60 Darkflight orders in TEN require a separate unit-snapshot projection.

## Reproduce

Use the historical Heroes Talents JSON, the 98858 Genn member, the candidate well map and the four control recordings with hashes in the receipt. Supply a fresh private destination.

```text
python greymane_orders_98858.py TEN_ORIGINAL HISTORICAL_ROSTER GENN_XML WELL_MAP FRESH_OUTPUT CONTROL_1 CONTROL_2 CONTROL_3 CONTROL_4 --report greymane-orders-98858.json
python audit_greymane_orders_98858.py TEN_ORIGINAL FRESH_OUTPUT PRIOR_21338_ORDINALS --report greymane-orders-audit-98858.json
```
