# Sonya's opening selection

The original game event at ordinal 421, loop 84, now has a detached 98785 representation. It occupies 16 bytes, SHA-256 `a28019ea7c3794be91d550344157059ca047e8e025e20f2f2bd5babf82568fea`. Both target encoders reproduce the row, including its original user, control group, subgroup index, removal mask, subgroup priorities and unit count. In a merged stream the delta is recalculated from the preceding input. [Producer evidence](../observations/sonya-selection-98785.json)

In TEN, Sonya is player 10. The tracker records her birth at loop 82 with index 180 and generation 1. Her owner selected her two loops later with historical unit link 63. Independent inputs from other users contain 714 target snapshots with the same tag, owner and link. The map and lobby model independently reproduces Sonya's allocation after 172 opening map units. The current tracker prefix has the same owner, generation, coordinates and birth loop. In the 22-bit target packing this yields tag 754974721.

The control is a November 27, 2026 Heroes Lounge match on Tomb of the Spider Queen. The downloaded replay is 1,339,241 bytes, SHA-256 `0ef4a186b74a127ad278612773af6abde0de018942d02d86f096bd69b9f321c1`. Its three build fields identify 98785 and its data root is `3df8639047d04a9cdb8b3afdae20a3d8`. Sonya was player 9, born at loop 74 and selected by her owner at loop 75. This physical singleton selection used **unit link 542**, subgroup priority 15, intra-subgroup priority 1 and count 1. Other users independently reported the same link, owner and generation in 276 explicit commands and eight target updates. A second public candidate from November 23 identified itself as build 98746 and was excluded. The predicted custom-map allocation and selection have not been tested in the running client. [Match sheet](https://heroeslounge.gg/match/view/27785) [Physical replay](https://heroeslounge.gg/storage/app/uploads/public/6b0/9f2/8f1/6b09f28f1facb819412523.stormreplay)

The same previously unused recording independently corroborates the Kael'thas Phoenix projection. The existing terminal-cell rule found five unambiguous point issues across eleven owned lifetimes after the heroic award, all with link 388 and flags 1048832. Three other generations had competing requests and three lacked an exact terminal-cell witness. The eight TEN Phoenix rows were already included in their own milestone. [Independent verifier](../observations/sonya-selection-independent-98785.json)

```text
python sonya_selection_98785.py TEN CONTROL SONYA_XML GATE_MAP BLAST_MAP MAPMECHANICS PROJECTED_TRACKER NEW_OUTPUT
python verify_sonya_selection_98785.py TEN CONTROL NEW_OUTPUT
```
