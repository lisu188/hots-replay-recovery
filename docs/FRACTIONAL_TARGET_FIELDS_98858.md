# Hero target fields on fractional terrain

Start with the [2,135-field arguments](STANDALONE_TARGET_FIELDS_98858.md). Add `--fractional` to `unit_target_fields_98858.py` and `--wells WELLS` to `audit_unit_target_fields_98858.py`, using the same candidate map as in generation. Leaving both flags off preserves the earlier mode.

Of the 194 historical event 105 candidates withheld for terrain, 60 satisfy the additional checks. Kael'thas contributes 25, Anub'arak 17, Greymane 12, Tyrande 5 and Sonya 1. The other 134 remain withheld. For each admitted target, another user recorded the same unit generation and XYZ on the same game loop. All other users who targeted the unit then agree. The original XYZ also matches horizontal then vertical interpolation with integer truncation after each step on the shared terrain grid. This [empirical height rule](../slam_height_controls_98858.py) is only a filter. The converter keeps the recorded coordinates.

The generator checks lifetime, historical selection and type identity, ownership, flags, timer, source frame bytes and a witnessed current update link. The audit derives the peer observations again from the original match, reads grid samples directly, decodes the target fields and verifies that removing the additional fields restores the prior payload and ordinal index byte for byte after adjusting offsets.

Two builds produced byte-identical payloads, indexes and reports. The 60 additional rows encode 22 distinct snapshots. The 43,900-byte payload has SHA-256 `f69ebb349fb0f4226219b9f0f750b02848fbd96222ee539bf4f94d28969a203f`.

There are 2,195 fields in total. Only 26 occur in complete projected input events. The 2,169 remaining fields lack a verified enclosing event. This extension adds zero complete inputs and establishes no simulated position, command sequence, synchronization value or native playback.
