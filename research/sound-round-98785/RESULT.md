# First sound report in seven build-98785 recordings

The private comparison cross-checks each replay's whole-file identity, build and target root, then re-encodes each of its event-46 frames through loop 1,024 at the actual enclosing delta. All 7,001 frames matched their original bytes. All seven recordings' 2,195 sync records re-encoded to the original member and used folded type 2. Each first sync marker was at loop 64.

The seven first reports occurred at loop 67 or 68. In each match, all ten players initially reported the same handle. Between matches the seven handles differed. Two recordings beginning at loop 67 shared slot `0x520D` yet had different first handles, `0x0049520D` and `0x0077520D`. The current stock Dragon Shire recording gave `0x003752CE` at loop 68. Its opening sound descriptor had the same values as TEN. The observed sequence of descriptor events including user and loop differed. TEN's historical first word appeared zero times among the 7,001 current event-46 frames checked.

In six recordings, nine other players' first ten words determine the ten words reported by a held-out player via the known common-first order. All 60 predictions matched. The reversed historical order matched none. In the seventh recording, the sequence up to the first repetition of the common word has eleven distinct elements for three players and ten for the other seven. For each of ten held-out players, at least one of the other nine supplied the complete eleven-element order. Each held-out sequence either followed the full order or omitted that player's indexed position. This test permits both possibilities. Players 4, 5 and 8 reported the full eleven.

These are control-replay measurements. TEN's 98785 sound handle and first target sync checksum remain unknown.

Run `sound_round_98785.py TEN CONTROLS EXTRA` with the recovery repository, pinned replay dependencies, and the two 98785 opening verifier modules on PYTHONPATH. The result is `sound-round-98785.json`.
