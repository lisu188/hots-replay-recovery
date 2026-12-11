# User departures and scoreboard publication

The original TEN replay records just two user departures, user 7 followed by user 1, both at loop 19,732. Both played the match. The lobby contains ten active users and no spectator. The terminal statistic digests occur at loop 19,634. If the build-98858 terminal publication at that loop has already marked both users as included, the two departures 98 loops later cannot request another scoreboard through the recovered native gate. The relevant bits together are `0x0082`. TEN does not record that mask or the native per-user state used to update it. Its number of additional target scoreboards remains unresolved. [Terminal dispatch measurements](MATCH_END_SCORE_98858.md)

## Static producer

In the pinned build-98348 reference, the observer dispatch table maps game header `0x30065` (user-leave event 101) to selector 21. The arm at RVA `0xb5f823` calls `0xb61170`. That callback passes event byte `+0x29` to a one-user request. For indices below 16 the request produces the 16-bit mask `1 << user`. The group request at `0xa154f0` builds a mask from manager-provided rows and enters the same producer at `0xa155c0`. A zero intersection of requested bits with the complement of the stored mask at `+0xc7164` exits before publication. The admitted path sets stored bits for qualifying rows, subject to native mode, row and index checks. It calls `0x1340fe0`, which checks the tracker receiver, constructs header `0x5000b`, builds the score payload and publishes it through the receiver's `+0x180` method. [Existing serialized user-byte evidence](NATIVE_OBSERVER_USER_ROUTE_2026-10-27.md) [Tracker receiver and writer](NATIVE_TRACKER_PUBLISHER_2026-10-27.md)

In the physical 98858 Dragon Shire recording beginning `e4ea3861`, the tracker emits scoreboards at loops 28,004 and 28,009. User 5 occupies observer slot 15 and is the only user to leave on the second scoreboard's loop. All ten playing users leave on other loops. This is consistent with an observer supplying a previously unmarked bit. The recording does not expose the live mask. The structural mappings to 98858 in the receipt use five neighboring unwind entries. Direct instruction semantics are verified only in the 98348 reference.

## Score timestamps

The candidate's current Galaxy code supplies `libGame_gv_gameTimer` to `SetScoreTimer`, starts it after recording `GatesOpen` and pauses it on core death. The 98348 setter validates native timer class 19 and installs its handle. One consumer formats that timer under the setting `ChatDisplayTimeStamp`. Another copies its fixed-point word to an internal snapshot field, `+0xb4ea8`, on a route that can later publish a scoreboard. A data flow from that field to each wire cell's `m_time` has not been established.

The current observer recording provides a direct counterexample to using elapsed time since the gates for the cells. Its timer starts on loop 610. At loop 28,004 it could have accrued at most 1,712 whole game seconds. Every one of its 1,340 scoreboard cells instead records 1,750. The same value appears at loop 28,009. Across the wider cohort the playback loop divided by 16 also has a counterexample. [Score clock measurements](MATCH_END_SCORE_98858.md)

On the regular Dragon path, `DetermineWinningTeam` waits two game seconds for the camera pan and five for the core animation **before** calling the terminal routine that sends the statistic digests. **After** sending the digests, the terminal routine has a separate seven-second wait conditional on disabled end-of-match awards. It then invokes per-player score reporting and `GameOver` in the regular mode. The two waits before the digests account for the measured core-death-to-digest interval. The conditional later wait supplies neither a universal digest-to-score delay nor TEN's per-cell timestamp.

Run the verifier with the repository Python environment and the same authenticated Galaxy extraction used in the startup audit. It checks both original binaries, the historical static reference, the 98858 Galaxy include graph, the custom map, and the two physical replay archives. [Verifier](../score_publish_mask_98858.py) [Measurements](../observations/score-publish-mask-98858.json)

```text
python score_publish_mask_98858.py PE_98348 PE_98858 STATIC_TEXT_98348 GALAXY_MEMBERS_ROOT CURRENT_CATALOG_TSV WELLS_MAP TEN_ORIGINAL OBSERVER_DRAGON_E4EA3861
```
