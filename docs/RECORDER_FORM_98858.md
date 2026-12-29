# TEN's commands in the form a 98858 recorder writes

[Rules measured on genuine recordings](../observations/recorder-rules-98858.json) · [Result](../observations/recorder-form-98858.json) · [Audit](../observations/recorder-form-audit-98858.json) · [Fire records](FIRE_RECORDS_98858.md)

The [projections](STORED_TARGETS_98858.md) keep TEN's recorded inputs one for one. That is right for recovering data, but the two builds do not write one command the same way, so a one-for-one stream contains records that no 98858 client produces. This stage applies to a finished projection and writes its commands the way the current recorder does. The projection itself stays unchanged inside the result.

## Why the two forms differ

In build 41810 a player had one current command. Plain updates and releases carried no number and always meant that command. In build 98858 every update and release names its command, and several commands can be open at once. Three habits of the old recorder have no counterpart there.

| Old habit | In 24 recordings of build 41810 | In 83 recordings of build 98858 | Now written as |
| --- | --- | --- | --- |
| To continue an open command after another one, repeat its full order under the old number | 3,561 returns, all with the descriptor of the command they return to | 0 of 2,414,946 orders reuse a number | The update or release alone, with its number |
| Repeat a unit target when the unit has moved | 6,117 of TEN's 6,272 plain unit updates | 0 of 10,793 unit updates name the same unit again | Nothing |
| Write nothing more for a command that was displaced and not continued, and nothing after a queued order | 382 displaced commands in TEN, 9,855 in the 23 others | All 1,913,174 held commands are released, except 6 that were open when a player left or was reset. All 9,014 queued orders are released by the player's next record on the same tick | A derived release |

The same function that found no breach in the genuine recordings also reads the converted streams:

| Measured rule | Genuine 98858 | Projection with 97,245 inputs | This stage |
| --- | ---: | ---: | ---: |
| Orders on a number already used | 0 | 55 | 0 |
| Unit updates that name the same unit again | 0 | 4,746 | 0 |
| Point updates within 256 units of the last point | 0 | 0 | 0 |
| Queued orders without an immediate release | 0 | 15 | 0 |
| Commands never released | 6, at a leave or reset | 339 | 0 |
| Ordinary orders issued while another ordinary one is open | 0 | 209,952 pairs | 0 |
| Most commands of one player open at once | 4 | 130 | 2 |

## What changes

| Recorded inputs | Before | After |
| --- | ---: | ---: |
| With a record in the stream | 97,245 | 92,472 |
| Repeat a target that is already set, no record needed | – | 5,038 |
| Releases without an object on 98858 | 258 | 258 |
| Still unresolved | 6,754 | 6,489 |
| All | 104,257 | 104,257 |

* 4,782 records that only repeat a target disappear. 256 more had no translation, and need none for the same reason.
* 20 returns that bring a new target become an update with the number of their command.
* 9 updates and releases come back. They had been withheld only because the return before them was.
* 348 releases are **derived**. No recording contains them. They are listed separately with their reason and are never counted as recovered inputs.

The stream now has 78,292 records. The private archive has 11,435,357 bytes, SHA-256 `4a15928bebb4d16b1bf7a521e693a41330ffb7b67eba9ef8301b3c216336b05f`. Two builds are identical.

## What is still open

| Cause | Recorded inputs |
| --- | ---: |
| Repeated order on a unit that has no translation yet, with its later updates and release | 2,965 |
| Full recorded order without a translation, with its later updates and release | 778 |
| Order while Abathur's Monstrosity is selected, whose current type number is unknown | 717 |
| Order whose ability or flags have no accepted form | 184 |
| Later unit target of a converted order | 12 |
| Order without a number, or on a stored unit target | 7 |
| Sound positions reported by the client | 998 |
| Dialog controls | 313 |
| Transmissions and cutscene ends | 353 |
| Unit clicks | 120 |
| Talent choices | 29 |
| Selections and pings | 13 |
| All | 6,489 |

## Where a derived release goes

For a queued order the genuine recordings leave no choice: directly after it, on the same tick.

For a displaced command the recording does not say when the button came up. The release is placed directly after the order that displaced the command, on the same tick. That is the last moment at which the old recording can still refer to it. It is also a normal place: 21,174 of 80,834 displaced commands in the genuine recordings are released on that very tick. The others follow later or receive another target first. This is a choice, not a measurement.

In the [static receiver model](REPLAY_COMMAND_MANAGER_98858.md) a release retires the command object and dispatches nothing. A second order on an open number can retire the object early, so that the player's following updates and release find nothing. A repeated unit target [can reach dispatch again](ORDINARY_TARGET_DELIVERY_98858.md). Whether that second dispatch mattered in the original match is unknown. This stage drops the repeats because the current client never writes them, not because they are proved to be without effect.

## Checks

The audit does not call the builder. It takes the command structure from the separate index of the [offline checkpoint](OFFLINE_CHECKPOINT_90851.md), replays each of the 19,496 commands once as recorded and once as written, and requires a reason for every difference. A second codec reproduces all 78,292 records. The unit tests corrupt a small result in 22 ways, and the audit refuses each of them.

## Limits

* The rules describe what a recorder writes. They do not show that the simulation reaches the same state from it.
* 6,489 inputs still have no translation. The first is at ordinal 33, loop 68.
* None of the 308 target synchronization values is known, and nothing was played back.

## Reproduction

```text
python recorder_rules_98858.py TEN INDEX observations CONTROLS PUBLIC --output observations/recorder-rules-98858.json
python recorder_form_98858.py TEN PROJECTION --private-output PRIVATE_ZIP
python audit_recorder_form_98858.py TEN PROJECTION PRIVATE_ZIP
python -m unittest test_recorder_form_98858
```

INDEX comes from `reference_cohort_98858.py`. CONTROLS and PUBLIC are the private lists of old recordings used by `command_descriptor_history_98858.py`. A later projection needs its length and digest in `PROJECTIONS`.
