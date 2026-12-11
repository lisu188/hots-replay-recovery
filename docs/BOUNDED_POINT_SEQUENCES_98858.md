# Point updates and command closures in TEN on 98858

The original omits the sequence on 42 newly admitted point updates and 11 command closures. Each projected value comes from a distinct earlier command slot identified by the original event ordinal and the issuing user. One command can supply several updates. The control evidence supports five patterns for an ordinary implicit point command with target flags `0x80108`.

The first update changes the target point on the issuing loop. That loop must contain exactly the issue and the update in the user's observed command and selection stream. A continued update or closing state occupies its own loop. Prediction stops at ambiguity. Either the next issue has the consecutive sequence or the preceding consecutive issue closed before this one. The first 21 comparison recordings cover 18,436 distinct matching frames from 98785 and 7,268 from 98858. Four additional 41810 recordings show that the optional sequence is absent on matching historical events.

Ten separate 98858 recordings then tested the five fixed rules. All 10,232 distinct qualifying physical frames contain the predicted value. An independent pass through the original stream checked each of the 53 parent ordinals, rebuilt the target frame by filling just the missing sequence and reproduced all 771 bytes. Another 37 qualifying TEN rows already had identical projections. These tests establish which inputs can be projected under the observed patterns. They do not measure simulator state. [Independent validation](../observations/point-sequences-blind-98858.json)

```sh
python bounded_point_sequences_98858.py TEN BASELINE_20545 MOD_WORD_98785_RECEIPT TRAINING_OUTPUT TRAINING_REPLAYS...
python validate_point_sequences_98858.py TEN BASELINE_20545 TRAINING_OUTPUT BLIND_OUTPUT TEN_NEW_CONTROLS...
python -m unittest test_bounded_point_sequences_98858
```
