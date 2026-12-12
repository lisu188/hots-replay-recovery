# Prior ordinary orders closed before a later state-two record

[Generator](../ordinary_closures_98858.py) · [Branch receipt](../observations/ordinary-closures-98858.json) · [Current controls](ORDINARY_COMMAND_CENSUS_98858.md) · [Independent audit](../audit_ordinary_closures_98858.py)

This branch translates 526 physically recorded type-103 state-zero records in TEN. It supplies the preceding physical issuer's sequence in the 98858 field. The later historical state-two record marks the end of the search. No new issue or target is inferred from that record.

## Exact selection

Keep event types 25, 27, 28, 29, 101, 102, 103, 104 and 105 in physical order per user. Start at an existing ordinary type-27 point or unit order with legacy flags 0x100108, no ability, group, other unit or vector and a matching projected descriptor 0x80108. Its key K must be the highest reached and must occur only once in the entire user's 27/103/104/105 history. Allow zero or more consecutive keyless 104/105 updates. Require a missing keyless state-zero close immediately next.

The next state-two record must follow the close by at least one loop and use K+1. It can stand alone or be preceded by one 104 or 105 on that same key and loop, globally adjacent in physical input order. No other use of K+1 is allowed. The projected history of K must be exactly the issuer and its intervening updates. No projected event may already use K+1.

Among 752 structural intervals, 170 lacked required projected updates. Of the 582 remaining, 19 reused keys, 30 skipped a key and seven more had no tick separation. The 526 retained include 408 point orders with 1,005 previously projected updates, 115 point orders without updates and three unit orders without updates. The boundary has a paired 104 in 442 cases, a paired 105 in 32 and no paired update in 52.

## Evidence and limits

In [historical controls](../observations/ordinary-intervals-98858-full.json), all 41,550 clean consecutive-key intervals had exactly one state-zero record, including 28,415 with a point prefix, 9,790 with a unit prefix and 3,345 without a prefix. Eight counterexamples in broader windows contained a foreign-key 104 update. The historical records establish the number of closes. They do not directly identify a key on a keyless record.

The current recordings identify that key. The 98858 controls contain 945,583 consecutive-key intervals with no wrong close. In 98785 the corresponding count is 252,787. Other-key target updates do occur, so this extension requires all intervening updates to have been independently assigned to the projected issuer. Matched behavior across versions supports an inference about historical ownership. It does not verify simulation or native playback.

```text
python ordinary_closures_98858.py TEN INPUTS25293 FRESH
python audit_ordinary_closures_98858.py TEN INPUTS25293 FRESH
python -m unittest test_ordinary_closures_98858
```

All source frames in the selected intervals re-encode exactly. Removing the assigned sequence restores each original close. The branch verifies its own wire using named and independent native-format decoders and encoders. Two runs returned the same 3,764-byte wire and 9,186-byte ledger.
