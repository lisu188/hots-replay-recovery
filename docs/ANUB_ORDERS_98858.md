# Anub’arak’s four basic command forms in build 98858

The original contains 146 verified input attempts from the player who had their own living Anub’arak selected. The two independent current recordings use the same target form, command index and projected flags for each ability. Both recordings have version, base build and data build 98858, with content root `38e51a5494abb1b49d61d36343cf9ec3`. [Dragon Shire 27839](https://heroeslounge.gg/match/view/27839) · [Cursed Hollow 27900](https://heroeslounge.gg/match/view/27900)

| Action | Original → target ability link | TEN attempts | Target field and flags |
|---|---:|---:|---|
| Impale (Q) | 494 → 216 | 41 | Original XYZ point, 256 |
| Harden Carapace (W) | 493 → 215 | 47 | Empty target, 524544 |
| Burrow Charge (E) | 490 → 212 | 32 | Original XYZ point, 256 |
| Reactivate E to surface | 491 → 213 | 26 | Empty target, 524544 |

The historical description allows early surfacing by pressing E again. The current unit card binds both E commands to slot three. The reactivation requires an active Burrow Charge and names that ability as its parent. All 26 TEN reactivations fall within 20 loops of a Burrow Charge. Only one falls within 20 loops of Impale. The corresponding counts are 37/38 and 35/35 following E in the two modern matches, with zero following Q in each. All four actions occur before the heroic talent choice in each recording. The adapted map contains historical changes to Bed of Barbs and Locust Swarm that matter to a future simulation. Its command declarations and card retain the four basic abilities.

The two private output files contain 2,761 game bytes and a 2,383-byte ledger. Their SHA-256 values are `5aac5e0eae7990ca1ffd406df64d5c265f1715347beb4858436da4ea43ee2983` and `0146824e904d51103c9eda556c3480f7d6adb1263370de202c4743c51254598e`. Original user, loop, sequence, command index and target survive each projection. The audit rereads all three raw captures, checks each included source ordinal against the 22,092-event baseline, and rebuilds the exact output. Re-encoding a changed coordinate or changing a reactivation into a shield produces a parseable file which the independent audit rejects. This stream contributes zero sync records. [Measured commands](../observations/anub-orders-98858.json) · [Independent audit](../observations/anub-audit-98858.json)

The original also contains six Locust Swarm issues. For every issue, five separately recorded, player-owned `AnubarakCarrionSwarmBug` units are born on the five consecutive loops from +2 through +6. None of the nine current Anub’arak recordings in the scoreboard screen contains a corresponding issue on candidate link 214. These six remain outside the projected stream. [Native reference screen](../observations/anub-reference-results-98858.json)

Run `anub_orders_98858.py TEN HISTORICAL_CATALOG CURRENT_ANUBARAK_XML ADAPTED_MAP BASELINE_LEDGER FRESH_OUTPUT REPORT DRAGON_CONTROL CURSED_CONTROL`, then `audit_anub_orders_98858.py TEN BASELINE_LEDGER FRESH_OUTPUT AUDIT_REPORT DRAGON_CONTROL CURSED_CONTROL`. For both commands, supply the public controls with digests starting `24227a65` and `2b50eb34`. Keep replay files and the generated wire/ledger outside the public repository.
