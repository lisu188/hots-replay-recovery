# Dragon Shire soldier births through the core death

The [independent timetable](../soldier_schedule_98858.py) checks all 25 games in the opening-wave inventory. Original build 41810 uses three lanes on a 481-loop clock starting 81 loops after the gates open. The three modern builds use 480 and 2. Both schedules predict the ten player upgrades before each first wave. The physical order at each batch is player 12 before player 11. Each side sends three footmen, then one wizard and then three ranged units over three loops. One complete wave contains 42 regular units.

| Build | Waves | Exact loop, type, owners and order | Also exact formation XY | Catapult requests | Catapult XY |
| --- | ---: | ---: | ---: | ---: | ---: |
| 41810 | 162 | 6,804 | 6,765 | 42 | 40 |
| 98348 | 575 | 24,150 | 24,038 | 426 | 129 |
| 98785 | 44 | 1,848 | 1,848 | 53 | 11 |
| 98858 | 222 | 9,324 | 9,292 | 181 | 49 |

[Per-recording counts](../observations/soldier-schedule-98858.json) · [Layout](FIRST_WAVE_98785.md) · [Timing](HISTORICAL_WAVE_CLOCK.md) · [Blocker reuse](BLOCKER_REUSE_TURN_98858.md)

The timetable uses the gate signal, horizon and first core death. The catapult check additionally uses the opening town halls and their recorded deaths. The scheduled tuples are generated without the soldier birth records from the tested stream. The coordinate templates are separate measurements of first waves, one per layout. The 41810 and 98348 totals each include their own template game. The 98785 and 98858 games use the earlier stock template. Both layouts independently match the 18 group leaders predicted from lane geometry. The catapult clock matches type counts by loop and both owners. Its nominal placement at a waypoint has many counterexamples.

In TEN all 1,680 regular births have the predicted loop, type and owners in order. Only 1,672 have the matching XY. Five footmen and three ranged units are displaced. All four catapult births match the historical town rule and coordinates. The adapted map contains the historical waypoints, 79-loop wait and period. The current stock catapult rule differs. These checks do not prove the adapted runtime will reproduce the historical population. In particular, first-wave orders and updates are held back due to the independent blocker reuse evidence.

```text
python soldier_schedule_98858.py PATHS observations/wave-ready-98858.json LEGACY STOCK WELLS OUTPUT
python -m unittest test_soldier_schedule_98858
```

PATHS is the local digest-to-recording map used in the [captured mercenary check](LANER_BIRTHS_98858.md). No tag is assigned by the timetable.
