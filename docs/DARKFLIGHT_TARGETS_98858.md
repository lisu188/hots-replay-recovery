# Darkflight attempts on Brightwing

Four Greymane unit commands targeting Brightwing pass all checks beyond the 26,099-row baseline. Each original command uses ability 551, index zero and flags 256. The projection uses ability 354, retains the flags, translates unit link 64 to 470, widens the generation field to 22 bits and marks the vector absent. The original owner fields, XYZ, loop and sequence remain intact.

The [Greymane order evidence](GREYMANE_UNIT_ORDERS_98858.md) supplies the command card and mode mapping. The generator verifies the card and map overrides again, checks prior converted instances and rereads the three selected Greymane controls. Control `d8e53192` contains 48 qualifying Darkflight attempts at flags 256. The other two controls contain 81 attempts at flags 1048832. All three include Darkflight before the heroic purchase. The [Brightwing observations](../observations/brightwing-altitude-98858.json) independently supply unit link and height evidence. No control is assumed to demonstrate this entire caster and target combination.

For each retained attempt the latest selected primary Greymane is present in the parent. The original owner, generation, life history and prediction agree for caster and target, outside the normal revive conflicts. No other user or issuer snapshot contradicts the position on that loop. Each original Z equals the two-stage X-first terrain sample plus 4096. The command key is unique among that user's original events 27 and 103–105 and unused in the parent.

The [receipt](../observations/darkflight-targets-98858.json) accounts for 24 remaining physical hero attempts in this pass. Eight lack a corresponding command mode, two lack target evidence in this reference set, four have contradictory positions and six fail the height check. In particular, observed Go for the Throat flags 1048832 cannot confirm the historical flag-256 cases.

```text
python darkflight_targets_98858.py TEN GATE WELLS CURVE CATALOGS INTERVALS observations HISTORICAL_ROSTER GENNDATA_XML INPUTS26099 FRESH D8E53192 BA284FFC 24227A65 --workers 2
python -m unittest test_darkflight_targets_98858
```

Use the historical gate layout, attackable-wells map, historical timer curve, extracted click catalogs, private revive intervals, pinned 41810 roster and current Greymane XML. The three replay paths may be supplied in any order. An explicit `--altitude FILE` can select another copy of the same pinned height evidence.

The stream is 136 bytes with SHA-256 `1592c630a1355c43d803579b90062c4b5e4cdf27c53d418be0724883456e384f`. The 65-byte ordinal ledger has SHA-256 `6191235fb4e4b5608308a1bee499485bd9cee41d54b22aa682919869886aef44`. Execution, resulting positions, synchronization and playback remain unverified.
