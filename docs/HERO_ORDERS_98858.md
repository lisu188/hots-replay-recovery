# Sonya and Brightwing inputs on build 98858

The original TEN match contains 173 explicit ability orders in these four groups. Each source record identifies the player, selected living hero, loop, sequence and target data. The two private streams use the original order within each branch. The current-build references establish the target command forms.

| Ability | TEN orders | Ability link, 41810 → 98858 | Command flags, 41810 → 98858 |
|---|---:|---|---|
| Sonya, Ancient Spear | 58 | 148 → 258 | 2097408 → 1048832 |
| Sonya, Whirlwind | 51 | 183 → 260 | 1048832 → 524544 |
| Sonya, Whirlwind Cancel | 8 | 182 → 259 | 1048832 → 524544 |
| Brightwing, Arcane Flare | 56 | 128 → 271 | 256 → 256 |

The Infernal Shrines control contains 60 Spear orders from Sonya. Twenty-one precede her choice of Leap, and all seven orders identified as Leap follow that choice. The equivalent control has 72 Whirlwind starts and ten cancels, each 17–47 loops after a start. All eight original cancels follow a start by 8–15 loops. In the 98858 catalog the two commands share slot E. Cancel requires an active Whirlwind and destroys the persistent effect created by the start command. Both builds describe a three-second channel. The historical ability has a four-second cooldown and the current data specifies five seconds. The command identification combines these observations with physical order shape, selection, ownership and timing. [Infernal Shrines control](https://heroeslounge.gg/match/view/27860)

The current Brightwing catalog binds Q to a point-targeted missile. The candidate well map changes its inner hero impact effect. Two current controls contain 87 and 114 orders from a selected living Brightwing. The first uses the source flag mode throughout. One additional order in the second control occurred before the selected living actor could be established. Target positions come from TEN. The streams establish issued commands. Successful casts, hits, healing, timing equivalence and synchronization remain open.

## Reproduce

Use the historical Heroes Talents roster and the authenticated 98858 hero XML from the 33-member CASC extraction. Use the independent-well map with SHA-256 `3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e`. The two Brightwing controls start with SHA-256 `4dc5914f` and `a5a1ea96`. The receipts contain their complete hashes. Set up the repository Python dependencies and choose fresh private output directories.

```text
python sonya_orders_98858.py TEN_ORIGINAL INFERNAL_CONTROL HISTORICAL_ROSTER BARBARIAN_XML WELL_MAP SONYA_OUT
python brightwing_flare_98858.py TEN_ORIGINAL HISTORICAL_ROSTER BRIGHTWING_XML casc-lift-98858.json WELL_MAP BRIGHTWING_OUT BRIGHT_CONTROL_1 BRIGHT_CONTROL_2
python audit_hero_orders_98858.py TEN_ORIGINAL SONYA_OUT BRIGHTWING_OUT PRIOR_20545_ORDINALS
```

Each generator checks original physical framing and compares the two target encoders. Each output directory contains `game-inputs.private.bin` and `ordinals.private.json`. The separate audit reconstructs the expected target rows from original bytes and verifies the 173 source ordinals, exact output bytes and absence of overlap with the preceding 20,545-row ledger. The Sonya branch occupies 2,223 bytes and the Brightwing branch 1,343 bytes.
