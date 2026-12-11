# TEN on 98858 with 20,843 reconstructed game inputs

This checkpoint adds 298 distinct original game inputs to the 20,545-input checkpoint. Four additional streams contribute 117 Sonya orders, 56 Brightwing Arcane Flare orders, 72 game pings and 53 point updates or closures. All 298 ordinals are distinct and outside the previous checkpoint.

The portable ZIP contains the original 635,140-byte replay, its 308 synchronization records, all 155 converted messages, the separate target game stream, the conditional tracker prefix through loop 690 and the original-to-target edit ledger. Two builds produced identical archives of 3,622,280 bytes (SHA-256 `7c415a65ebe055ec68cf994513712e112d0dfa31406b8d8a7114a99dfbc7829f`). Reapplying 4,727 field edits to the corresponding original events produced the exact 184,066-byte game stream. The verifier accounted for all 104,257 original ordinals. [Projection receipt](../observations/orders-pings-98858.json)

The continuous prefix comprises 33 inputs through loop 65. At loop 68 the sound instance remains unknown. There are 83,414 unresolved game inputs and 0 of 308 verified target synchronization values. Native playback remains unverified.

Follow the [baseline build](CHECKPOINT_98858_2026-12-11.md) and add `--pending-point BLIND_OUTPUT --pings COMPLETE_GAME_PINGS --sonya SONYA_ORDERS --flare BRIGHTWING_ORDERS` to the composition command. Use the same packager and run `python replay_accounting_98858.py ORIGINAL PRIVATE_ZIP` to verify the result independently.
