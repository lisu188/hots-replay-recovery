# Which issued commands can stay active?

The [replay command manager](REPLAY_COMMAND_MANAGER_98858.md) dispatches before checking whether an active command should remain available. On the recovered path a valid non-held explicit order usually reaches a default false callback. Four classes replace it for six command slots. Two of those classes are especially common in TEN. An attack or targeted ability cannot be classified solely by inspecting bit 19.

[Static checker and model](../ability_retention_98858.py) · [Verification](../observations/ability-retention-98858.json) · [Earlier command validator at a different slot](NATIVE_ABILITY_CALLBACK_ROUTE_2026-10-27.md)

## Reading the evidence

All addresses are hexadecimal RVAs in the separately identified 98348 instruction reference. The checker verifies the size and SHA-256 of three whole executables and the separate text, then binds 11,632 bytes in 69 ranges including their boundaries. For all three PEs, 19 entries in the class enumeration agree with independent reflected class records on the name address, length and ordinal. The class sizes, family, number of classes and abstract markers agree across images. Thirty-three seven-entry unwind neighborhoods agree directly and via 98785. The context helpers at 201D230, 201D320 and 201D410 are excluded from this correspondence. No instruction comparison to 98858 has been established.

* The call at 25F5D1 reaches 97DB00, which calls A51FE0. Its 15 concrete class registrations cover classes 4 through 18. The first four use inline stores. The remaining eleven pass the class number to A51F10. Each class record has stride 2A48. The lookup at A51A70 reads the presence bit at 36350C0 and the second command group at 3604290. A50B20 copies the active entries with stride A8.
* A27530 and the adjacent unwind fragments through A276DB initialize each entry. The write at A2762F installs A27830, a false return, at group offset 88 plus the entry stride. A27370 checks the command count and the enabled byte at offset 8 before reading that slot. Of 211 direct calls and tail transfers to 24 table helpers, two calls and two tail transfers select the offset-88 writer A277A0. The independent [earlier validator](NATIVE_ABILITY_CLASS_NAMES_2026-10-27.md) examines offset 80.
* On the replay path BF5B3A calls 2031DD0. A false result calls the state setter with zero and clears the target. For a stable object and no reentry, the setter marks it for removal. This is separate from movement, damage, resource spending or any effect of the preceding dispatch.

## Retention decision

First check 202AF70. A flag mask intersecting 18 passes this step. Otherwise the ability must be nonnull, the entry must exist and the command index must differ from FF. If bit 3 is set, byte 58 of the command must be nonzero. Bit 19 then returns true. With bit 3 set and a null ability A93100 writes 3 and returns true. Bit 6 is the next true branch. Otherwise 2031750 resolves the class and enabled command. A missing lookup returns false. Bit positions here are zero-based.

| Class | Command slots | Callback | Test after object resolution | Success output |
| --- | --- | --- | --- | --- |
| 5 CAbilAttack | 0, 1, 2 | B905A0 | Type 5 and byte 20C bit 0 | 3 for slot 0, otherwise 2 |
| 9 CAbilEffectTarget | 0 | BA6210 | Type 9 and byte 17C bit 1 | 2 |
| 12 CAbilMove | 0 | B9A4A0 | Type 12, byte 25C bit 1 and descriptor byte 9 at most 2 | 2 |
| 15 CAbilRedirectTarget | 0 | C09D80 | Resolve through C09A50, repeat A27370 on the redirected command | Delegated |

The 201D1B0 type tests use the resolved object. Offsets in the table are relative to the runtime object after removing its low tag bits. The model accepts the outcome of that lookup as an input. An unknown callback condition yields an unresolved result unless another condition already proves failure. In particular a historical state 1 does not establish a clear target flag, a successful issue or the existence of a missing creator. No wire fields are changed here.

```text
python ability_retention_98858.py PE98348 PE98785 PE98858 TEXT98348 OUTPUT_JSON
python -m unittest test_ability_retention_98858 test_replay_command_manager_98858
```
