# What the projected TEN setup preserves

The comparison walks every scalar and array length in the original build-41810 setup and the 98858 projection. Across both structures, 1,253 values match exactly. Of the 17 concrete changes, one is the known custom map handle and 16 are the per-slot allowed-control bit masks. The separate mod checksum is unresolved. Testing all 32 individual bits and the all-ones value changed only the decoded checksum field.

All 16 masks preserve the first ten bits of the original 255-bit value in protocol order. Ten slots use 1023 and six use 28. Each of the 17 physical 98858 control recordings has the same 16 masks in the same order. Of 80 removed occurrences, 16 are lengths of three-element artifact arrays, 48 are their zero values and 16 are lengths of empty license lists. These values remain accessible in the preserved original replay.

The newer schema contributes 163 occurrences. Of those, 162 encode an empty or zero value in the projection. The remaining one is matchmaking ID 50001. The historical recording sets the matchmaking flag but predates its numeric ID. These 17 tournament recordings all have matchmaking disabled and the ID absent. Separate evidence is needed to qualify that value for TEN. The published receipt contains field names, counts and recording hashes. [Field comparison](../observations/setup-origin-98858.json)

Run `python setup_origin_98858.py ORIGINAL CUSTOM_SETUP_PARTS NEW_JSON CURRENT_CONTROLS...` with the 17 pinned current recordings.
