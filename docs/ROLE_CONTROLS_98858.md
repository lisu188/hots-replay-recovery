# Dragon Knight and Abathur controls on 98858

The [83-recording index](../observations/reference-cohort-98858.json) contains 12 stock Dragon Shire replays and one Alterac Pass replay with Abathur. The [role observations](../observations/role-controls-98858.json) combine them with the complete original TEN recording. Each file has a verified size and SHA-256. The extractor rebuilds 1,371 relevant tracker frames across the 14 matches and checks the physical game frames, including a second codec on 98858.

## Dragon Knight

There are 54 recorded vehicle lifetimes in the twelve current matches. Fifty-two reach activation. A unique owner selection follows each activation by one, two or three loops in 33, 18 and 1 cases respectively. Each pilot clears bank 10 with an empty keep-list and adds the controlled generation with link 29 and priorities 14 and 1. One other selection at a delay of twelve loops came from a user outside the ten-player setup. It used no removal mask. It is excluded from the pilot model. TEN has four owner selections with all three delays and source link 67.

All 3,289 current target snapshots use link 29, flags 111 and timer zero. The 2,999 with a human pilot agree with the exact transfer on both owner fields. Control follows the pilot. Upkeep remains with the team's computer player, 11 or 12. All 632 corresponding historical TEN snapshots have the pilot in both fields. The team before capture and the independent activation statistic identify the actor. A neutral or shrine-held statue keeps both of its recorded owners. Snapshots at death are counted separately from live operands.

## Abathur

Before Hivemind at loop 16,394 in [the Alterac Pass match](https://heroeslounge.gg/match/view/27882), 75 complete pairs add a living Symbiote to the primary selection and return to the same hero after its death. Both delays from birth and both delays from death occur in this sample. The current link is 438 and the two priorities are 9 and 1. The removal mask addresses the ascending tag array. In two control removals the slot has already seen a newer occupant. The converter keeps only TEN's 30 consecutive pairs before the first mixed Monstrosity selection. None of these 30 selections uses a reused slot at removal time.

The same current game supplies 16 physical normal Locust targets with link 487 and six Toxic Nest targets with link 496. Its heroic is Ultimate Evolution. The [2026-12-29 public league check](https://heroeslounge.gg/calendar) covered 68 new scoreboards plus 46 on additional linked sheets. Of 114 games, only the already verified Alterac Pass game had an Abathur pick. A listed pick does not determine the replay version. No Monstrosity link follows from these controls.

The extractor checks controller, upkeep, generation and lifetime within each native recording. These identities do not determine the slots allocated by a simulation of the converted match.

```text
python role_controls_98858.py TEN CURRENT_INDEX observations FRESH_JSON
python -m unittest test_role_controls_98858
```

The public metadata check used the six division result listings and calendar in `lounge_abathur_98858.py` and the last 26 distinct linked fixtures per division before the recent-results section. Previously checked sheets were skipped in the second pass. The local reports were 32,302 bytes with SHA-256 `a4b3ae71f31033b64c521c9982c293118b3ba2f1abd56d86ae674c1366a7148c` and 25,234 bytes with SHA-256 `9411500c2c7437e721c82a38432fa2d22ae96f4603f6e9d7f15a20038064ef48`.
