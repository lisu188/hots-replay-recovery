# A point command closed before one explicit issue

[Generator](../interposed_closes_98858.py) · [Branch receipt](../observations/interposed-closes-98858.json) · [Masked comparison](../interposed_controls_98858.py) · [Control counts](../observations/interposed-close-controls-98858.json)

Five physical type-103 state-zero records in TEN receive their preceding point command's key. All fifteen surrounding type-27 orders and six intervening point updates were already in the [25,901-input parent](CHECKPOINT_25901_98858.md). The branch changes only the missing sequence fields. It supplies no order, target, activation or synchronization record.

## Selection

Retain 25, 27, 28, 29 and 101 through 105 in physical order per player. Read the original history before checking projected records. Require this uninterrupted sequence.

1. An ordinary point issue K, flags 0x100108, without ability, group, vector or other unit.
2. Zero or more keyless point updates, then a keyless state-zero close on a later loop than the issue.
3. An explicit primary issue K+1 strictly after the close. Allow a point target or no target, legacy flags 0x100 or 0x200100, command index zero, no command data and no optional group, vector or other unit.
4. An ordinary point issue K+2 at or after the explicit issue's loop.

K must be above all previous explicit references. Each of the three keys must occur exactly once across all original issues, managers and target updates for that player. The projected history of K must consist of its issuer and the exact prefix updates. Require both later keys to start at their recorded issues. Compare all three projected orders and each update with the source, accounting for the previously assigned explicit link, current flags and absent vector. The inferred key must be reversible to the source bytes.

A single close between ordinary orders is insufficient by itself. Intervening active orders before the close, reset boundaries, reused keys, gaps, unprojected anchors and longer suffixes are outside this branch. In particular, ordinal 98,930 has no intervening issue on K+1 and neither following order is in this parent. In two broader 66488 intervals, an active interposed issue precedes the close and a later target update still names K. Both fail the sequence above.

## Masked controls

Separate histories by user. The comparison sees issue keys, target forms, loop order and manager states. It hides every update and close key during selection, so uniqueness and high-water comparisons in the controls use issue keys only. The older source has the stronger explicit-reference and parent checks above. Each modern input member and frame index is pinned. Transition and historical recordings use full named decodes. The two independent 41810 recordings are the first two by increasing full digest in the historical control cohort.

| Build | Recordings | Windows | Observed point keys | Observed close keys |
|---|---:|---:|---:|---:|
| 41810 TEN | 1 | 26 | 0 | 0 |
| 41810 controls | 2 | 70 | 0 | 0 |
| 66488 | 1 | 368 | 1,983 | 0 |
| 67679 | 1 | 511 | 4,132 | 511 |
| 68509 | 1 | 1,015 | 2,021 | 1,015 |
| 75589 | 1 | 0 | 0 | 0 |
| 98858 | 57 | 26,644 | 115,481 | 26,644 |

Every observed child key equals K. The unkeyed matches show that the same order structure exists in 41810. The five TEN assignments also have direct 98858 matches by current explicit flags, target form, prefix length and whether the two later orders share a loop.

| Current flags | Explicit target | Prefix length | Same loop | TEN closes | 98858 windows | Recordings |
|---|---|---:|---|---:|---:|---:|
| 0x100 | None | 3 | Yes | 1 | 1 | 1 |
| 0x100 | Point | 1 | No | 1 | 3,092 | 52 |
| 0x100 | Point | 2 | No | 1 | 1,170 | 49 |
| 0x100100 | Point | 0 | No | 2 | 3,071 | 55 |

Ordinal 4,421 has only one exact match, in control `5c1d04ad`. Without restricting the prefix length, 72 current windows have the same untargeted mode and same-loop pair. This comparison checks the event form and key assignment. It cannot identify the original missing sequence directly or establish command admission, game state, synchronization or playback.

## Reproduction

Use the historical command descriptor study's manifest and public transition directory, the separate Hanamura directory and the frame directories from the ordinary command census. The modern scan reads cached frame indices serially.

```text
python interposed_controls_98858.py TEN HISTORICAL_PATHS PUBLIC HANAMURA ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json CONTROLS_JSON
python interposed_closes_98858.py TEN INPUTS25901 CONTROLS_JSON FRESH
python audit_interposed_closes_98858.py TEN INPUTS25901 FRESH
python -m unittest test_interposed_closes_98858
```

Two fresh runs produced identical 40-byte streams, 84-byte ordinal ledgers, issuer links and aggregate reports. The [independent backward audit](../observations/audit-interposed-closes-98858.json) recovered the same five closes and rejected three mutations. Wire SHA-256 is `4c2e626fc44a587e535607cd2498f868e51c284be84447c1c6216ebf2cef9cbb`.
