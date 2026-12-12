# Replay commands have their own manager and retirement path

The user manager reached from the 98348 replay listener has a different factory from the [paired producer](COMMAND_CREATOR_98858.md). Its object overrides the reference, state and target slots. In the covered path, an active valid implicit order remains eligible for updates. Sending state zero to that active order marks the object for removal and runs compaction before the handler returns. A later reference needs a live object again.

[Static checker and reduced model](../replay_command_manager_98858.py) · [Receipt](../observations/replay-command-manager-98858.json) · [Recorded lifetimes](ORDINARY_COMMAND_CENSUS_98858.md)

## Binding the calls

The checker validates lengths and SHA-256 for three PEs and the separate static text. The 28 additional byte ranges reviewed in IDA are **98348 only**. All addresses below are RVAs, offsets are hexadecimal. Setup and access use the same two storage locations at 3761510 and 3761514. B68366 calls B67890. The two setup paths at B67A24 and B67C1D call 9D1A50 with the slot index. The second loop calls the same 16 indexed readers as the accessor at B67EF0. The accessor is reached via 9D1DF0 for users below 10 hex. This binds the table setup and lookup under ordinary initialized conditions. It leaves runtime pointer values and exceptional allocation paths unverified.

| Operation | 98348 | 98858 metadata candidate |
| --- | --- | --- |
| Manager table installed at 9D1A66 | 26AA1B8 | 26AD1B8 |
| Manager +38 factory | BF5C60 | BF3C60 |
| Manager +10 compact | BF58A0 | BF38A0 |
| Command table installed at BF5CA4 | 26EDD30 | 26F0D30 |
| Command +08 install | 2031900 | 2034B70 |
| Command +28 state | BF5850 | BF3850 |
| Command +30 target | BF5E90 | BF3E90 |

Seven-entry unwind neighborhoods are checked directly and via 98785. The 98348 point reader B5FCD0 did not pass this correspondence test and has no later address assigned. Nine slots across both tables agree with PE pointers in each image. These checks do not prove later instruction behavior.

## One handler at a time

* A type 27 must first pass 202AFB0. The issuer decodes through 202A7E0, looks up the user, and passes the sequence to 2031640. If absent, the factory calls 2031590 and initializes the user at +60, zero at +61 and zeros at +64 and +68. B609F9 sets the reference, B60A08 installs the descriptor and B60A14 requests activation. B60A1E calls manager +10.
* Types 103 through 105 require a manager, low bit of its +30 and unsigned +2C at least +24. They search with 2031BF0. A missing object receives no action. The 104 and 105 handlers also check the reconstructed target mask. Unit issues and updates share 63DFA0, which reads target flags, timer, tag, type link, optional owners and three coordinate words. The update slot calls 20320C0, then has separate paths for active objects including BF5BD0 if +68 is zero. No unconditional execution of the target action is inferred.
* The 103 handler calls +28 with 0 for state zero, 1 then 0 for state one, 1 for state two, and performs no setter call for state three. All four found-object paths reach manager +10 at B60C76. BF5850 first calls 2031620. An unchanged Boolean returns immediately. On a change to inactive, or activation failing 2031C20, it zeros +68 and sets +61 to one. A valid activation calls BF5BD0. That routine obtains the +20 result and calls BF5A30. With +68 zero the latter passes the descriptor to 97A720 and stores the result at +68. Its post-dispatch predicate 2031DD0 can request deactivation and target clearing.
* BF58A0 scans 16-byte entries, skips objects with +61 set during forward compaction, releases the tail and updates the list length. Assume stable callbacks and no reentrant changes. State 1 on an already active command then produces no new activation. On an inactive valid command it can dispatch once and retire. A type 27 on an already active object with a changed, successfully installed ordinary descriptor can also retire it. The installer toggles the setter off and back on. The direct activation writes leave the retirement byte set. The model explicitly tests equality, change and repeated state requests.

The model counts entry into the dispatch path, without claiming success of the ability, simulation or synchronization. It assumes an ordinary stable descriptor, no changed other-unit reference, and no callback rewriting the retirement byte. Admission and the legacy recorder still require independent evidence. The model does not turn a missing historical creator into a verified order.

```text
python replay_command_manager_98858.py PE98348 PE98785 PE98858 TEXT98348 OUTPUT_JSON
python -m unittest test_replay_command_manager_98858
```
