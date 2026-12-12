# Closed point runs in the original match

The converter fills only the missing sequence on 728 original point updates. Each sequence comes from an earlier ordinary point order already present in [the 23,049-input stream](CHECKPOINT_23049_98858.md). The 728 additions use 132 distinct issuing ordinals. Another 160 updates already had the same values. No manager close is added. [Measurement](../observations/closed-point-runs-98858.json) · [Independent reverse traversal](../observations/audit-closed-point-runs-98858.json)

## Predicate and limits

Keep each user's records of kinds 25, 27, 28, 29, 101, 102, 103, 104 and 105 in physical order. The issuing event is an ordinary point command without ability, vector, other unit or unit group. Its flags are 0x100108 on build 41810 and 0x80108 on the newer builds. Its numeric sequence occurs on one issue for that user in the whole recording. Require one or more uninterrupted point updates followed by a state-zero close. Require a record on each side and a distance of at least three loops from the previous record to the issue and from the close to the next record. In the historical stream all intermediate sequences and the close sequence must be absent. Preserve the tick, user and XYZ, and verify identical map bounds and height bytes.

The predictor uses the issue key and the timing of the boundary records. It never uses the contents of the next command as evidence for a point. Only after selecting a run does the scorer compare against the optional sequence bits of its modern updates. An independent bit reader checks the physical issue shape and sequence and the actual optional fields. A separate audit walks backward from the close and re-encodes the source and both target representations. The longest admitted TEN run has 87 points.

| Recordings | Qualifying point rows | Wrong references |
| --- | ---: | ---: |
| 14 previous-build recordings, 98785 | 107,251 | 0 |
| First six 98858 recordings | 55,165 | 0 |
| 23 further 98858 recordings | 199,174 | 0 |
| Ten new 98858 recordings after rule selection | 60,540 | 0 |

The first 29 current recordings came from the [talent study](../observations/talent-evidence-29-98858.json). Six with hashes beginning in 0, 1 or 2 were used for exploration together with the previous build. The 23 others falsified a two-loop point rule nine times. Three loops was one of the tested bounds. The last ten game members were disjoint from all earlier members and tested that choice. They came from [27837](https://heroeslounge.gg/match/view/27837), [27857](https://heroeslounge.gg/match/view/27857), [27873](https://heroeslounge.gg/match/view/27873), [27882](https://heroeslounge.gg/match/view/27882) and [27895](https://heroeslounge.gg/match/view/27895). The four other historical controls supplied 7,684 old-format rows. Their omitted values provide no numeric ground truth.

Evidence is conditional on the timing rule. The immediate record after the quiet period in TEN is another point update for 521 of the 888 points, a unit update for 124, a close for one and an order for 242. The modern cohort contains no qualifying point run with a subsequent unit update. This distribution shift limits what can be inferred about the command after the quiet period and the live command object's lifetime. No implicit creator, command acceptance or simulation equivalence follows. [Original and modern scores](../observations/closed-point-controls-98858.json) · [Additional recordings and successor counts](../observations/closed-point-additional-98858.json)

## A close can refer to a different order

The first 43 newer controls had no disagreement on a separate close rule requiring at least two loops at both ends and a following order. A [new physical counterexample](../observations/closed-point-negative-98858.json) invalidated it. In series 27895, issue 121 precedes issue 120. Four point updates refer to 120. The state-zero record at loop 1,359 refers to 121. Order 122 then precedes the close of 120. All 69 proposed additional closes have been excluded. The initial local 23,859-row trial must not be used. No existing manager key was overwritten.

## Reproduction

Use local JSON dictionaries mapping whole-replay SHA-256 to private file path. The original index set contains TEN and the 47 recordings in the first measurement. The second set contains the ten hashes in the match table. The private command indexes hold frame offsets and must stay local. Use fresh output paths.

```text
python point_window_frames_98858.py PATHS48 INDEXES
python closed_point_controls_98858.py PATHS48 INDEXES REPORT
python closed_point_additional_98858.py observations/closed-point-matches-98858.json PATHS10 INDEXES REPORT FRESH_INDEXES ADDITIONAL
python closed_point_negative_98858.py CONTROL_e5fcc429 NEGATIVE
python closed_point_runs_98858.py TEN INPUTS23049 INDEXES GATE_MAP WELLS_MAP REPORT ADDITIONAL POINTS
python audit_closed_point_runs_98858.py TEN INPUTS23049 POINTS
```

The two required control reports are pinned in the projector. Recordings, indexes and branch payloads stay private.
