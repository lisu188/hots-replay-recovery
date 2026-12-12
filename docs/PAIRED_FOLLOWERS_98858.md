# Following an inferred order until a keyless close

The [point-start experiment](PAIRED_POINT_STARTS_98858.md) supplies a candidate order with an observed key. A second conditional branch reconstructs only later point updates and the first close. Even a match in all current controls cannot establish the historical start.

Use [masked current recordings](REPEATED_ORDER_CONTROLS_98858.md) as the calibration. Require a keyless state-zero close before the start. After the pair allow only keyless point updates followed by a keyless state-zero close. The immediately following event in the same user's filtered stream must be at least one loop later and have the next key. Require an actual order or another admitted pair there. A physical order can serve as timing and sequence evidence even if it is absent from the baseline projection.

* With a gap of at least three loops before the start, allow zero or more updates. The modern rule agrees on 535,355 updates and 243,357 closes.
* With a gap of exactly two loops allow zero or at least four updates. Shorter nonempty runs exposed three wrong update keys in development. This restriction is empirical. The twelve additional recordings test the chosen split.
* Check each point against the [XY threshold](COMMAND_TARGET_WRITER_98858.md). Any violation stops the generator. Unit-target transitions are outside its scope.

[Result](../observations/paired-followers-98858.json) and [reverse audit](../observations/audit-paired-followers-98858.json) agree on 4,945 updates and 2,715 closes. In 210 runs an actual order follows. Another provisional start follows in 2,505. The closest squared XY difference is 65,641. Only the absent sequence field changes. The audit rejects 15 modified variants. No follower can be promoted independently of the issuing command.

Each follower link gives its ordinal, the first ordinal of the issuing pair, the closing ordinal, the next order's first ordinal and the assigned key. Use both aggregate observations from the calibration study.

```text
python paired_followers_98858.py TEN PAIRS DEVELOPMENT VALIDATION FOLLOWERS
python audit_paired_followers_98858.py TEN PAIRS FOLLOWERS
python -m unittest test_paired_projection_98858
```
