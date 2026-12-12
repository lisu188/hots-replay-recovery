# Bare activation followed by keyless point updates

The [measurement](../observations/bare-point-exposure-98858.json) checks 33 historical recordings through 65006 and 71 modern recordings. A bare activation is state two without a preceding same-loop same-key point or unit update. In the per-user history of types 25, 27, 28, 29 and 101 to 105, require one or more consecutive keyless 104 updates and then a keyless state-zero close.

The [25,901-event baseline](CHECKPOINT_25901_98858.md) covers none of the 384 TEN runs, 613 points or 384 closes, an upper bound of **1,381 unresolved source events**. One activation lacks a key. None of the other 383 has any recorded type 27 on that key. Across all 20,107 historical runs only b458c096 has an order on the activation key. Activation 32,180 and close 32,295 precede the first same-key order at 32,624. That later order cannot identify the original creator.

## What the threshold tells us

Require a preceding ordinary descriptor, a visible prior point and an immediately preceding keyless state-zero close. A selection change, group change, reset, leave or join clears history. An activation without a target invalidates the last point until the next visible target. In TEN, 345 windows and 556 points qualify. Only 40 have both the previous issue and the last visible point projected. The original issue and last point agree in just 17 windows. At activation 69,385, the squared distance to point 69,390 is 9,605 from issue 69,373 but 1,933,325 from the last emitted point 69,378.

Every first update is beyond the [256-unit radius](COMMAND_TARGET_WRITER_98858.md) from the last point. For 133 the distance exceeds 512. In those cases **all 205,861 integer XY positions** inside the 256-radius disk centered at the previous point satisfy the two distance inequalities. The count sums twice the integer square root of 65,536 minus x squared, plus one, for x from −256 through 256. The disk stays within the 20-bit grid. This is a geometric ambiguity bound, independent of terrain and reachability.

Restrict to a key one higher than the preceding high, occurring only on this activation, the next boundary on K+1 and positive gaps on both sides. This leaves 293 windows and 452 points. Thirty right boundaries are recorded orders, 41 are state-two managers and 222 are keyed prefixes to state two. Increasing the preceding gap to three loops leaves 14 windows, 17 points and no case with both preceding issue and point projected.

## Counterfactual modern check

Select adjacent ordinary orders separated by a state-zero close with an available last visible point, allowing only updates before that close. The next ordinary point issue must have a nonempty point run ending in a close. Hypothetically hide the issue target only when its XY is within 256 of the previous point. Selection uses the recorded target to simulate suppression. It does not use any manager or update key. A linked result additionally checks both recorded runs against their respective keys after selection.

Require a unique next-high K, a unique ordinary K+1 order after the close, at least three loops before K and one after the close. All 415 runs have matching recorded keys. The prior point recovers exactly 160 issues and misses 255, including 209 where the first update is more than 512 units from the prior point. In 111471de, point 71,405, order 71,424 and update 71,433 give squared distances of 33,892 from prior to issue, 24,272 from prior to update and 107,300 from issue to update. The first update itself never equals the issue. No modern observation establishes how the historical producer activated the command. Neither copying rule resolves the creator.

```text
python bare_point_exposure_98858.py TEN CONTROLS_JSON PUBLIC LEDGER_25901 ALL76 FRAMES ADDITIONAL FINAL6 TWELVE observations/single-prefix-controls-98858.json OUTPUT --workers 3
python -m unittest test_bare_point_exposure_98858
```
