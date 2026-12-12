# Closing recorded Anub'arak abilities

The [projection](../observations/held-ability-closes-98858.json) adds 35
state-zero events to the [26,715-input parent](CHECKPOINT_26715_98858.md).
Their physical 41810 frames have no sequence. The only change is to supply
the issuing order's key. All 35 immediately follow [translated Anub'arak
orders](ANUB_ORDERS_98858.md). E reactivation (491 → 213) accounts for 18,
and Harden Carapace (493 → 215) for 17.

## Admission

Retain 25, 27, 28, 29 and 101 through 105 in physical order per user.
Start at an earlier state-zero close. Allow either no intervening events
or only already projected explicit non-hold orders, preserving their keys,
with flags 0x100 or 0x200100 in TEN and 0x100 or 0x100100 after projection.

* Require at least three loops since the previous retained event. The
  issuing type 27 must have a fresh unique key K, flags 0x100100 → 0x80100,
  an explicit ability at index zero with absent command data, no target,
  group or other unit and an absent projected vector. Verify its entire
  projected payload, selected primary hero, ownership, life through the
  close and absence of conflicting revive windows.
* The next event must be a keyless state-zero close after one to three
  loops. The following boundary must be at least one loop later on Q equal
  to K+1 or K+2. There are 26 recorded orders and nine [state-two
  boundaries](BOUNDED_AIM_98858.md). A paired target must be globally
  adjacent to state two with the same loop and key.
* Require no other original or projected references to K. In the three
  K+2 intervals, the skipped key appears nowhere in this user's recorded
  or projected command history. Do not assign or create that key.
* Require the exact 98858 ability mode, preceding history class and key
  gap in at least two distinct modern recordings within the timing limits.
  This conservative choice excludes single-recording matches.

## Controls and negative results

The [masked study](../observations/held-ability-summary-98858.json)
uses the same 75 recordings as [successive aim](SUCCESSIVE_AIM_98858.md).
Admission hides manager and update keys. Check those labels only after
choosing the issuing order and its boundaries. Decode explicit flags
from the actual frames because the ordinary-order index leaves them blank.
The four intermediate recordings contribute directly adjacent histories
only. Their local links do not count as modern ability-mode evidence.

| Earlier close to issue | Q−K | Cases | Labelled | Wrong | TEN |
|---|---:|---:|---:|---:|---:|
| Direct | 1 | 1,191 | 1,082 | 0 | 15 |
| Direct | 2 | 157 | 154 | 0 | 1 |
| Explicit non-hold prefix | 1 | 885 | 885 | 0 | 17 |
| Explicit non-hold prefix | 2 | 350 | 350 | 0 | 2 |

All 2,471 observed labels agreed. The 112 missing labels come from 66488.
No skipped key appeared in the masked labels in these groups. These
controls use a physical order on the right. Applying the same bound at a
historical state-two marker remains an inference.

| Modern link | Prefix | Q−K | Observations | Recordings | TEN |
|---|---|---:|---:|---:|---:|
| 213 | Explicit | 1 | 30 | 6 | 16 |
| 213 | Explicit | 2 | 29 | 7 | 2 |
| 215 | Direct | 1 | 18 | 6 | 15 |
| 215 | Direct | 2 | 3 | 3 | 1 |
| 215 | Explicit | 1 | 7 | 5 | 1 |

Without time bounds the direct K+1 class has 187 wrong labels in 3,920
cases, including seven errors on 215 and four on 213. The explicit-prefix
K+1 class has one error in 1,573. The direct K+2 class has three in 588.
The timing restriction uses this corpus for calibration, so these results
cannot measure error on unseen matches. The sparsest retained mode has
three observations.

[Mount and Hearthstone](MOUNT_ISSUES_98858.md) share the original held
flags but translate to 0x100. Their closes remain excluded. All four
direct K+1 Mount cases with an immediate close in the modern sample
disagree with the proposed key. A historical prefix such as Mount at
ordinal 73,743 before [point issue 73,780](SUCCESSIVE_AIM_98858.md)
describes the source history only. It cannot authorize translating the
earlier close as if the projected Mount retained a hold.

## Reproduction

Use the previous control lists and private map and lifetime inputs.
FORMER is the original [88-close ordinal ledger](COMMAND_CHAIN_98858.md).
Use fresh paths for CONTROLS, SUMMARY and FRESH. The summary keeps the
counts by build and all per-recording modes used by the projection. It
omits individual example ordinals. The projection accepts either the
original control file or the checked-in summary by digest.

```text
python held_ability_controls_98858.py ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json PUBLIC HANAMURA CONTROLS --workers 3
python held_ability_summary_98858.py CONTROLS SUMMARY
python held_ability_closes_98858.py TEN GATE WELLS INTERVALS INPUTS26715 SUMMARY FRESH
python audit_held_ability_closes_98858.py TEN GATE WELLS INTERVALS INPUTS26715 FRESH FORMER
python -m unittest test_held_ability_closes_98858
```

Both emissions match on all four files. The [reverse audit](../observations/audit-held-ability-closes-98858.json)
starts at the right boundary, checks all 88 older ordinals in the parent,
finds no overlap and rejects ten corruptions. Seven synthetic tests pass.
This step supplies no new creator, sync value or playback evidence.
