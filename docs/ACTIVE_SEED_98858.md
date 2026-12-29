# TEN's gameplay streams on the normal setup path

[Setup measurements](../observations/active-seed-98858.json) · [Native checks](../observations/active-order-native-98858.json) · [Active-list constraints](ACTIVE_ORDER_98858.md)

Under the normal setup assumptions below, slots 0 through 9 each consume one draw. The **eleventh** output of the game initialization sequence supplies the initial word for each of the 15 ordinary streams. TEN's two recorded random fields agree and both are preserved. The next steps in the game can change the bank selection, draw positions and list membership. No one of the recorded blocker slots has been assigned to a target soldier.

## From lobby data to a game decision

Addresses are 98348 RVAs. The [static verifier](../verify_active_order_98858.py) binds the full files, selection of the normal setup branch and direct instructions. The [input verifier](../active_seed_98858.py) checks the selected type layout and reconstructs the forward draws.

1. Gameplay sites E0C123 and E0C27E query slot 6 through CC6BF0. That routine reads a pointer at manager+448h+8×index for indices below seven. E0C13A calls D00F40. E0C2D0 later passes index -1 to D01CD0. Another path at D00E09 and D00E3C uses the same register as owner for both calls. The model requires a surviving owner and the [normal setup branch](PREDECESSOR_ORIGIN.md).
2. D00F90 uses a setup copy at frame+F0h. D0099C and D009B6 copy the word at setup+1D428h. This is the first word after the 16 slots at E1A8h with stride F28h. The next field at 1D42Ch is optional. The cached CRC at 1D438h is 16 bytes later than the initialization word. D01167 passes the word at frame+1D518h to 1F1D740 with state storage at owner+18h.
3. D0123E passes the state to 97BCA0 in R8. That function preserves it in RSI and passes it at 97C0D8 to 134B0D0. For each of the setup slots it reads a copy from 645A90. That copy handles an unconditional control byte, an optional at +1/+2, a byte at +3 and option pairs at +4/+5 and +6/+7. The type-730 graph and the independent protocol give control, user, team, color and race in that order. The resolved inputs in this cohort have explicit colors and absent race preferences.
4. 134B236 skips control below two. A present option at +6 selects the stored byte at +7. Otherwise the routine counts allowed bits, calls 1F1CF00 at 134B297 exactly once and multiplies the output by the option count. Even the zero-length route at 134B25D goes through that call. There is no observer exclusion at this call. The count used here depends only on the control and presence fields. The model assigns no guessed race.
5. On the normal route D02193 passes owner+18h in R9 to 9796B0. The entry saves R9 at its incoming stack pointer plus 20h. After eight pushes and the frame adjustment this is frame+77h. At 97A1C9 the saved pointer is passed to 1F1CF00. 97A1D4 passes the result to B623F0. Its first loop initializes the fifteen eight-byte states at 37613D8h with that word and its second initializes fifteen at 3761450h with zero. This last result requires no additional changes to the owner state between the two consumers.
6. GameSetSeed and GameSetSeedLocked resolve to VM entries 709 and 710. The former initializes the currently selected bank. A change to locked selects and clears the second bank. A change back selects the first. These transitions, the other consumers of stream 12 and every intervening unit traversal matter for a prediction after initialization.

## Independent checks

The 112 modern setup members were compared across the native type-775 graph and the named Blizzard protocol, including 9,899,967 nodes, and were rebuilt byte for byte. The four historical members were decoded and rebuilt in protocol 41810. The normal-route model uses 1,298 forward draws across these cases, comparing the slot draws and bank initialization against separate arithmetic. The historical rows test the modern projection of recorded inputs. They make no claim about the internal behavior of build 41810.

| Source build | 10 slot draws | 11 slot draws | 12 slot draws | Including bank-word draws |
|---|---:|---:|---:|---:|
| 41810 | 4 | 0 | 0 | 44 |
| 98348 | 10 | 2 | 3 | 173 |
| 98785 | 13 | 1 | 0 | 155 |
| 98858 | 72 | 9 | 2 | 926 |

The extra 22 draws occur on observer slots with control two. In TEN, the six observer positions have control one. The [adapted setup](SETUP_ORIGIN_98858.md) passes the same input comparison with both extremes of the mod checksum word as in-memory test patterns. The patterns are never exported as a proposed setup. The file checksum remains unknown.

```text
python active_seed_98858.py PE98348 TEXT98348 PE98858 INDEX_116 observations WELLS_SETUP_PARTS FRESH_JSON
python -m unittest test_active_seed_98858
```

The current table anchor and setup values can be verified offline. Unwind locations on 98858 alone do not authenticate the current instructions. The unchanged-owner assumption remains conditional, and the script, filter, hidden lifetime and later draw schedule remain essential. No recording was played. No input, tracker or synchronization record was promoted.
