# Kael’thas’s basic point commands in build 98858

The separate stream contains 77 previously missing TEN inputs. Both original Kael’thas players had their own living hero selected for every included order. All world-point components, the user, loop, sequence and command button index survive. Only the ability link and applicable flag bits change, and the target vector is absent.

| Ability | Original link | Target link | Source orders | Before selecting a heroic |
|---|---:|---:|---:|---:|
| Flamestrike | 570 | 385 | 33 | 6 |
| Gravity Lapse | 571 | 386 | 44 | 14 |

The build-41810 hero card describes delayed area damage for Flamestrike and a projectile stun for Gravity Lapse. The 98858 catalog binds these abilities to Q and E, followed in declaration order by unit-targeted Living Bomb and the previously identified Phoenix. The native controls establish both basic point forms before the heroic selection. The adapted map contains no direct ability or effect override for either family.

An independent tracker signature identifies Flamestrike in both builds. At exactly 21 loops after a point order, the checker counts distinct victims within 4.2 map units of the original point that died on that loop with the selected Kael’thas’s unit tag and player recorded as killer. It deduplicates a delayed impact tick within a player. TEN contains three such occasions with at least two victims on link 570, and zero on 571. The three target references yield 12, 7 and 9 occasions on 385, and zero on 386. This is a match-level identification check. Individual orders can fail or arrive during cooldown.

Every projected flag/ability pair appears in target recordings. Both spells occur with flags 256 in the new Infernal Shrines recording and 1048832 in the Alterac Pass and other Infernal Shrines recordings. Those values correspond to TEN's 256 and 2097408 respectively. Each reference has build, base build and data build 98858, and root `38e51a5494abb1b49d61d36343cf9ec3`. [Infernal Shrines 27917](https://heroeslounge.gg/match/view/27917) · [Alterac Pass 27875](https://heroeslounge.gg/match/view/27875) · [Infernal Shrines 27860](https://heroeslounge.gg/match/view/27860)

The independent audit reproduces all 1,821 bytes and 77 source ordinals, with zero overlap against the 21,746-input baseline. Game SHA-256 is `dcc692b56f6036eb9159681f4a2ce2972a904d4e0112cac6583aba27a47c6575`. The 1,279-byte ledger has SHA-256 `d7347db1f3a1d2fba2b7f4159ee52c2465020b167b79dc36ee9954d2deb46f15`. These inputs supply no derived synchronization records.

Run `kael_points_98858.py SOURCE HISTORICAL_CATALOG STOCK_KAELTHAS_XML ADAPTED_MAP BASELINE_LEDGER FRESH_OUTPUT CONTROL1 CONTROL2 CONTROL3 --report REPORT`. Run `audit_kael_points_98858.py SOURCE BASELINE_LEDGER FRESH_OUTPUT AUDIT_REPORT` to validate all fields and their physical framing independently. The source and control files remain private.
