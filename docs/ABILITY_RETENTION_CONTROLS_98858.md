# Which order keys get referenced again?

Read the [static retention rules](ABILITY_RETENTION_98858.md) alongside the [recording counts](../observations/ability-retention-22-98858.json). For each user, count only keys issued once and never referenced by a manager or update before issue. Include explicit commands with index zero, absent command data and no vector, other unit or group. Check the physical bytes of the order and of every subsequent type 103, 104 or 105 reference. Count each issued key once even if it has several later references.

| Recording set | Bit 19 clear | Later reference | Bit 19 set | Later reference |
| --- | ---: | ---: | ---: | ---: |
| 57 on 98858 | 327,032 | 221 | 48,618 | 48,618 |
| 23 more on 98858 | 139,925 | 142 | 14,409 | 14,409 |
| 14 on 98785 | 82,260 | 72 | 12,667 | 12,667 |

A rule based solely on a clear bit fails. The first 57 recordings show exceptions at links 24, 328, 701, 753, 958 and 1339. The next 23 show them at 701 and 1339. The receipt retains every observed exception by link, flags and target kind.

The 22 combinations considered for contiguous TEN state-one pairs appear 19,120 times in the first group. The second group covers 18 of them with 13,129 orders. The older build covers 11 with 3,068 orders. Across these samples zero of the matching orders has a later reference. That observation cannot distinguish rejection, immediate completion and a retained order without subsequent input. It cannot establish the meaning of state one, justify removing a manager, or establish that a chain of fresh keys would stay synchronized. This step admits zero inputs.

## Reproduction

Use the [original control inventory](ORDINARY_COMMAND_CENSUS_98858.md) and its four frame directories. The second command reads all 23 additional 98858 recordings, regenerates their indexes in a fresh directory and rejects repeated game streams. Twelve are bound by the December report and eleven by whole-recording lengths and SHA-256 in the validation script. The reduction verifies the two complete intermediate receipts and emits the compact published one.

```text
python ability_retention_controls_98858.py ALL76 FRAMES ADDITIONAL FRESH HOLDOUT observations/single-prefix-controls-98858.json FIRST
python ability_retention_validation_98858.py observations/december-interval-check-98858.json FIRST observations/single-prefix-controls-98858.json INDEX LAST REPLAY_1 ... REPLAY_23
python ability_retention_summary_98858.py FIRST LAST OUT
python -m unittest test_ability_retention_controls_98858
```
