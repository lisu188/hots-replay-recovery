# Additional talent and Seismic Slam controls

Eleven more physical build-98858 recordings supply 654 pairs of talent selection and next-loop award. Their hashes are distinct from the six recordings used for the 28-choice TEN projection. Across all seventeen, 1,031 pairs have been verified. Five stock heroes can exercise the second tier's fourth column: Abathur, The Lost Vikings, Rexxar, Valeera and Zarya. Among the eleven additional games only Rexxar reached the second tier in that set, and he chose Hunter-Gatherer in column two. The three direct TEN purchases and ten subsequent choices dependent on the missing witness still have only the older build-98785 transfer evidence.

The preserved original has 182 explicit orders issued by Sonya with ability link 261. In the 98858 Infernal Shrines control, Sonya issues 300 such orders. Their typed-unit shape, command index zero, flags and timer are consistent for every physical frame. Sonya is the only player using the ability link in both matches. The 98858 catalog identifies Seismic Slam as her W unit-targeted damage ability. In the original match, 164 targets agree with the recorded lifetime and owner. In the current control, 277 satisfy that check. In seven original and 25 current cases Sonya kills the identified target within 16 loops without issuing another intervening order or selection or target update.

The 98858 control contains zero directly witnessed Slam orders on Anub'arak, the level-two town hall or the level-two well. Those are the target types of the four earlier 98785 orders and three original well attacks under investigation. This check emits zero new commands. Per-target snapshots on the well map and the resulting combat state require separate evidence.

## Reproduce

Use the authenticated 103-member current hero catalog, historical roster and physical recordings identified by the two JSON receipts. The extra talent tool rereads the build, data root, input frames, prerequisites, source player level and next-loop tracker award for each current control. Give the complete list of eleven recordings to reproduce 654 pairs.

```text
python check_extra_talent_controls_98858.py ROSTER_103 EXTRA_CONTROL_1 ... EXTRA_CONTROL_11 --report extra-talent-controls-98858.json
python check_slam_targets_98858.py TEN_ORIGINAL INFERNAL_CONTROL HISTORICAL_ROSTER BARBARIAN_XML WELL_MAP --report slam-targets-98858.json
```
