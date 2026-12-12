# TEN talent controls across 29 current recordings

The expanded 98858 sample verifies 1,809 physical game selections paired with their next-loop tracker awards. Nine of TEN's 28 projected selections now have an exact stock witness by hero, flat index, tier, column and talent. The original six-reference analysis had five exact matches. The four newly matched source ordinals are 1,286 for Greymane's Perfect Aim, 14,723 and 15,193 for Kael'thas's Nether Wind, and 23,721 for Kael'thas's Burned Flesh. [Per-recording evidence](../observations/talent-evidence-29-98858.json)

Eight of the 29 games include a level-four selection by a hero with a fourth talent at that tier. Five Rexxars chose Hunter-Gatherer four times and Grizzled Fortitude once. The Lost Vikings chose Erik the Swift, Zarya chose Speed Barrier and Abathur chose Needlespine. These eight choices occupy columns two or three. The three historical purchases in column four and ten subsequent purchases still depend on the earlier Lost Vikings recording. The verified projection remains at 28 selections. [Current and previous-build branches](../research/casc-98858/TALENT_INPUTS_98858.md)

The five additional public recordings outside the 24-match corpus are Braxis Holdout [27839](https://heroeslounge.gg/match/view/27839), Volskaya Foundry [27850](https://heroeslounge.gg/match/view/27850), Alterac Pass [27882](https://heroeslounge.gg/match/view/27882), Battlefield of Eternity [27887](https://heroeslounge.gg/match/view/27887) and Towers of Doom [27895](https://heroeslounge.gg/match/view/27895). The Alterac Pass recording provides a verified 98858 Abathur control. The report identifies all 29 inputs by whole-file SHA-256 and length.

Run the verifier with the authenticated current 103-member hero catalog, the 28-choice projection report from the CASC study, the 24-recording cohort from the command-chain report, and all 29 recordings in any order. The verifier checks the three build identifiers, data root, current XML, player, selector encoding, prerequisites, level and corresponding award. The earlier completed selections keep their original ordinals.

```text
python check_level_four_evidence_98858.py ROSTER_103 research/casc-98858/talent-inputs-98858.json observations/command-chain-98858.json REF_1 ... REF_29 --report NEW_REPORT
```
