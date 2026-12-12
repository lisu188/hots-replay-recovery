# Seismic Slam, Living Bomb and Dragon Knight Punt on live heroes

[Generator](../slam_altitude_98858.py) · [Receipt](../observations/slam-altitude-98858.json) · [Independent audit](../audit_slam_altitude_98858.py) · [Audit counts](../observations/slam-altitude-audit-98858.json)

Fourteen previously unrepresented physical type-27 attempts extend the [26,099-input baseline](CHECKPOINT_26099_98858.md). Each is an original issue on an opposing, live primary hero. No adjacent orders or manager states are inferred.

| Ability and target | Link 41810 → 98858 | Flags, hex | Rows | Prior translated mode | Current selected caster examples |
|---|---|---|---:|---:|---:|
| Seismic Slam on Brightwing | 261 → 261 | 200100 → 100100 | 4 | 52 | 156 |
| Living Bomb on Brightwing | 572 → 387 | 200100 → 100100 | 6 | 24 | 81 |
| Living Bomb on Tyrande | 572 → 387 | 100 → 100 | 3 | 39 | 76 |
| Dragon Knight Punt on Brightwing | 274 → 89 | 100 → 100 | 1 | 9 | 15 |

The last column counts matching selected caster, ability, mode and opposing live unit targets across eight 98858 recordings. Separate explicit snapshots confirm Brightwing link 470 in 63 cases and Tyrande link 850 in 13. **No recording in this sample supplies the exact combination of caster mode and target hero in the table.** These are independent checks of the command and target fields. Their combination is inferred.

## Admission

* Require a single selected caster, a matching projected selection, a living actor owned by the sender and a physical primary ability with index zero, absent command data and no optional group, other unit or vector. Check its mapping against both a pre-existing translated mode and the [Slam](../observations/slam-targets-98858.json), [Living Bomb](../observations/audit-fractional-spell-orders-98858.json) or [Punt](DRAGON_ORDERS_98858.md) evidence.
* Use the original player-local sequence. It must exceed all earlier explicit references and occur once across events 27, 103, 104 and 105 for that user. The projected history must leave it unused. Ordinal 17,318 skips a key. The skipped key stays unresolved.
* Require an enemy live hero generation, matching owner pair, target flags 111 and timer zero. Hero lives must agree with the historical prediction and stay outside conflicting normal revival intervals. Reject any disagreement among recorded snapshots of the same generation at the same tick, including two positions from the same user.
* Require [Brightwing's exact 4,096 elevation](BRIGHTWING_ALTITUDE_98858.md) or Tyrande's exact ground height on the historical grid, using X-first interpolation. Keep the original XYZ. One additional Living Bomb attempt on Brightwing at the expected height conflicts with another same-tick position. Two more are 4,113 and 12,288 above ground. All three are withheld.

For the Punt at ordinal 17,335, the tracker records activation and assignment to player 8 at loop 2,514. The sole selected vehicle at ordinal 13,374, loop 2,515, has index 57 and generation 1. Its translated selection also exists. The physical issue occurs at loop 3,245 before the recorded death at 3,362. Its key 489 is the only explicit reference to that key by this user. The previous high is 488 and the following physical issue uses 494. The audit reconstructs the vehicle's owner interval independently. No change to vehicle allocation or upkeep is made.

The caster and target checks do not prove successful casts, simulated positions, synchronization or native playback. The other 126 absent Slam attempts comprise 119 without a supported live primary target, one conflicting position and six missing target or terrain evidence. The three Nova and three Kael'thas cases in that last group remain excluded. Other abilities require their own evidence.

## Reproduction

Use the historical gate and well maps, timer curve, click catalogs and normal revival intervals from the prior hero projection. The audit requires the eight original 98858 references identified by SHA-256 prefixes `24227a65`, `d8e53192`, `4dc5914f`, `a5a1ea96`, `efae33cc`, `d7f881b8`, `61eb4dbe` and `dfd8454e`. Full hashes and lengths are verified.

```text
python slam_altitude_98858.py TEN GATE WELLS CURVE CATALOGS observations INTERVALS INPUTS26099 FRESH
python audit_slam_altitude_98858.py TEN WELLS CURVE INTERVALS INPUTS26099 FRESH REPORT REFERENCE1 REFERENCE2 REFERENCE3 REFERENCE4 REFERENCE5 REFERENCE6 REFERENCE7 REFERENCE8
python -m unittest test_slam_altitude_98858
```

Two runs returned identical 471-byte streams, 231-byte ledgers and reports. The audit rebuilt the 14 orders independently, recovered each source frame by inverse translation and rejected eight corrupted variants. Wire SHA-256 is `25f84c64558bc04a1c0964e0857c3e5fd102173d34def149adab6e771b05578f`.
