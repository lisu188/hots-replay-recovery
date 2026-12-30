# The unseen gate and the order without a number

TEN has two different kinds of omission. The [converter](../gate_order_inputs_98858.py) can carry forward the unseen target of the numbered press at ordinal 3,653. A different press at 23,255 lacks a number and remains unresolved with its five followers.

[107 recordings](../observations/gate-order-controls-98858.json) · [Projection](../observations/gate-order-inputs-98858.json) · [Recorder](../observations/recorder-gate-98858.json) · [Inverse check](../observations/audit-gate-order-98858.json)

## The retained unit

At loop 795 player 4 targets an unseen enemy gate with a zero tag. The historical update and press both give number 27. The update has flags 175, timer zero, type 499, control and upkeep owner 12. The previous projection already gives the same hidden snapshot with current type 264. Number 27 closes at 797. At 798 there is a new held press numbered 28, with no change of descriptor, target or selection. At 799 number 29 activates Verdant Spheres.

One gate was born at the tile given by the snapshot on loop zero. Thirty-nine later visible references have this exact XYZ and point to that same gate before its death. One more on the death tick agrees on identity. Using a visible tag at 798 would add information the original player did not supply. The press keeps the hidden flag, zero tag and full snapshot from the previous command. It does not import a tag from any of the later observations.

The [reference check](../gate_order_controls_98858.py) considers ordinary held orders with consecutive numbers immediately after a release in the issuing player's command stream. Selections, control groups, joins, leaves and resets break a run. In the 23 additional 41810 recordings, 24,448 such presses have no new target record. Only 81 retain a unit as the last recorded target. All 81 in 17 recordings have hidden snapshots with zero tag. This supports reuse of the stored target under the [old command grammar](STORED_TARGETS_98858.md). It cannot recover the physical mouse click.

In 83 recordings of 98858, 1,013 eligible presses follow a hidden target. Of those, 169 in 53 matches explicitly repeat the identical snapshot, 84 with a three-loop interval. Three recordings contain an exact repeat with link 264. Thus retaining every field of a hidden unit is an observed current form. The other cases are not evidence of a repeat. The two cohorts use different recording rules.

## The second omission

At 4,255 another player has a state-2 press without a sequence number, followed by four point updates and a release. Number 435 has closed and 436 is already recorded on the next issue. In the 23 historical controls, 170 presses lack a number. For 112 cases in 19 games there is no integer between the immediately preceding and following numbers in the same run. In the current recordings the scan found no such absence. The physical absence is meaningful under the [optional field layout](NATIVE_OPTIONAL_COMMAND_SEQUENCE.md). It supplies no replacement key. No renumbering or unnumbered record was emitted.

## Inverse and limits

The 101,923-input archive gains one row over the [decoy projection](NOVA_DECOYS_98858.md). The [recorder](RECORDER_FORM_98858.md) also derives one release at 799 immediately after the displacing order. It is counted separately. Removing the additions recovers 1,278,298 bytes in the sparse stream and 1,123,170 bytes in recorder form, with unchanged earlier assignments and release origins.

Two builds of each private archive matched byte for byte. The sparse ZIP has 16,053,411 bytes and SHA-256 `1e6e8cd46c10ebbb2c0502d28dc5f8e9c7a2c14015cc4d417ce2ecf6f46edecd`. The recorder ZIP has 16,851,383 bytes and SHA-256 `c8d31806cdbb49fa2dadd8314adbe3ad23149555ced79be5f363dd7ccc7d4225`. The [reader](../audit_gate_order_98858.py) checks 80,855 physical records and compares 20,830 recorded commands.

Of 104,257 input records, 95,857 have destinations, 6,067 repeat a target and 258 have no target object. Of the 2,075 remaining, 376 concern the first wave and six the unnumbered command. The rest concern sounds, dialog controls, cutscenes and talents. The first gap remains at 33, loop 68. No gate impact, unit allocation, native playback or target sync value has been verified. All 308 source sync records are preserved.

## Reproduction

Use the original TEN recording, the 62-record historical index used by symbolic_command_starts, the 83 current paths used by reference_cohort_98858, and the two private decoy archives. Use fresh output locations.

```text
python gate_order_controls_98858.py TEN HISTORICAL_INDEX CURRENT_INDEX observations observations/gate-order-controls-98858.json
python gate_order_inputs_98858.py TEN ZIP_101922 observations ZIP_101923
python recorder_form_98858.py TEN ZIP_101923 --private-output RECORDER_101923
python audit_gate_order_98858.py TEN ZIP_101922 ZIP_101923 RECORDER_101922 RECORDER_101923 observations
python -m unittest test_gate_order_98858 test_recorder_form_98858 test_stored_targets_98858
```
