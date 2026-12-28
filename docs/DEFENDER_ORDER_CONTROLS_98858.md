# Unit orders from Sonya, Greymane and Kael'thas on 98858

Start with the 57 current games and 23 validation games from the [order-key study](ABILITY_RETENTION_CONTROLS_98858.md). All 80 replays pass the build and root checks. Resolve the tracker user-to-slot assignment before reading the lobby hero. Twenty-eight games have at least one of the requested heroes. This identifies the user's hero, without claiming their selection or the result of casting. Count explicit unit requests with primary index zero, no command data, vector, group or other unit, and an ordinary target. Verify frame bytes against the original.

| User hero | Link | Flags | Requests | Games | Defender targets by tracker type |
| --- | ---: | ---: | ---: | ---: | --- |
| Sonya | 261 | 1048832 | 1,556 | 5 | 58 knights, 20 mages, 64 giants |
| Greymane | 354 | 1048832 | 410 | 8 | 8 knights, 10 mages, 7 giants |
| Kael'thas | 387 | 1048832 | 407 | 4 | None observed |
| Kael'thas | 387 | 256 | 169 | 1 | None observed |
| Kael'thas | 26 | 1048832 | 597 | 4 | None observed |
| Kael'thas | 26 | 256 | 0 | 0 | None observed |

The [receipt](../observations/defender-order-controls-98858.json) breaks out the subset with corroborating tracker identities, control and upkeep owners and matching [Dragon Shire links](MOBILE_TARGET_CONTROLS_98858.md). Both command forms of Living Bomb appear on soldiers. Six ordinary attacks on giants by the TEN Kael'thas user lack an exact current user-hero and flag example. Keep them separate from the [earlier Greymane mapping](COMMON_ATTACK_ORDERS_98858.md).

```text
python defender_order_controls_98858.py ALL80 observations/single-prefix-controls-98858.json LAST observations/mobile-target-controls-98858.json OUT
python -m unittest test_defender_order_controls_98858
```

ALL80 maps each recording SHA-256 to a pair of local recording and frame-index paths. LAST is the unreduced validation result of the order-key study. The reader binds these paths to the expected digest inventory. The receipt contains aggregate counts and a digest over the ordered per-game results.
