# Sonya's Ancient Spear inputs on build 98785

The detached stream reconstructs 58 original point commands. Each retains the TEN player's recorded loop, sequence and all three fixed-point target coordinates. The original ability link 148 and flags `0x200100` become link 258 and flags `0x100100`. The current reference supplies the empty vector field. All 58 source ordinals are additional to the 21,237-event parent. The two independent encoders agree on the entire 1,380-byte stream. [Producer evidence](../observations/sonya-spear-98785.json) [Independent source and wire check](../observations/sonya-spear-independent-98785.json)

| Observed command on a selected, living primary Sonya | TEN 41810 | Three matches on 98348 | One match on 98785 |
|---|---:|---:|---:|
| Ancient Spear before the heroic purchase | 16 | 70 | 11 |
| Ancient Spear after the heroic purchase | 42 | 138 | 21 |
| Alternative point link after choosing Leap | 0 | 21 | 7 |
| Alternative point link before choosing Leap | 0 | 0 | 0 |

The build-41810 hero sheet gives Ancient Spear a 13-second cooldown and describes a projectile hitting the first enemy. Seismic Slam requires a target enemy. The build-98785 hero catalog puts Ancient Spear on Q, Seismic Slam on W and Leap on the heroic button. Ancient Spear's initial effect launches a point-targeted missile. Seismic Slam applies damage directly to the target unit. Leap requires its own heroic unlock and Wrath of the Berserker takes an instant input. The custom Dragon Shire map retains the historical dimensions and height field, and preserves the catalog records used in this identification.

TEN's Sonya chose Wrath at loop 6,459. The current Sonya chose Leap at loop 6,987. Both players issued exactly 182 explicit unit-targeted inputs with link 261. All their other targeted inputs used the point links in the table. The other fourteen build-98785 recordings produced zero commands with either of those two current point links. The shared point order with link 26 appears on other players. The full audit includes five 41810, twenty-four 98348 and fifteen 98785 recordings. [Current reference match](https://heroeslounge.gg/match/view/27785)

The intermediate build supplies a separate actor check. An Abathur player issued four basic point commands while controlling two different tracker-born Sonya clones. Each clone was alive and selected. These commands used the intermediate primary Sonya link 260 with the clone's distinct flags `0x2100100`. All 208 intermediate primary Sonya inputs used `0x100100`. The 98785 primary Sonya's 32 inputs used that same primary flag word, with at least 221 loops between consecutive requests.

The ability identification follows the card, target shape, selected unit, heroic gate and cross-player observations. The target wire is conditional on the custom map retaining the reference match's ability numbering and command flags. A recorded input alone establishes neither a successful cast nor a hit. Missiles, movement, damage, later input updates and synchronization records require separate evidence.

## Reproduce the detached stream

Supply a local JSON array with one `[path, build, byte_length, sha256]` entry for each archive recorded in the producer evidence. The helper verifies the full cohort fingerprint and every archive. Use the original hero roster JSON, current Barbarian stock XML, Concentrated Blast map and the ordinal ledger of the 21,237-row parent.

```text
python sonya_spear_98785.py CASES HISTORICAL_ROSTER NATIVE_BARBARIAN_XML MAP PARENT_LEDGER FRESH_OUTPUT
python verify_sonya_spear_98785.py TEN CURRENT_SONYA_REPLAY PARENT_LEDGER FRESH_OUTPUT
```

The wire SHA-256 is `86ad459a5cd5eb9cea61abc7008aaa068d08032b585673dd486a28f91742a936`. The 957-byte ordinal ledger has SHA-256 `9b54eda1619ef9c93c9167f80fb912597c19827cb50378e4c9a3ebf5e84b4880`.
