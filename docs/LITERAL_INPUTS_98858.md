# First source-bound inputs on 98858

The private 141,044-byte stream reconstructs 17,619 original TEN events in source order. It includes 17,593 cameras, ten client-options records, ten sound-length descriptors, two loading records, two triggered chat inputs and two departures. Each of five physical 98858 Dragon Shire matches supplied ten matching sound descriptors. Its build tuple, content root, map package and geometry were checked. Each reported control event class has a physical frame that agrees with the independent native-layout writer.

The only edited source fields are the build and base-build values in each of the ten client-options records. The verifier compares the entire sequence using the named codec and an independent field-layout codec. The first 22 events form an uninterrupted prefix. These inputs count source ordinals, including camera follow flags whose actor identity depends on simulated unit state. Full playback and all target synchronization values remain open.

Run `python literal_inputs_98858.py ORIGINAL_TEN GATE_ORDER_MAP WELLS_MAP FIVE_CONTROL_DIRECTORY PE_98348 PE_98858 NEW_OUTPUT`. The output contains the ordinal ledger, the sparse stream, its consecutive prefix and the measurement. Checksums and counts are in [the public receipt](../observations/literal-inputs-98858.json). Replay payloads stay local.
