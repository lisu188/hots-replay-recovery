# Who could have occupied TEN’s hovered death-panel controls?

TEN contains 156 mouse entries and 156 matching exits on eight original controls. A model that assigns a fallen hero the lowest free team slot, keeps that slot fixed while other heroes return, and releases it five loops after the hero’s tracked revival covers all 312 reports. The hero remains the same for both ends of all 156 episodes. The original packets carry no hero field. Individual identities and the five-loop tail are interpretations of the recorded behavior. [Measurements and source examples](../observations/dialog-deaths-98858.json)

The test uses the first tagged primary hero for each player, physical unit deaths and revivals, and team assignments checked against each player’s tracker initialization. In 24 original-build recordings on nine maps the control values fall into two groups 125 values apart, with a stride of five within each group. The lowest observed number agrees between recordings from the same map. For TEN those two origins are 482 and 607. The model interprets the lower group as team zero.

| 41810 recordings | Mouse entries | Slot occupied with a five-loop tail | Reports including exits |
|---|---:|---:|---:|
| 20 other-map matches used for calibration | 2,103 | 2,006 | 4,009/4,206 |
| Three independent Dragon Shire matches | 300 | 295 | 590/600 |
| TEN | 156 | 156 | 312/312 |

Tails from zero through 32 loops were scored by entry on the 20 other-map matches. Five and six tied for the most covered entries. The table uses the shorter value. Zero gives 155/156 entries in TEN. All tested tails from five through 32 give the same hero identity for every TEN report. This range describes ambiguity in the timing; the trackers do not record a UI animation duration. If each entry time were uniform over its match with the observed control held fixed, the five-loop model would cover an expected 45.77 of TEN’s 156 entries and 99.78 of the three held-out maps’ 300. These are exposure comparisons. Repeated entries by one player and paired exits are dependent.

Three observations distinguish seat occupancy from ranking the heroes who are dead at the reporting loop.

- Immediate compaction would put an occupied frame at only 250/312 reported TEN positions. At loop 11,704 control 617 is the third seat of the upper group. Its only tracked dead hero on team one was Greymane, player six.
- Exactly one primary hero on the indicated team is dead for 110 reports. All 110 agree with the slot model. Control 482 is exercised during separate sole-death intervals for Nova, Brightwing, Anub’arak and Kael’thas. Control 607 likewise appears with Greymane, Sonya, Tyrande and Abathur. If each report identifies the sole dead hero's portrait, even the best choice of a permanent hero for every control matches only 62 of 110 reports. Summing the highest hero count for each control gives this upper bound. At least 48 assignments would be wrong, even allowing several controls to share one hero.
- At loop 1,096 both reports on 482 follow team-zero Kael’thas’s revival at 1,092. The calibrated model still assigns this seat to Kael’thas. His measured primary unit had already revived.

The holdout contains direct counterexamples. In replay `2fca3c7`, control 482 receives entries at 18,248 and 18,450 while every tracked primary hero is alive. Team zero’s last revival was at 17,904 and its next death was at 18,661. Keeping the last portrait for five more loops cannot explain these entries. The evidence supports conditional per-report candidates for TEN. The actual original UI state and the build-98858 control identities still require independent evidence.

```text
python dialog_deaths_98858.py --case SHA256 REPLAY_PATH [--case SHA256 REPLAY_PATH ...] \
    [--private-output NEW_CONDITIONAL_LEDGER_JSON]
```

Supply the 24 original 41810 archives listed under `case_sha256_build` in the public command UI receipt. The hash of the 24 sorted lowercase SHA-256 strings, each followed by an LF, is `3352e64c6125de8003acf0d7d98943b7bc4f717184ce8694878bb1937bc840d6`. The verifier checks each file, reads event 55 from its physical game stream, and re-encodes each dialog frame against its original bytes. It regenerates the field masks directly from TEN. TEN is scored first and the controls are ordered by digest, independent of input order and worker count. [Replay hashes and builds](../observations/command-ui-evidence.json)

The optional private file contains 312 source ordinals, controls, occupancy counts and candidate player slots. Its SHA-256 is `80918e7a4a3503fe8c0c089e7597cd5cfe9d49df652594d50ae4e1ef3fabe154`.
