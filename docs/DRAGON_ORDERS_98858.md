# Dragon Knight orders in TEN_GREYMANE

This offline branch adds **31 original type 27 inputs** beyond the 25,259-input checkpoint. Each ordinal comes from one physical source command. The timeline, sender, sequence, flags (256), target coordinates and command index remain intact. Each current vector is absent, as in the two Dragon Shire references.

| Command | Link 41810 → 98858 | Source | Retained | Current examples at flags 256 |
| --- | --- | ---: | ---: | ---: |
| Fire Breath, point | 286 → 98 | 22 | 22 | 10 + 12 |
| Punt, opposing hero | 274 → 89 | 12 | 9 | 6 + 4 |

For all 34 original orders and 80 current examples across modes the player controls a single selected, living `VehicleDragon`. Four distinct activations in each match agree with the corresponding ownership transitions and team statistics. The audit derives the links separately by finding the unique point and unit commands at flags 256 that occur on multiple activated dragons and nowhere outside a selected, controlled dragon. Both current matches produce the same pair. One current dragon remains active at the end of the recording.

The HeroesData command card binds Ability1 to `VehicleDragonFireBreath` and Ability2 to `VehicleDragonPunt`. The latter displays `DragonKnightBullRush` and calls `DragonKnightBullRushCastPersistent`. The actual ability comes from the card's AbilCmd. The nine-entry spacing in current declarations agrees with the observed link separation. The pinned unit and ability XML members match the 98858 manifest by content key and size. The historical-layout map has no competing local command card.

Each unit target must pass the [live target and terrain tests](COMMON_ATTACK_ORDERS_98858.md), a previous explicit target type check and an independently supported implicit type check. The tag preserves the index and generation with a 22-bit generation field. Five current replays give direct explicit examples for all four translated types. The nine retained attempts target Sonya (3), Greymane (3), Tyrande (2) and Kael'thas (1). One additional Sonya and one Brightwing snapshot disagree with the height grid. Nova lacks the required current type and life witnesses.

The original vehicle upkeep follows the pilot. In both current references it follows the team. This branch converts only physical inputs. Vehicle allocation, tracker state, cast success, synchronization and native playback remain unverified.

## Reproduction

```text
python dragon_orders_98858.py TEN GATE WELLS CURVE CATALOGS CLICKS EXTRA GLOBAL_CATALOGS ISSUES INPUTS25259 FRESH CONTROL1 CONTROL2
python audit_dragon_orders_98858.py TEN WELLS INPUTS25259 FRESH CONTROL1 CONTROL2 CONTROL3 CONTROL4 CONTROL5 --workers 4
python -m unittest test_dragon_orders_98858
```

Use the same gate, attackable wells, historical timers and click catalog directory as the prior unit orders. Supply the click controls and extra target clicks reports, the global catalog directory containing `mods` and the final 98858 unit issues report. The Dragon Shire references have SHA-256 prefixes `24227a65` and `d8e53192`. The audit also reads `efae33cc`, `61eb4dbe` and `d7f881b8` for direct hero targets. Full replay lengths and digests are checked.

Repeated fresh runs produced identical 827-byte streams, 515-byte ledgers and aggregate reports. The audit rebuilt both outputs from the original inputs and direct reference observations. Wire SHA-256 is `15c03937e24a2aa34a196377f38553e59a38a42ac7111874907f49e5cfcdbfd6`. Ledger SHA-256 is `8e185c9f9cd84e7c53394e0ce365d469adde7efc1acdccab08c0444f484f2c21`.
