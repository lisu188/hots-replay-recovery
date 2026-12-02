# First-use point updates with no recorded command issue

TEN contains 10,495 first-use point updates (event 104) followed by a state-2 manager record (103) in the same user's command stream at the same loop. Both carry the same numeric sequence. In all 10,495 cases the entire original game stream contains no event 27 with that user's sequence. The first pair is at game ordinals 235/236, loop 69, user 6, sequence 2.

All **20,990 physical frames** retained their original bytes when encoded with the current named schema at their original frame deltas. The independent native codec decoded the target fields and reproduced those same bytes. Each 104 input provides a sequence and a point, and each 103 input provides a sequence and a state. Neither payload supplies its creator's command flags, ability, or initial target. Three independently recorded 41810 Dragon Shire matches contained 9,692, 13,093 and 8,765 comparable pairs. For another 13 TEN pairs with an actual *later* issue, the point in that issue differed from the update in every case. [Per-recording results](symbolic-points-98785.json)

| Eight physical build-98785 matches | Count |
|---|---:|
| Point updates, each with exactly one earlier issue for the same user and sequence | 358,891 |
| Manager records, each with exactly one earlier issue for the same user and sequence | 196,524 |
| Observed state-2 manager records | 0 |
| Same-user, same-loop point→manager adjacencies with the same numeric sequence | 68,056 |
| Same-user, same-loop point→manager adjacencies with a different or absent sequence | 578 |

Of the first observed point updates for a key with one earlier issue, 109,808 changed coordinates after an implicit point-targeted issue and 1,333 changed coordinates after an explicit ability targeted a point. Another 3,310 followed an implicit issue targeting a unit. Treating a point update as the creator would discard these distinctions.

The verified 98348 consumer only looks up an existing per-user command object for events 104 and 103. On a hit, the former supplies the target and a state-2 manager invokes the handler with argument 1. On a miss, the consumer skips the corresponding action. The 98785 recordings corroborate the earlier-issue pattern. Four exact 98348 code signatures were present in its verified static text and absent from both on-disk executable images, leaving the implementation of the relocated 98785 consumer unresolved. [98348 command manager evidence](https://github.com/lisu188/hots-replay-recovery/blob/main/docs/COMMAND_MANAGER_LOOKUP.md)

Both custom maps retain the complete original `Objects` and `t3SyncHeightMap` members. All 10,495 updates have coordinates within the supported historical grid. Only 42 recorded Z values equal its exact bilinear terrain value. The 98785 Dragon Shire recording gave 47 exact values, 32,341 different and 38 unsupported across 32,426 point updates on its own stock grid. The existing sampler was established for building snapshots. Preserving the physical point coordinates and map geometry still leaves the per-user command object unaccounted for. The projection consequently admits **zero pairs and zero new issues** to the target event stream.

Run `python symbolic_points_98785.py --help` for the pinned source, control, map and executable inputs. The program reads both executables as data. It emits aggregate counts and hashes and reconstructs comparison frames in memory.
