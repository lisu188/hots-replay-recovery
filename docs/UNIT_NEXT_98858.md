# Unit updates after physical ordinary orders

The [26,517-input parent comparison](../observations/unit-next-98858.json)
finds 204 projected ordinary orders immediately followed by a run of keyless
updates with at least one missing type 105. Of the 308 missing unit updates,
271 have detached targets. **No new input, sequence assignment or close** is
justified by this test.

## Masked controls

[The control scan](../unit_next_controls_98858.py) hides update and manager
keys. In each user's history of 25, 27, 28, 29 and 101 through 105, require an
ordinary unit issue with a fresh high key K, a contiguous run of 104 and 105
with at least one 105, a state-zero close, and a later-loop ordinary physical
issue on K+1. Both issue keys must occur once among that user's type 27s.
Predict K for every update. The spaced subset requires at least three loops
since the preceding filtered event.

| 75 recordings across six builds | Runs | Units | Wrong unit keys | Points | Wrong point keys |
|---|---:|---:|---:|---:|---:|
| All gaps | 3,615 | 3,813 | 0 | 517 | 2 |
| Spaced subset | 1,014 | 1,071 | 0 | 181 | 0 |

Both wrong points occurred on 98785 in recording `7e4a58a2`. Of the 56
same-tag comparisons between adjacent unit targets across all gaps, **zero**
used an in-range nonzero tag. No consecutive identical snapshot appeared.
The [control results](../observations/unit-next-controls-98858.json) use
previously studied cohorts. No historical 41810 key is observed in this test.

## TEN comparison

[The source scan](../unit_next_98858.py) binds the issue to the projected
order and checks the original and detached target records. It requires the
three-loop gap, one original and one projected use of K, every intervening
update and the keyless close absent from the parent, and a later K+1.
The right boundary can be a physical ordinary order or an adjacent same-loop
keyed update and state-two manager. The latter is historical evidence only.
A selection, reset, extra manager, competing issue or reused key interrupts
the run. Known prior position conflicts are excluded.

Of 63 bounded runs, eight lack usable detached evidence. All 55 remaining
runs contain consecutive unit targets with the same tag. Two are mixed runs,
16 have changed unit snapshots, and 37 contain 58 exact repetitions of the
issuer snapshot in both old and translated form. Every exact run ends at
a paired boundary. The private evidence ledger preserves each original
ordinal and tick with its candidate issue. It does not emit a duplicate,
suppress an input or assert ownership. The [static equality comparison](UNIT_TARGET_EQUALITY_98858.md)
and the absence of matching physical controls leave both choices unresolved.

## Reproduction

Use the [same inventory and transition controls](SPACED_POINT_CONTROLS_98858.md)
and the 4,786-field directory. Two runs against a fresh output directory
each produced the same ledger and receipt.

```text
python unit_next_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json PUBLIC HANAMURA CONTROLS
python unit_next_98858.py TEN INPUTS26517 FIELDS4786 CONTROLS FRESH_DIRECTORY
python -m unittest test_unit_next_98858
```
