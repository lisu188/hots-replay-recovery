# First projected unit-target update in TEN

The new child contains **20,901 of 104,257 game events**. Source ordinal 103563 is an event-105 unit-target update at loop 19,406. The same player had issued an implicit command against a moonwell at loop 19,405, source ordinal 103555, with sequence 2387. Their next update changes the target to an L3 keep. The original omits the update's sequence. The projection supplies 2387, translates the keep's unit link from 548 to 310 and encodes its identified slot and generation in the current layout. It preserves the original loop, user, owners, flags, timer and exact XYZ.

The rule requires one eligible issue from the player on the issuing loop. Their first following command-family event must be a unit update on the immediately following loop, with a different tag. There must be a single such family event in the update loop before the next issue. User resets, departures and joins terminate the search. Only the original issue provides the predicted sequence. The next explicitly recorded number in TEN is 2388 on a unit-update/manager pair of that player, at source ordinals 103576 and 103577.

| Numerical 98785 controls | Matched predicted sequence | Mismatches |
|---|---:|---:|
| Eight previously used recordings | 194 | 0 |
| Three other recordings | 96 | 0 |
| Three additional Dragon Shire recordings supplied after freezing the predicate | 98 | 0 |
| **Total** | **388** | **0** |

Both named and native encoders reproduced the original issue and update frame in all 388 current pairs. One physical current pair independently identifies the new target as an L3 keep with unit link 310, flags 111 and timer 0. For the TEN instance, the map's authored position, terrain interpolation, initial tracker birth, original tag generation, control/upkeep owners, town identity and lifetime all agree. The relevant placement, bounds, terrain and unit-definition members match in the historical-layout and Concentrated Blast packages. The second historical changed-tag candidate points to a dynamically allocated ranged minion. Its target generation remains unresolved.

Thirteen other bound TEN commands immediately repeat an identical target snapshot in the issuing loop. The original eleven controls contain zero examples of that exact transition. Two candidate updates move the reported point on the same instance. That form has sparse current evidence and is outside this projection. Among the original's omitted events 103, 104 and 105, no already-numeric sequence refers to a previously projected event-27 in its user's current epoch. The state-zero close immediately before a consecutive successor has current examples but no new TEN row satisfying that predicate. The 20,900-row parent is recovered byte for byte.

| Private result | Bytes | SHA-256 |
|---|---:|---|
| Complete sparse game stream | 184,544 | `0a90401fd1fdc9a2612f55a851e12be697fa28d1ed10a9976963058cc00a3a60` |
| Complete ordinal ledger | 343,676 | `d6eff66e647f1231dc4e9f7494e1c546ae84bbac34f4093f11302070dbcf90dc` |
| Added event with its ordinal | 386 | `b76f3cfce9bcf6cbe11c806952fa5578bdb1906e61ed93f72dfcd977a80e44b0` |
| Complete changed-payload and omitted-range ledger | 643,526 | `90a9c4500c8217c8692a4f9d8bdb0b86650881591e915466e77fbb6150d47eb6` |

The full source audit now finds 17,679 included events with the same decoded payload, 3,222 with a changed payload and 83,356 omitted. The first omitted ordinal remains 33 and zero of 308 target sync records are reconstructed. Target simulation and playback remain unverified.

### Reproduction

Run `followup_unit_commands_98785.py --help` for the ten positional inputs, including the 20,900-row parent, four control directories, historical layout, Concentrated Blast map and current mechanics. Use a fresh output directory and save standard output as the public receipt. Then run `verify_followup_dragon_controls.py DIRECTORY` with Python 3.11 for the independent three-replay check. It verifies the frozen predicate before loading the additional recordings. Run `test_followup_unit_commands_98785.py` for the ambiguity, timing and sequence-withholding regression tests. Run the existing `audit_game_projection_98785.py` with the game and ordinal hashes above and `--private-delta` to recreate the full private change and gap ledger.
