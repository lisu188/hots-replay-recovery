# Point updates after ordinary unit orders

The [26,125-input baseline](CHECKPOINT_26125_98858.md) contains fourteen ordinary unit orders that support 24 additional point updates and fourteen state-zero closes. Each of the 38 physical records gains only its issuing command's sequence. All original aim coordinates, senders and times are preserved.

## Assignment

In each per-user history of types 25, 27, 28, 29 and 101 through 105, require at least three loops between the previous event and a projected implicit type-27 unit order. The order uses historical flags 0x100108 and has no ability, group, vector or other unit. Key K is a new high with no second original use. Its only projected use is the issuer.

Require one or more unkeyed type-104 updates and then a keyless state-zero close. Every event in this run must be absent from the parent. Mixed unit updates, resets and partial runs fail. End the search at a later state-two record on K+1. A prefixed type 104 or 105 must immediately precede that record in global input order and share its key and loop. No other original use of K+1 is permitted and the projection cannot already contain it. The later boundary and its optional prefix stay outside this extension. There are ten point prefixes, three unit prefixes and one bare boundary.

The [generator](../unit_point_runs_98858.py) checks the selected actor against the projected selection. The actor and original target remain alive under the same ownership through the close. No interval crosses a conflicting normal-revival window. Both map packages agree on every terrain sample. Unit snapshots match ground height or the [4,096 elevation](BRIGHTWING_ALTITUDE_98858.md) for Brightwing. Point updates are aim coordinates. Their Z values differ from sampled ground by between −39 and +38 and are preserved exactly. The smallest measured squared XY displacement from the unit snapshot to a first point or between consecutive points is 5,731,349. The same [65,536 threshold](POINT_THRESHOLD_CONTROLS_98858.md) is applied conservatively to both.

## Masked controls

The [control scan](../unit_point_controls_98858.py) sees only event type, tick, ordinary issue shape and type-27 keys before scoring. It uses two unique consecutive ordinary issue keys with a unit issuer, at least one type 104 and one close. The next ordinary issue must occur on a later loop than the close. The gap before the issuer uses the preceding filtered event regardless of type. Modern recordings contain ordinary issues at the right boundary. The historical branch uses state two as a boundary under the [earlier interval rules](ORDINARY_CLOSURES_98858.md).

| Build | Recordings | Intervals | Correct points | Correct closes | Absent close keys |
|---|---:|---:|---:|---:|---:|
| 66488 | 1 | 92 | 262 | 0 | 92 |
| 67679 | 1 | 104 | 174 | 104 | 0 |
| 68509 | 1 | 81 | 98 | 81 | 0 |
| 75589 | 1 | 4 | 6 | 4 | 0 |
| 98785 | 14 | 1,263 | 2,130 | 1,263 | 0 |
| 98858 | 57 | 4,241 | 6,493 | 4,241 | 0 |

All 9,163 point keys and 5,693 recorded close keys match K across 5,785 intervals. With exactly two preceding loops, one of 5,714 points uses another key. The [control receipt](../observations/unit-point-controls-98858.json) records the example under `7e4a58a2`. These comparisons reuse earlier cohorts and support an inference about missing keys. They do not establish command execution, simulation, synchronization or playback.

## Reproduction

Use the [same paths and controls](SPACED_POINT_CONTROLS_98858.md) as the prior point-origin study. The generator checks the normalized control receipt digest.

```text
python unit_point_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json PUBLIC HANAMURA CONTROLS --workers 3
python unit_point_runs_98858.py TEN GATE WELLS INTERVALS INPUTS26125 FRESH --controls CONTROLS
python audit_unit_point_runs_98858.py TEN INPUTS26125 FRESH
python -m unittest test_unit_point_runs_98858
```

The [independent reverse audit](../audit_unit_point_runs_98858.py) starts at physical state-two boundaries. It recovered five one-point runs, eight two-point runs and one three-point run, and [rejected ten mutations](../observations/audit-unit-point-runs-98858.json). Both builds produced byte-identical [receipts](../observations/unit-point-runs-98858.json), 493-byte streams, 663-byte ordinal ledgers and issue links. Stream SHA-256 is `8fb4306ad6954f30e49f3c68b585b55e98b86b88215476d7c1ad6d252f0d6917`.
