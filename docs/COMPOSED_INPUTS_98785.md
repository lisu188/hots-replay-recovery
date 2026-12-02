# TEN game inputs on the Concentrated Blast map

The merged sparse stream contains **20,900 of 104,257 original game events (20.05%)**. It adds 264 events to the 20,636-event ordered-roster milestone. The first 33 events are consecutive through loop 65. The first omitted event is source ordinal 33, event type 46 at loop 68. Later projected events extend to loop 19,732.

| Branch | Added to the 20,636-event milestone |
|---|---:|
| Point updates corroborated by the held-out control | 47 |
| Unit-target commands | 76 |
| Game pings | 72 |
| Spawn commands | 65 |
| Talent purchases enabled by Concentrated Blast | 4 |
| **Total** | **264** |

The two talent projections share a 20,609-event ancestor. The ordered-roster branch added 27 purchases to that ancestor. The Blast branch independently reproduces those purchases and adds four for a total of 41 projected purchase/award pairs. Its 4,455-byte sparse tracker-award file has SHA-256 `22e80d88f779576eebee3aaf2c7b26b9188ea85c0907501a1dc38ca744e8de47`. The map transition changes six of 73 content members. The composer checks all 73 against the pinned parent and candidate, binds the talent receipt to the candidate and checks the physical award bytes.

The merger preserves original users, loops and event types. Every repeated source ordinal must have the same complete target payload. It sorts by original ordinal, recomputes elapsed loops and decodes the resulting stream with two target readers. A separate verifier reconstructs the output and all seven input streams directly from physical frame bytes, replacing only elapsed-loop prefixes. It also checks the physical source frames against the original replay. Of the 20,900 included events, 17,679 retain the original decoded payload and 3,221 have at least one payload change. Both totals exclude per-event framing.

The private game stream is 184,518 bytes, SHA-256 `b132bd768b15134130b5f2bda98af2e3c9806c374e55cd6bc107f3274993a0f9`. Its source-ordinal ledger is 343,657 bytes, SHA-256 `7a39eadc400752482ca546edee25c776e2a3a1f1ec838956422e90807460acab`. The target package is 2,226,033 bytes, SHA-256 `7c9765847c1bbeacf6e2a4ec5591edfb4e064edb7c7b70c93191bbde48a64e79`.

The separate private change and gap ledger is 643,269 bytes, SHA-256 `0a7580b1362c2c7e69dd3760013f3f79a4f2f99c3b0c3624e5539388895ab844`. It contains every changed source payload and the inclusive ranges of every omission.

83,357 game events remain unprojected. They include 33,537 command-manager state events, 32,844 point-target updates and 10,851 unit-target updates. Five Dragon vehicle pings require independently established target-generation numbers. All 308 target sync records remain unresolved. Event coverage and exact reconstruction of the constituent game streams establish offline serialization. The target simulation and full-match playback remain unverified.

### First missing sound

Two additional current controls start their sound reports on loop 68. All ten players in each recording initially report that recording's common sound handle. The handles differ across recordings, `0x00505261` and `0x003F52D5`. Across 1,907 physically verified sound reports through loop 1,024, the historical TEN word occurs zero times. Both recordings are from other maps, and their opening sound descriptors differ from TEN. The target handle for source ordinal 33 remains unresolved. Run `first_sound_two_controls_98785.py ORIGINAL DIRECTORY` with the existing `sound_round_98785` helper on the module path to reproduce the comparison.

### Reproduction

Put each private stream and its ordinal ledger in its own directory. The supplied manifest identifies all seven by SHA-256 and length. Run `compose_game_inputs_98785.py MANIFEST SOURCE BLAST_MAP OUTPUT` with `--input NAME=DIRECTORY` for each manifest entry, `--parent-map ORDERED_MAP`, `--map-delta BLAST_MAP_RECEIPT` and `--talent-receipt BLAST_TALENT_RECEIPT`. Use a new output directory and save standard output as the composition receipt.

Run `verify_composed_inputs_98785.py MANIFEST RECEIPT SOURCE OUTPUT` with the same seven `--input` arguments for the separate physical verification. The JSON audit contains source counts and field-change categories. Run `test_compose_game_inputs_98785.py` for the four regression tests covering collisions, actor identity, elapsed-loop widths and duplicate input bindings.
