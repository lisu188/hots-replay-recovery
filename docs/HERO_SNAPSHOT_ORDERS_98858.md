# Issued unit orders against primary heroes

[Generator](../hero_snapshot_orders_98858.py) · [Results](../observations/hero-snapshot-orders-98858.json) · [Independent audit](../audit_hero_snapshot_orders_98858.py) · [Audit results](../observations/audit-hero-snapshot-orders-98858.json)

The [25,906-input checkpoint](CHECKPOINT_25906_98858.md) includes 86 of TEN's 740 ordinary implicit orders on units. This branch preserves 151 more type-27 attempts. All 151 already contain a target, a sequence, an issuer and a tick. None requires reconstruction of an absent creator.

## Meaning of a position

Follow the [physical attack orders](COMMON_ATTACK_ORDERS_98858.md) policy for preserving the issuer's recorded position of the target. For every admitted order the game member contains the full XYZ snapshot. **Zero of these 151 snapshots have a same-tick second-user confirmation.** The [writer analysis](UNIT_SNAPSHOT_SOURCE_98858.md) shows why the measured position is treated as an input value. The later producer can use either an eligible resolved unit or a stored descriptor. The converter does not determine the live world position at the moment of execution. This branch makes a weaker claim about position than the [peer-confirmed slope study](FRACTIONAL_UNIT_ORDERS_98858.md).

Use the decoded source bank 10 starting empty, apply the removal masks and additions, and invalidate on resets or control-group writes. Require a single selected primary hero. Its latest selection anchor must be present in the parent and add exactly the corresponding generation in the widened representation. Check both actor and target using original ownership, birth identity, predicted lives, actual tracker lives and the [normal revival intervals](../input_revive_windows_98858.py). Reject ambiguous same-tick transitions. Retain the source XYZ only when every other same-tick observation of that tag agrees, including other observations by the same issuer. Require current placement bounds, exact X-first terrain height and the original selection and target type links.

The [98858 control report](../observations/unit-issues-98858.json) binds each current type to a selection, update and ordinary issue. The [life controls](../observations/click-controls-98858.json) and [additional observation](../observations/extra-target-clicks-98858.json) supply the target life checks. Each admitted order has a positive issue key unique for that user and unchanged optional fields other than the absent vector added by the newer layout.

| Target | Current link | Current matching issues | Current recordings | TEN added |
|---|---:|---:|---:|---:|
| Anub'arak | 468 | 979 | 4 | 48 |
| Greymane | 614 | 387 | 4 | 33 |
| Kael'thas | 632 | 41 | 1 | 38 |
| Sonya | 542 | 214 | 1 | 16 |
| Tyrande | 850 | 63 | 1 | 16 |

Of the 654 remaining orders examined, sequential checks excluded 49 on shape or reuse, 324 without a live primary target, 12 without a suitable projected selection, two on issuer life, 39 with contradictory coordinates, and 77 at the final type, life or terrain checks. Other players' values never replace the issue coordinates.

## Reproduction

Use the [unit issue inputs](UNIT_ISSUES_98858.md), the repository observations folder and the historical timer evidence for TEN. The output directory must be new.

```text
python hero_snapshot_orders_98858.py TEN GATE WELLS CURVE CATALOGS observations INTERVALS INPUTS25906 FRESH
python audit_hero_snapshot_orders_98858.py TEN WELLS CURVE INTERVALS observations INPUTS25906 FRESH
python -m unittest test_hero_snapshot_orders_98858
```

Two runs produced the same 4,584-byte stream and 2,470-byte ordinal ledger. The separate audit rebuilt the 151 projected orders from the source and rejected 20 corruptions. These additions supply no activation, checksum, synchronization or playback evidence.
