# Attacks and Living Bomb orders on live structures

Eleven original commands extend the [26,517-input baseline](CHECKPOINT_26517_98858.md). Seven are [Living Bomb](KAEL_BOMB_TARGETS_98858.md) attempts by Kael'thas on level-two cannon towers. Four are [shared attacks](COMMON_ATTACK_ORDERS_98858.md) by Greymane on gates and radial walls. [Projection](../observations/fixed-attacks-98858.json) · [Independent audit](../observations/audit-fixed-attacks-98858.json)

| Target | Ability change | Flags before → after | 98858 unit link | 98858 commands with matching target type and mode | TEN added |
|---|---|---|---:|---:|---:|
| TownCannonTowerL2 | 572 → 387 | 256 → 256 | 294 | 5 | 3 |
| TownCannonTowerL2 | 572 → 387 | 2097408 → 1048832 | 294 | 3 | 4 |
| TownGateL215BRUL | 31 → 26 | 256 → 256 | 267 | 2 | 2 |
| TownWallRadial4L2 | 31 → 26 | 256 → 256 | 356 | 1 | 2 |

## Evidence

A tower can retain its original label after [changing type](TOWER_DEAD_CLICKS_98858.md). The verifier requires generation one, the opening type at loop zero and no transition through the issue loop. It checks control and upkeep owners, opposing side, target flags 111 and timer zero. The two Kael'thas controls `61eb4dbe` and `efae33cc` show the exact ability, actor, target type and flag combinations. The gate and wall controls in `3b8e4755` show the exact common command, flag word and target types at authored stock Dragon Shire placements. Greymane's use of the shared command is checked separately in `d8e53192`, with 339 matching selected-actor orders after target identity and owner checks.

For TEN, require the caster alone in selection bank 10, a matching parent selection, predicted and recorded caster life, and a fresh positive sequence unique for that user across event types 27, 103, 104 and 105. Each structure must match its authored placement and the recorded three-dimensional point exactly. Preserve the ordinal, loop, user, key, index zero, original XYZ and owner pair. Repack the unit tag with 22 generation bits, translate the links and flags, and leave the vector absent.

The audit derives the command and flag mappings from 42 ordinary Living Bomb pairs, 32 in the second mode and 52 shared attack pairs already present in the baseline. It reads the authored object ranks and terrain directly and restores the original physical frames for all 11 additions. Nine mutations are rejected. Two runs agree on the 371-byte stream, 175-byte ledger and receipt. Standalone level-two towers remain excluded. Hits, effects, synchronization and playback remain unverified.

## Reproduce

Use the original replay, gate and independent-well packages, historical timer curve, click catalogs, revival intervals and the stock Dragon Shire map. Supply the four controls above in any order. The scripts check their full SHA-256 digests, lengths and build identities. Use new paths for FRESH and REPORT.

```text
python fixed_attacks_98858.py TEN GATE WELLS CURVE CATALOGS observations INTERVALS STOCK INPUTS26517 FRESH REF1 REF2 REF3 REF4
python audit_fixed_attacks_98858.py TEN WELLS CURVE INTERVALS STOCK INPUTS26517 FRESH REPORT REF1 REF2 REF3 REF4
python -m unittest test_fixed_attacks_98858
```
