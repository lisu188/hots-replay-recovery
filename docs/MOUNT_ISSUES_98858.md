# Mount, Dismount and Hearthstone attempts

The detached stream adds 197 original TEN inputs to the 24,841-event baseline. Each has an explicit link, primary command index, empty target, absent auxiliary fields, an original sequence and a selected, living hero under the issuing player's control. The original loop, sequence and player survive unchanged. The projected payload adds an absent vector and changes the following fields.

| Action | TEN → 98858 link | TEN flags → 98858 flags | TEN attempts | Matching current commands |
| --- | --- | --- | ---: | ---: |
| Mount | 348 → 111 | 0x100100 → 0x100 | 167 | 1,543 |
| Dismount | 347 → 110 | 0x100100 → 0x80100 | 1 | 7 |
| Hearthstone | 391 → 115 | 0x100100 → 0x100 | 29 | 68 |

## Identifying the commands

The independent audit takes all explicit untargeted primary orders and keeps links used by at least five distinct wire users in every recording within each of three groups. Exactly two links survive in each group. The first is more frequent in every recording. Only the first is ever followed by an untargeted primary command with the preceding link number, comparing adjacent explicit abilities for the same user. The counts across the three groups are 7, 19 and 3. The second link has a distinctive camera signal.

| Physical build | Recordings | More frequent / less frequent link | Orders on these links | Camera returns after less frequent link | Dismount orders |
| --- | ---: | --- | --- | ---: | ---: |
| 41810 incl. TEN | 2 | 348 / 391 | 353 / 63 | 54 | 6 |
| 42178 | 1 | 348 / 391 | 43 / 33 | 11 | 9 |
| 65006 | 1 | 113 / 119 | 404 / 26 | 6 | 9 |
| 66488 | 1 | 113 / 119 | 247 / 23 | 2 | 0 |
| 68509 | 1 | 113 / 119 | 570 / 36 | 23 | 15 |
| 98858 | 5 | 111 / 115 | 2,131 / 102 | 21 | 8 |

Hearthstone has a six-second cast in the current data, corresponding to 96 loops. The camera check uses the issuing player's single opening hero birth location from the tracker. Within 88–105 loops after the order, it looks for successive recorded camera targets jumping from over 25 map units away to within 10. These are identification thresholds. Of the three candidate links per build, only the less frequent member of the pair ever produces this signal. This accounts for 117 orders, including 23 of TEN's 29 Hearthstone attempts. A camera jump corroborates the classification without establishing cast success.

The 98858 `StormHeroMounted` card binds Mount and Dismount to the Mount slot, and Hearthstone to the Hearth slot. The ability declarations place Dismount immediately before Mount, with the three attacks AttackAlly, StormMercenaryAttack and RegenGlobeAttack between Mount and Hearthstone. This independently matches 110, 111 and 115. The earlier numbering differs. The link correspondence is an inference from the combined evidence.

## Why bit 19 differs

The [historical descriptor study](COMMAND_DESCRIPTOR_HISTORY_98858.md) identifies bit 20 of the historical command and bit 19 of later commands as predictors of nonzero manager state. TEN has 55 state-two records after Mount as the last physical issue and seven after Hearthstone. These records do not establish another 62 orders.

On the [public transition recordings](PUBLIC_COMMAND_TRANSITION.md), all 700 orders on 113 and 119 in 65006 and 66488 have bit 19 set. All 606 in 68509 have it clear. All 15 Dismount orders in 68509 retain the bit. In the five 98858 controls, the bit is clear on 2,233 Mount and Hearthstone orders and set on all eight Dismount orders. The projected flags use the observed ordinary mode without adding bit 25.

The current `CAbilEffectInstant` Execute button defaults to Continuous enabled. Mount and Hearthstone explicitly disable it. Dismount inherits the default. The projection uses this split only on these three observed roles. The exact patch and the native code path joining this XML field to the command flags remain unverified. No manager, repeat, implicit order or target update is added. Successful effects, synchronized simulation and playback remain open.

## Reproduction

The generator and audit take the same 11 SHA-256-pinned recordings in any order. The current XMLs are the global `AbilData.xml` and `UnitData.xml` from HeroesData. The ability content key `f7c33faadc2a1c0b8f5eb8bd755257df` is unchanged from the stored 98785 member and matches the 98858 catalog. The unit content key is `473620e63b559c5f6a66d4b7802ab68a`. Supply the adapted attackable-wells map for the local override check.

```text
python mount_issues_98858.py ABIL_XML UNIT_XML WELLS INPUTS24841 FRESH TEN OLD41810 OLD42178 B65006 B66488 B68509 CONTROL1 CONTROL2 CONTROL3 CONTROL4 CONTROL5
python audit_mount_issues_98858.py INPUTS24841 FRESH TEN OLD41810 OLD42178 B65006 B66488 B68509 CONTROL1 CONTROL2 CONTROL3 CONTROL4 CONTROL5
```

Two fresh runs produced identical 2,848-byte wires, 3,243-byte ledgers and aggregate receipts. Wire SHA-256 is `b28c29389b8af1da03d9aa9d97fb36a8ba7fdedaebb2666211156db9777f8d5a`. Ledger SHA-256 is `4900d3876b4f5a6997f4f116d91cb7c7703845225bde16921933b9dff0d24494`.
