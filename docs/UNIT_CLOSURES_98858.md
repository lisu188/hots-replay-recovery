# Inferring closure keys after ordinary unit orders

The [projection](../observations/unit-closures-98858.json) adds only 77 recorded state-zero frames to the [26,784-input baseline](CHECKPOINT_26784_98858.md). Each receives one inferred sequence from a recorded order by the same user. The [reverse audit](../observations/audit-unit-closures-98858.json) starts at later state-two boundaries and recovers the same 586 bytes and ordinal ledger. It rejects eight mutations across the frames, ledger and supporting ordinals.

## Selection

Start with the per-user history of event types 25, 27–29 and 101–105. Require an ordinary type-27 unit order with a new positive high sequence K, at least three loops after the preceding tracked record. K occurs once in the historical sequence-bearing family. The 41810 descriptor is 0x100108 and its existing projection is 0x80108. Require flags 111, timer zero, an actual unit tag, unchanged control and upkeep players and the original snapshot under the projected link and widened tag.

Allow only one or more unkeyed unit observations followed by one unkeyed state-zero close. All observations must repeat the target metadata except possibly the position. The next tracked records must be two physically adjacent frames at the same later loop, an update and state two, the only two occurrences of K+1. Twelve such boundaries start with type 104 and 65 with type 105. Neither boundary frame is translated here. Reject any other projected use of K or any projected use of K+1. Already represented observations must have the same K and the exact projected snapshot at their own position.

49 accepted intervals preserve the entire snapshot throughout. In 28 the position changes. In total 11 intervening observations already have projected keys and 117 stay open. The filter excludes three mixed histories and an order whose projected upkeep player changed. It infers no update key, order, target coordinates, synchronization value or playback result.

## Evidence and limits

* [Historical prediction](../observations/historical-unit-endings-98858.json) counts closes after selecting intervals without using their count or placement. The spaced, same-metadata group has 4,255 cases in 23 other 41810 recordings and 1,323 in six 42178 recordings. Every case has exactly one close at the end. The next pair is on a later loop in 4,020 and 1,232 cases respectively. TEN has 168 and 158. Historical closes carry no numeric label.
* [Masked measurement](../observations/unit-close-controls-98858.json) uses the later ordinary issue K+1 as the right boundary in keyed recordings. Of the 75 recordings examined, builds 67679, 68509, 98785 and 98858 provide 12, 7, 189 and 711 labelled closes in the corresponding spaced unit-only intervals. All 919 match K. Another 26 at 66488 have no close label. Build 75589 contributes no matching intervals.
* [Independent reverse scan](../observations/december-unit-controls-98858.json) covers 12 further 98858 recordings from Heroes Lounge series [27901](https://heroeslounge.gg/match/view/27901), [27909](https://heroeslounge.gg/match/view/27909), [27918](https://heroeslounge.gg/match/view/27918), [27919](https://heroeslounge.gg/match/view/27919) and [27921](https://heroeslounge.gg/match/view/27921). Replay and game-member hashes are disjoint from calibration. All 135 spaced intervals have the predicted close key, as do the 146 observations within them. Four observations return to the issue tag after changing tag. No consecutive identical valid tags occur in the 592 intervals across all spacings. The checker verifies the content root and re-encodes each selected physical frame.

Numerical ownership is an inference across versions. The modern boundary is an ordinary issue, whereas the old boundary is a paired state change. Modern controls do not establish that repeated same-tag observations can be discarded or that callbacks are side-effect free. The close remains a distinct frame and no missing observations are deleted.

## Reproduction

Use the control inventory and physical indexes from the unit-order measurements. Keep the two JSON evidence files in their canonical UTF-8 form with a terminal newline. For the later sample place each public recording under its SHA-256 followed by `.private.StormReplay`. Compare the aggregate results and per-recording hashes to the linked reports.

```text
python unit_next_controls_98858.py PATHS ORIGINAL ADDITIONAL FRESH HOLDOUT observations/single-prefix-controls-98858.json PUBLIC HANAMURA KEYED_JSON --endings
python historical_unit_endings_98858.py TEN CONTROLS PUBLIC
python december_unit_endings_98858.py DECEMBER observations/december-unit-controls-98858.json observations/single-prefix-controls-98858.json
python ordinary_closures_98858.py TEN INPUTS26784 FRESH_BRANCH --unit-controls observations/unit-close-controls-98858.json observations/historical-unit-endings-98858.json
python audit_ordinary_closures_98858.py TEN INPUTS26784 FRESH_BRANCH --unit
python -m unittest test_unit_closures_98858 test_ordinary_closures_98858 test_ordinary_intervals_98858 test_unit_next_98858
```
