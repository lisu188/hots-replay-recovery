# Accounting for TEN game events on build 98785

The auditor visits each of the 104,257 input events in the original 41810 game member. It joins each admitted event to its exact original ordinal, game loop, wire user and event type. It compares all decoded payload fields recursively, re-encodes each admitted source frame at its actual enclosing delta, and checks the named target decoder against the independently recovered game codec. It checks that both target readers finish at the final represented input.

The public report lists admitted and omitted counts for every original event type, and field paths and counts for changed payloads. The optional private output contains the inclusive ranges of omitted ordinals and the before/after values of every decoded payload change. Users can recover unchanged values from the digest-pinned source. A field that was added with an empty value is recorded separately from an existing field whose value changed. Time deltas introduced by removing intervening events are accounted for using absolute loops.

Pass the expected game and ledger SHA-256 values from the independent converter receipt. The source and target format checks establish the recorded input correspondence. The converter's separate evidence and the target simulation determine whether each projected field will have its historical effect. [First-tier audit](../observations/game-audit-first-tier-98785.json) · [Command projection audit](../observations/game-audit-point-sessions-98785.json)

```text
python audit_game_projection_98785.py TEN SOURCE_ORDINAL_DIRECTORY GAME_SHA256 LEDGER_SHA256 --private-delta FRESH_PRIVATE_FILE
```
