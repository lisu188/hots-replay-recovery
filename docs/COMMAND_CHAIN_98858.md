# 88 additional TEN command closures on build 98858

The detached member contains 88 source state-zero manager records. Each record's user, loop and state come from its physical TEN frame. Its sequence comes from an already reconstructed ordinary point order and preceding target updates from that user. The detached encoding is 675 bytes with SHA-256 `1203338de45c6de5c4a3b7131a8808ad17fe3cc98bea11a1bf0f4f1fbe269026`. Its 1,509-byte ordinal ledger has SHA-256 `4269180f419d365dfe1ec823d7bece2020b3048f62a13982d14b34acb94385a4`. [Projections and counterexamples](../observations/command-chain-98858.json)

Eighty-seven qualifying closes follow an ordinary point order with current flags `0x80108`. The order and its first point update are the only two command-family events at the issuing loop for that user. Only point updates intervene before the first manager record. The last two updates occupy distinct loops and their reconstructed keys agree with the issue. The close occupies its own later loop. The predicted key matched all 2,191 physical observations across fourteen 98785 recordings and all 2,442 across four separate groups of 98858 recordings (578, 977, 224 and 663). Two TEN closes qualify under the previous consecutive-order rule with an already resolved update. One also meets the first rule, yielding 88 distinct ordinals. Simply trusting two prior point updates produced 135 wrong predictions across the newer recordings. [Independent TEN wire and anchor checks](../observations/command-chain-audit-98858.json)

The 321 Greymane point/untargeted orders and 126 Kael'thas orders delimit 151 additional source updates. All 48 point and 103 unit updates have explicit historical sequence values and are immediately followed by a same-loop state-one manager carrying that key. None of the 151 keys occurs on an earlier or later order from that user. These source pairs remain outside the projected stream. [Source command windows](../observations/command-chain-98858.json)

Repeated unit-target snapshots show a separate difference. In TEN, 1,801 of 2,554 consecutive pairs of same-user unit updates have an identical complete snapshot. Four other 41810 recordings have 5,551 such pairs among 7,974. Fourteen 98785 recordings have zero identical snapshots among 102 pairs. Twenty-four 98858 recordings have zero among 144 pairs, including two with the same tag and changed snapshot. Thirteen additional source continuations start at an already reconstructed update and repeat the previous snapshot. For twelve, the current object, ownership and coordinates independently reproduce that snapshot. One target generation remains unresolved. The current controls supply zero positive witnesses for emitting a second identical snapshot in that context. These thirteen updates therefore remain gaps. [Unit update measurements](../observations/ten-unit-adjacency-98858.json)

## Reproduction

The initial control list contains fourteen 98785 recordings, seventeen 98858 recordings and four independent 41810 recordings from the command-interval studies. Add the two new 98858 Kael'thas recordings for a total of 37. The five independent 98858 Anub'arak recordings form the final held-out group. The raw comparison JSON files are regenerated locally. The converter authenticates the reference reports and the 22,092-input baseline. Use a fresh destination for each produced artifact.

```text
python command_chain_controls_98858.py INTERVAL_RECEIPT SCORES REF1 ... REF37
python holdout_chain_98858.py BLIND_SCORES ANUB_REF1 ... ANUB_REF5
python command_chain_98858.py TEN_ORIGINAL BASE_22092 INTERVAL_RECEIPT SCORES BLIND_SCORES OUT RECEIPT GREYMANE_LEDGER KAEL_POINTS_LEDGER BOMB_FIXED_LEDGER BOMB_RECORDED_LEDGER
python audit_command_chain_98858.py TEN_ORIGINAL BASE_22092 OUT RECEIPT AUDIT
python repeated_unit_controls_98858.py INTERVAL_RECEIPT UNIT_SCORES REF1 ... REF37 ANUB_REF1 ... ANUB_REF5
python unit_adjacency_98858.py TEN_ORIGINAL BASE_22092 UNIT_ISSUE_REPORT FORT_REPORT UNIT_UPDATE_REFERENCE_SCORES GATE_MAP WELLS_MAP HISTORICAL_TIMERS CLICK_CATALOGS INTERVAL_RECEIPT UNIT_SCORES SUMMARY
```

The independent TEN audit traverses all 104,257 source inputs, locates each issuing event and consecutive anchors, validates the historical enclosing frames and rebuilds the complete detached stream using both encoders. The 88 closes refer to 234 distinct already reconstructed target updates. In the complete composition their proof uses the mandatory point branch plus the pending-point, interval and additional point update branches. The `--more-points` composer option enforces that prerequisite chain. Target sync coverage remains zero.
