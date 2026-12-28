# TEN orders and update fields targeting camp defenders

This projection adds **201 recorded attempts**. It also recovers **854 detached targets** whose issuing input remains unresolved. [Order receipt](../observations/defender-targets-98858.json) · [Field receipt](../observations/defender-fields-98858.json) · [Current types](MOBILE_TARGET_CONTROLS_98858.md) · [Current spell forms](DEFENDER_ORDER_CONTROLS_98858.md)

| Target | Old and new type links | Orders added | Targets detached |
| --- | --- | ---: | ---: |
| Melee knight | 527 → 290 | 101 | 247 |
| Ranged mage | 528 → 291 | 38 | 198 |
| Siege giant | 559 → 315 | 62 | 409 |

## Evidence

* The two maps agree on 16 initial slots in five camps and on the complete elevation grid. The adapted script contains the historical opening scheduler, registration and timer callback. The [camp clock](LEGACY_CAMP_WAVE_LIFETIMES.md) still predicts all 46 birth tuples after hiding neutral births. Its forecast is unchanged without using defender deaths. Removing the Dragon Knight delay causes ten misses.
* The physical targets resolve to 38 distinct historical units. The tracker interval must begin strictly before the request. Both owners are 15, the flags are 111 and the timer is zero. All snapshots of the same unit in the same loop must agree. Each accepted position passes two independent terrain readers. The recorded XYZ is copied without adjustment. One giant order exceeds the terrain by 8,192 fixed units and one update by 6,832. Both stay unresolved.
* Each order has a mapped selection and a living hero controlled by the original issuer. There are 110 implicit orders, 81 Slams, two Darkflight requests and eight Living Bomb attempts. The mapping for each issuer and mode already appears in the 27,067-event parent. The 80 modern recordings provide direct defender examples for the first two spells. For Living Bomb the evidence is split between the spell on other units and the ordinary defender type on other orders. The converter preserves the attempt. Its effect on the target remains unknown. Six Kael'thas ordinary attacks lack the matching current mode and stay out.
* Three Sonya keys appear twice. The pair members are identical apart from time, span one to three loops and have no manager or update reference anywhere for that user and key. Both physical orders survive.
* Tags preserve the old logical index and generation using the wider 22-bit recycle field. Target allocation, movement and success of the orders are unverified. These bytes cannot establish synchronization.

## Detached update data

Of the 854 new fields, 508 have no sequence in the source and 346 have an explicit sequence. None has an earlier issued command on that sequence in the projected data. The output contains 5,640 detached targets including 27 targets already represented by full inputs. No field becomes a complete input in this step. The earlier 18 conflicting observations remain excluded. Twelve of the new giant snapshots have a matching second user.

Both independently generated sets of seven files match byte for byte. The audit reconstructs the 6,331 order bytes and the 3,288 ordinal bytes, reads the 154-bit fields with an independent bit layout and restores all previous 4,786 target records. It rejects 22 order or index changes and 23 field or index changes.

```text
python defender_targets_98858.py TEN LEGACY GATE WELLS CURVE CATALOGS observations INTERVALS INPUTS27067 FIELDS4786 FRESH
python audit_defender_targets_98858.py TEN WELLS CURVE INTERVALS observations INPUTS27067 FIELDS4786 FRESH
python -m unittest test_defender_targets_98858
```

LEGACY is the 41810 Dragon Shire map. Use the same gate, adapted map, curve, catalogs and interval evidence as the earlier hero targets. INPUTS27067 is the [prior composition](CHECKPOINT_27067_98858.md). FIELDS4786 is its previous detached target directory. The output separates orders and fields so that neither the manager nor an update is synthesized from the target alone.
