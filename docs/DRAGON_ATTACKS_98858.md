# Dragon Knight attacks and targets

The [26,639-input checkpoint](CHECKPOINT_26639_98858.md) gains 17 physical event-27 orders. The user, sequence, loop, recorded coordinates and ordinal remain intact. All explicit attempts retain flags 256 and primary index zero. Implicit orders change flags 1048840 to 524552. The new vector is absent and every unit target retains the same slot and generation in the wider layout. [Measurements](../observations/dragon-attacks-98858.json) · [Independent audit](../observations/audit-dragon-attacks-98858.json)

| Issuer | Target | Ability link | Added |
|---|---|---|---:|
| Pilot | Point | 198 → 71 | 2 |
| Pilot | Level-two fort | 198 → 71 | 4 |
| Pilot | Sonya | 198 → 71 | 2 |
| Pilot | Sonya or Kael'thas | Implicit | 2 |
| Opponent | First active Dragon Knight | Implicit | 4 |
| Kael'thas | First active Dragon Knight | 572 → 387 | 3 |

## Orders from the pilot

The [Dragon Knight card](DRAGON_ORDERS_98858.md) inherits the attack slot from StormVehicle. The current XML places StormVehicleAttack 18 declarations before VehicleDragonPunt. This matches the spacing between 71 and 89. In the complete selection history of active pilots, a single explicit family has both point and unit targets. That family is 198 in TEN and 71 in each of the three references. At flags 256, recordings `3b8e4755` and `d8e53192` supply 16 point and 35 unit examples. The three recordings also supply 270 implicit pilot orders directed at units.

All ten pilot orders occur under the third activation. The actor is established from the original pilot transfer and a single selected live vehicle. These orders carry no vehicle tag in their payloads. The [later vehicle allocation](LATER_DRAGON_CYCLES_98858.md) and its selection remain unresolved. Fort and hero targets use established type, placement, owner and life checks. Two point orders preserve the original aim coordinates directly. Seven further pilot orders fail target checks, including minions, a mercenary, standalone towers and conflicting or off-height hero positions.

## Orders aimed at the Dragon Knight

The adapted map independently predicts the opening neutral statue at slot 57, generation 1. Its pilot takes control at loop 2514 and it dies at 3362. Require an issue strictly inside this interval, a living selected opponent, matching terrain and no conflicting position. The original snapshots name pilot 8 for both control and upkeep. In the current references control follows the pilot and upkeep follows the team. The conversion retains control 8, derives upkeep 12 from the pilot's team and changes the vehicle link from 67 to 29. No later vehicle is used as a target.

Three references supply 91 opposing implicit commands under the first activation. They cover pilots on both teams. Recording `3b8e4755` also supplies three explicit ordinary-mode attacks on this vehicle. The three [Living Bomb](KAEL_BOMB_TARGETS_98858.md) attempts combine separate ability-mode and target evidence. There is no direct witness for Living Bomb on a piloted Dragon in the three recordings. The remaining six opening-vehicle commands include two Nova abilities, two height mismatches, an earlier referenced key and an order after death.

Two runs agree on the 530-byte stream, 283-byte ledger and receipt. The independent audit restores all 17 original frames and rejects ten mutations, including changing upkeep back to the pilot. Order execution, simulation checksums and playback remain unverified.

## Reproduce

Use the original replay, gate and independent-well packages, timer curve, click catalogs, revival intervals, global command catalogs and stock Dragon Shire map. The three controls have hash prefixes `3b8e4755`, `d8e53192` and `4dc5914f`. Supply them in any order. The scripts check their full hashes and sizes. Use fresh output paths.

```text
python dragon_attacks_98858.py TEN GATE WELLS CURVE CATALOGS observations INTERVALS GLOBAL_CATALOGS STOCK INPUTS26639 FRESH REF1 REF2 REF3
python audit_dragon_attacks_98858.py TEN WELLS CURVE INTERVALS STOCK INPUTS26639 FRESH REPORT REF1 REF2 REF3
python -m unittest test_dragon_attacks_98858
```
