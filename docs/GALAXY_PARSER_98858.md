# Galaxy parser and the order of function definitions

The [reconstruction](../galaxy_parser_98858.py) recovers a conditional order for the 4,605 script bodies in the adapted map and its 22 libraries. The [syntax trace](../observations/galaxy-parser-98858.json) independently matches the [signature scanner](GALAXY_CALLABLES_98858.md) at every name, kind, source file and line. Prototypes consume 2,043 additional reductions without providing function bodies.

## Evidence

All addresses are hexadecimal RVAs in the separate 98348 text reference. The reader pins both whole executable images and the text before interpreting them. It checks 12,906 reference bytes, including both action tables, and compares 23,475 language table bytes at the original and shifted 98858 RVAs. The twelve candidate code locations use unique unwind neighborhoods. There is no 98858 instruction comparison.

1. The scanner at 2013000 follows the base, check, next and default arrays to the longest accepted prefix. State 380 stops scanning. All selectors in the pinned data fit the low nine bits. The dispatch at 2013393 recognizes punctuation, literal classes, keywords, ignored text and identifiers. The audit uses normalized UTF-8 bytes from the [pinned source loader](../sound_live_globals_98858.py), a zero scanner start state and successful string and numeric conversions. It rejects lexical error rules and unsupported character literals.
2. At 2013647 a field can return 10D. At 201366D a symbol can supply its class from +18. An ordinary miss returns 106. The syntax check tries **every class from 102 through 10D** independently at every identifier. This deliberately relaxes type and scope checks. Distinct parse stacks survive until an invalid action removes them or equal stacks merge. Every surviving step must agree on all five tracked reductions before merging. At most 16 stacks survive a token. The check rejects an empty frontier and requires acceptance at EOF.
3. At 2016610 the parser uses translation through 15C, action base sentinel −318, dispatch limit 866, error codes 0 and −210, and accept code 2. At 2016883 the production determines the pop count. The goto lookup at 2017805 subtracts 116 from the left-hand side. All five tracked productions reduce unconditionally in unique default states. Their actions require no additional lookahead.
4. Production 4 at 20169DB calls 1FF2D60. The reference appends the suffix at 26A5F28, consults 1FF5870 and records a miss through 1FF1F10 before loading and pushing at 1FF2FC7. The stream expands the first occurrence of each pinned library and checks every two-token directive against the reduction trace. Of 167 directives, 145 revisit a library. Resolution assumes the supplied closure and no loader overrides.
5. The 99 action at 20173D4 clears the node. The 102 action at 201742F builds a function node on success. Both lead to production 8 at 2016A21, which sends non-null nodes to 1FF20E0. Production 7 has a separate queue. Its 3,951 reductions do not imply 3,951 allocated nodes.

The parser shifted 618,553 tokens including 164,444 identifiers. It did not execute semantic actions or compile bytecode. The 1,202 direct callback ordinals are reported only as an order fingerprint. The [function index](GALAXY_CALLBACK_RANK_98858.md) still needs actual positions, including generated entries and tie handling. This work supplies no slot 43 or slot 47 values, synchronization checksums or new match inputs.

## Reproduction

```text
python -B -m unittest test_galaxy_parser_98858
python -B galaxy_parser_98858.py PE98348 TEXT98348 PE98858 GALAXY_MEMBERS INDEX98858 ADAPTED_MAP
```

Compare parsed JSON with the receipt. The unit tests use synthetic tables and require no private files.
