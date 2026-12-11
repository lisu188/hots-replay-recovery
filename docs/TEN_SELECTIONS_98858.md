# TEN selections in build 98858

Nine additional selection events have source ordinal, loop, sender and complete payloads. Four are the initial selections of the second Greymane, Tyrande, the second Kael'thas and Sonya. One selects the first Dragon Knight. Four return control to the primary hero after the vehicle's death. The restored selections use 141 bytes. Their SHA-256 is `bcb02a3f6a1e34755104e973834b62ac205b3390cb438f3c42e28c0bf04c8891`. The 130-byte source ledger has SHA-256 `e821c16111c55eb7fa33844600e0878ea5b24e33f3329d0898dfbc5c0398ec3b`. [Producer receipt](../observations/ten-selections-98858.json)

| Role | Source ordinals | Evidence |
| --- | --- | --- |
| Initial primary | 53, 114, 396, 421 | Each user's first control-group 10 singleton selects their own previously born, living hero. Current captures give the link and both subgroup priorities. |
| First Dragon Knight | 13374 | TEN's opening statue is present in the wells-map allocation and in the projected opening tracker. The original owner selected it one loop after its first transfer. Three of five stock Dragon Shire recordings show that interval and two show two loops. |
| Return to primary | 18199, 48444, 70328, 96289 | Each source selection clears the group and reinstates the same hero generation and subgroup as that player's first selection. The four delays after vehicle death are 2, 1, 3 and 1 loops in source order. |

Two encoders reproduced 571 selection frames comprising 7,765 physical bytes in 19 target recordings. Both of the two most recent source files supplied a Kael'thas owner selection. The returned primary's earlier tag and subgroup, combined with the empty zero-indices reset, reproduce every byte of 17 native return frames across five Dragon Shire recordings. Thirteen are in four recordings with zero control-group writes, covering all three historical return delays. The model transfers the return behavior across heroes. The subset of native return frames covers other hero identities, while the actual TEN hero groups have their own physical holder witnesses. [Current selections](../observations/selection-controls-98858.json) · [Vehicle returns](../observations/selection-returns-verified-98858.json)

A separate verifier reread five physical controls, including both recent files. It obtained unit links from live owner-selected generations, read all 104,257 input events from the original, and allocated the target tags by matching each original birth's type, loop, ownership and coordinates to exactly one physical row in the projected opening tracker. It reconstructed all nine output frames. Four earlier selections at ordinals 22–25 agree with the 22,083-input parent. The nine additions leave 145 of 158 source selection events unresolved, including the initial Nova and Abathur selections without a current holder witness in this cohort. Three later vehicle selections require vehicle generations created after map initialization. Startup allocation, later objective activity and hero lifetimes are conditional on the converted match reproducing the source timeline. [Independent verification](../observations/selection-audit-98858.json)

## Reproduction

Use the repository and replay protocol dependencies on the Python path. The current cohort manifest gives whole-file SHA-256 keys and exact lengths. The 19 inputs comprise the 17 native controls used for command analysis plus the two newer Kael'thas references from the Living Bomb study. The five Dragon Shire inputs are the original current Dragon Shire controls. Load the pinned target-click catalog files and historical death timer evidence used by the 98858 click projection. Provide fresh paths for output files and directories.

```text
python selection_controls_98858.py selection-cohort-98858.json selection-controls-98858.json CONTROL1 ... CONTROL19
python selection_returns_98858.py SOURCE selection-returns-verified-98858.json DRAGON1 ... DRAGON5
python ten_selections_98858.py SOURCE GATE WELLS HISTORICAL_TIMERS CLICK_CATALOGS TRACKER_THROUGH_690 selection-controls-98858.json selection-returns-verified-98858.json CHECKPOINT_22083 NEW_OUTPUT ten-selections-98858.json
python audit_ten_selections_98858.py SOURCE TRACKER_THROUGH_690 CHECKPOINT_22083/ordinals.private.json NEW_OUTPUT selection-cohort-98858.json selection-audit-98858.json SAMPLE1 ... SAMPLE5
```

The independent verifier's five whole-file keys are in `SAMPLES`. The full receipt contains aggregate measurements. The private game stream and source ledger are local artifacts.
