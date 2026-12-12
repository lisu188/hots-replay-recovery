# Greymane's shared point and unit orders

The 25,105-input baseline gains 154 physical orders from TEN. All are original event 27 attempts with ability link 31, index zero and flags 256. The projection uses link 26 in 98858, retains index zero and flags 256, and leaves the vector absent.

| Target | Added |
| --- | ---: |
| Recorded point | 121 |
| Anub'arak | 15 |
| Greymane | 8 |
| Kael'thas | 5 |
| Level-two radial wall, variant 5 | 3 |
| Level-two town hall | 2 |

## Distinguishing the two commands

The [earlier study](GLOBAL_POINT_ORDER_98785.md) established that link 31 was used in combat and that current attack and movement orders both had plausible team filters. It lacked a separate numeric Move witness. Five physical 98858 controls supply new evidence.

* The audit examines all explicit links below 40 with primary command index zero and absent command data. The sole link with both point and unit forms is 31 in TEN and 26 in each control. Those five controls contain 10,171 point and 8,606 unit issues on 26.
* The 98858 Core catalog enables Continuous on the default Move button. HeroesData enables UpdateTarget on move. The corresponding attack definitions have neither declaration. The AI library specifies index zero for both ordinary commands and three for AcquireMove, even though the mounted hero card puts AcquireMove and Attack in the same slot.
* In recording `24227a65`, 1,877 orders on link 24 target only points. All have bit 19 set. They own 12,479 later point updates on a unique same-user issue key, including 12,321 from the Greymane user. The same player also issued 426 point and 374 unit orders on link 26 while their own living Greymane was selected. Across all five controls no same-key updates matched the 18,777 link-26 orders, which all have bit 19 clear.
* TEN's link 31 has bit 20 clear. All 428 nonzero manager records whose most recent physical issue was this link have state one, consistent with the [historical descriptor analysis](COMMAND_DESCRIPTOR_HISTORY_98858.md). No hidden order is inserted.

This supports the numeric 31 to 26 correspondence and distinguishes the 24 movement family. Attack is the inferred catalog role. An individual order's execution, cause of damage and successful attack remain unverified.

## Scope of the projection

The converter requires a physical current command from a selected, living Greymane with the same primary index, target form and mapped flag word. Control `d8e53192` supplies 440 point and 362 unit examples at flags 256. No command mode is inferred from user options. The original XYZ, loop, player and sequence survive unchanged. Each unit also requires a live generation, opposing ownership, unambiguous original label and a typed current order at flags 256. Its tag retains the index and generation with a 22-bit generation field. Fixed structures require the exact historical placement. Mobile targets use their original snapshots with the [ground-height test](FRACTIONAL_SPELL_ORDERS_98858.md), predicted life, current life evidence and rejection of conflicting other-user positions.

Of TEN's 253 link-31 commands, 99 remain excluded. One Greymane point order lies on the caster's death loop. A further 61 unit orders fail the target checks. The remaining 37 belong to Kael'thas (7 point, 30 unit) and lack the same-hero ordinary-mode evidence used here. The reconstruction supplies no new synchronization values or playback evidence.

## Reproduction

```text
python common_attack_orders_98858.py TEN GATE WELLS CURVE CATALOGS observations/click-controls-98858.json GLOBAL_MEMBERS AI_LIBRARY INPUTS25105 FRESH CONTROL1 CONTROL2 CONTROL3 CONTROL4 CONTROL5 --workers 4
python audit_common_attack_orders_98858.py TEN WELLS INPUTS25105 FRESH CONTROL1 CONTROL2 CONTROL3 CONTROL4 CONTROL5 --workers 4
python -m unittest test_common_attack_orders_98858
```

Use the historical layout, timer curve, click catalogs and attackable wells from the unit-order work. The three global catalog members from the earlier study have the same content keys in the 98858 manifest. Pass their directory containing `mods` and the 98858 `ailib.galaxy`. Required control prefixes are `24227a65`, `d8e53192`, `61eb4dbe`, `2b50eb34` and `aa1bbeb5`. The scripts check all full lengths and digests.

Two runs produced identical 3,916-byte streams, 2,486-byte ordinal ledgers and aggregate reports. The independent audit reconstructs the same 154 entries from physical inputs, current labels and direct terrain reads. Wire SHA-256 is `a9fe704b86ed39d3434be3e9291a8ce49e8b492a104645d01fb6d99d809102ee`. Ledger SHA-256 is `54368a425041a61dfa593f35840512c6dad56fd6f5a369e32f8978c25c27971a`.
