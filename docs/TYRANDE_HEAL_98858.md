# Light of Elune on allied heroes

Twenty further TEN orders pass the checks against the [27,034-input parent](CHECKPOINT_27034_98858.md). Tyrande targets Greymane eight times, Kael'thas seven times and Sonya five times. Each command keeps its loop, user, sequence, flags 256, command index zero, absent command data and complete XYZ. Ability 351 becomes 674. The target type becomes 614, 632 or 542 respectively. Tag index and generation stay unchanged as the generation field grows from 18 to 22 bits. The vector is absent.

## Evidence

[Game two of 27911](https://heroeslounge.gg/match/view/27911) supplies 140 ordinary-mode unit issues on link 674. A single living Tyrande is selected for 138. Of those, 127 target another friendly hero and 11 name the caster explicitly. The two remaining issues contribute no role evidence. The [independent check](../audit_tyrande_heal_98858.py) finds the unique ordinary spell that targets allied heroes including its own caster without hitting an opponent. This separates the heal from Elune's Chosen, whose filter excludes the player. On the historical side only one primary allied spell meets the ordinary-unit test. The [command card and data check](TYRANDE_MARK_98858.md) binds both roles to the Tyrande catalog. The two recent content inventories agree on the 145,936-byte XML member.

The [eleven recordings](../observations/tyrande-heal-controls-98858.json) include three historical matches, the 98785 [point-mode reference](TYRANDE_POINT_MODES.md) and seven 98858 matches. Additional current references include [27936](https://heroeslounge.gg/match/view/27936), [27939](https://heroeslounge.gg/match/view/27939) and [27909](https://heroeslounge.gg/match/view/27909). All spell observations retain physical frame lengths and deltas during verification. The game data is kept private.

| TEN form | Recorded | Admitted | Remaining evidence needed |
| --- | ---: | ---: | --- |
| Unit, flags 256 | 24 | 20 | A wizard minion, a conflicting Greymane position and two hero heights |
| Empty, flags 524544 | 7 | 0 | Same spell and empty choice with flags 262400 on 98858 |

The empty choice is distinct from an explicit cast on oneself. Deleting any one of the model's zero bits 9 through 15 maps 524544 to 262400. The older 98785 reference has 18 such commands. The seven current recordings supply 159 empty choices with different flags. None qualifies the missing form. The other historical empty mode, 2621696, does have the predicted 1310976 in 65 current cases.

The conflicting Greymane target occurs at ordinal 39,943. At 53,384 and 87,275 the recorded heights exceed the reconstructed terrain by 48 and 12 fixed units. Neither interpolation order closes those gaps. The wizard minion at 5,728 lacks the required hero identity. The [projection](../observations/tyrande-heal-98858.json) makes no statement about landing a heal, match simulation, synchronization or playback.

## Reproduction

Use the old roster, the 98785 and 98858 catalog inventories, the current Tyrande member and the attackable-wells map. The control argument list consists of every replay identified in the eleven-recording report, including TEN. Use the same geometry and life inputs as [Hunter's Mark](TYRANDE_MARK_98858.md). The last command before the tests takes the game-two recording from 27911.

```text
python tyrande_heal_controls_98858.py ROSTER PRIOR_INDEX CURRENT_INDEX XML WELLS CONTROLS ELEVEN_FILES...
python tyrande_heal_98858.py TEN GATE WELLS TIMERS CATALOGS observations INTERVALS CONTROLS INPUTS27034 FRESH
python audit_tyrande_heal_98858.py TEN WELLS TIMERS INTERVALS INPUTS27034 FRESH GAME_TWO observations AUDIT
python -m unittest test_tyrande_heal_98858 test_tyrande_mark_98858
```

Two builds reproduced the same 680-byte detached stream, 326-byte ledger and receipt. The stream's SHA-256 is `9523d6735e44e1994b42ed50df940f3da5b9538f42080c38ccdd09ac3755b124`. The [audit](../observations/audit-tyrande-heal-98858.json) rebuilds the selection, eligibility, friendly target, terrain and tag checks, restores 20 original frames and rejects nine mutations.
