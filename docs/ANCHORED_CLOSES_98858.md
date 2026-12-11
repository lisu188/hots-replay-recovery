# Fifteen command closures in TEN on 98858

The converter reconstructs fifteen source state-zero manager records. Each close refers to a distinct earlier order and a verified target update from the same user. Nine use a point order and point update. Six use a unit order and one of the previously reconstructed unit target updates. In all fifteen original frames, the sequence field was absent. The private 118-byte stream has SHA-256 `50902e36b242a1e212f6cddd742de1a7b3b02120b3b693d0fe403232730dd09e`. The two parent projections supply twenty existing closes, bringing the total to 35. [Receipt](../observations/anchored-closes-98858.json)

The reference scoring keeps the close's recorded key hidden. The order and its last target update must already share a key. On TEN, both predecessors must have matching, independently projected target records. Group changes, selection changes, reset, departure and join interrupt the observed gesture. The candidate close must be the first manager record after one or more updates. The closer must satisfy at least one pattern without a single contradictory sequence in any comparison group. An explicit ability order produced no qualifying TEN window. Eleven tested closes already existed with identical values. Fifteen other candidates lacked a verified update.

The nine new point-order closes follow an initial issue/update pair isolated in its loop and precede the next consecutively numbered issue. All 7,135 older-build, 2,973 current training and 3,659 held-out observations of that pattern had the predicted key. Five unit-order closes end an uninterrupted group of updates between command boundaries. That pattern matched 1,108, 549 and 593 observations in the three groups. The sixth unit close follows an isolated issuing pair and a close as the first manager record. The corresponding samples contained 27, 10 and 9 matches. Each pattern is also checked against TEN and four additional build-41810 recordings. The old format omitted the sequence on the accepted closes. [Pattern counts and physical counterexamples](../observations/anchored-closes-98858.json)

The unrestricted first-close rule made 362 wrong predictions after a point update and eight after a unit update in the seventeen current controls. In one held-out recording, the order and last unit update used key 530. The subsequent close at loop 9,105 used 529. The receipt includes that frame's ordinal and digest. [Prior unit-update analysis](UNIT_UPDATES_98858.md)

Run the converter using the 21,338-input checkpoint and the 26 projected unit target updates. The independent audit reads the enclosing source frames again, resolves each included order and update from the two parents, substitutes the sequence and reproduces all 118 bytes.

```text
python anchored_closes_98858.py TEN_ORIGINAL INTERVAL_RECEIPT PARENT_21338 UNIT_UPDATES REF1 ... REF31 --history OLD1 OLD2 OLD3 OLD4 --output FRESH_DIR --report anchored-closes-98858.json
python audit_anchored_closes_98858.py TEN_ORIGINAL PARENT_21338 UNIT_UPDATES FRESH_DIR
python -m unittest test_anchored_closes_98858
```
