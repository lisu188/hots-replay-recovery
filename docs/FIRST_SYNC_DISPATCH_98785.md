# TEN's loop-64 dispatch and setup checksum inputs

The current map and replay inputs account for all 30 recorded game events through loop 64. Under the dispatch algorithm recovered from build 98348, those 30 build-98785 rows give a command accumulator of **`0xc0697f65`**. The first target simulation checksum remains unresolved. [Dispatch projection](../observations/first-sync-dispatch-98785.json)

The source file contributes 667 game bytes through this boundary. The reconstructed 98785 prefix contributes 671 bytes and decodes to the same event ordinals, loops and users. Between the existing 98348 and 98785 projections, only the ten user-option payloads differ. In each, both build fields change and all other decoded fields agree. Both target payload encoders reproduce all 593 standalone bytes across the 30 events. The final map's MapInfo and TEN's ten opening player-setup records independently agree on the dispatch-group assignments. [Earlier opening evidence](LITERAL_AND_OPENING_98785.md)

With the previously recovered seed, admission and file order, the 30 nine-byte inputs occupy 270 bytes, SHA-256 `dd9b3af180276ff602c1f09b2729d9c9773cc8de0606a200d26ac45ab53a775f`. The same checker reproduced the earlier build's `0x176e9dc3`. For any common initial accumulator, the two equal-length input sequences yield a final XOR difference of `0xd707e2a6`. The checker exercised zero, each of 32 basis states and the all-ones seed. This yields a conditional dispatch contribution; live build-98785 admission, additional queued work, the preceding frame state and the simulation vector still matter. [Recovered dispatch algorithm](DISPATCH.md)

## Physical first-marker tests

The four tested shortcuts fold the dispatch CRC to 16 bits, using either every recorded game-event class or just the six classes in TEN's opening, up to loop 63 or 64. Each predicts zero of ten observed first markers in the original observer-free controls. All seven exact-map pairs in that cohort require different XOR corrections under each shortcut. The original Dragon Shire control had an observer and was excluded from these dispatch comparisons. [Original cohort](../observations/first-sync-dispatch-98785.json)

Three additional genuine Dragon Shire recordings supplied a held-out test. All three are observer-free and use the exact same six ordered resource handles, map word and mod word as the original Dragon reference. Each of the four rules matched zero of three recorded markers. For each rule all three pairwise comparisons require different XOR corrections. Across the fourteen recordings, 906 physical opening game frames reproduced with the named serializer. The independent game codec also covered 901; five control-group updates were outside its supported types. All 4,321 physical sync records round-tripped and carried only a folded value, with no simulation vector. [Held-out controls](../observations/first-sync-constraints-98785.json)

## Conditional setup-cache word

The four physical Dragon replays have four distinct canonical full-setup CRCs despite sharing their resource values. For TEN's 4,222-byte Concentrated Blast setup template, the unknown mod checksum affects all 32 independently variable dimensions of the setup-cache CRC and all 16 dimensions after folding. The calculation uses CRC-32 of the canonical setup bytes followed by four zero bytes, as recovered for the successful mode-2 path in 98348. Two independent serializers verified 36 parameter settings. This calculation cannot identify the missing mod word or select the runtime history for TEN. [Setup calculation](../observations/first-sync-constraints-98785.json) [Native cache provenance](COMMITTED_SETUP_SOURCE.md)

```text
python first_sync_dispatch_98785.py TEN GATE_MAP BLAST_MAP PRIOR_98348_GAME_PREFIX MERGED_98785_GAME_DIRECTORY CONTROL_1 ... CONTROL_11
python first_sync_constraints_98785.py BLAST_SETUP_PARTS ORIGINAL_DRAGON HELDOUT_DRAGON_1 HELDOUT_DRAGON_2 HELDOUT_DRAGON_3
```
