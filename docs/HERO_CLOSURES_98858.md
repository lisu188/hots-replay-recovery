# Ordinary unit orders followed by a state-zero close

The [26,099-input baseline](CHECKPOINT_26099_98858.md) includes the [151 ordinary orders on primary heroes](HERO_SNAPSHOT_ORDERS_98858.md). Six of those issuers now support a missing sequence on a physical type-103 state-zero record. The [generator](../hero_closures_98858.py) changes only the sequence of each close. The following type-105 update and state-two record remain outside this branch.

## How the six qualify

Repeat the [ordinary interval scan](ORDINARY_CLOSURES_98858.md) in physical order per user. Among 347 structural intervals, 275 lack at least one independently projected update, 24 reuse a key, 35 skip a key or fail the high-water condition, and seven put the close and the next state-two boundary on the same loop. All six remaining intervals have the following form.

1. An existing type-27 implicit unit order on key K has no other original use of K. Its projected record preserves the sequence and exact unit snapshot under the already verified tag and type mapping.
2. The next tracked event is a keyless state-zero close. No selection event, reset, other issuer or target update intervenes. Three issuers and closes share a loop.
3. A type-105 update on K+1 and the immediately adjacent state-two record on K+1 share a later loop. The pair is the only original use of that next key. The projected history of K consists solely of the issuer, and K+1 has no projected use. The close-to-boundary gaps are one loop in three cases, two in two cases and three in one case.

The [historical comparisons](ORDINARY_INTERVALS_98858.md) found one close in all 9,790 qualifying intervals with a type-105 boundary prefix. Historical cardinality cannot reveal the absent key. In the broader [current controls](ORDINARY_COMMAND_CENSUS_98858.md), all 945,583 consecutive-key intervals in 98858 and 252,787 in 98785 had the expected close key. These counts cover multiple target forms. The six historical assignments remain inferences. Neither command execution nor synchronization or native playback has been verified.

## Reproduction

Use the original source and the 26,099-input composition directory with its accounting ledger.

```text
python hero_closures_98858.py TEN INPUTS26099 FRESH
python audit_hero_closures_98858.py TEN INPUTS26099 FRESH
python -m unittest test_hero_closures_98858
```

The [independent audit](../audit_hero_closures_98858.py) starts at state-two boundaries and recovers the same six closes. It also recovers the earlier 151-order branch from the parent and checks both its wire and ordinal hashes. The [audit receipt](../observations/audit-hero-closures-98858.json) records eight rejected mutations. Two runs produced byte-identical [receipts](../observations/hero-closures-98858.json), ordinal ledgers, anchor lists and 47-byte streams. The wire SHA-256 is `8f1afe7b6c222de0852074ac0ec60db411d33f7f854c5f79a7746fce534481fc`.
