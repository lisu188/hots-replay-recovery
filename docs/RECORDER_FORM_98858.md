# TEN's commands in the form a 98858 recorder writes

[Rules measured on genuine recordings](../observations/recorder-rules-98858.json) · [Result](../observations/recorder-form-98858.json) · [Audit](../observations/recorder-form-audit-98858.json) · [Fire records](FIRE_RECORDS_98858.md)

The projections, of which [the newest](ABILITY_ORDERS_98858.md) places 101,866 inputs, keep TEN's recorded inputs one for one. That is right for recovering data, but the two builds do not write one command the same way, so a one-for-one stream contains records that no 98858 client produces. This stage applies to a finished projection and writes its commands the way the current recorder does. The projection itself stays unchanged inside the result.

## Why the two forms differ

In build 41810 a player had one current command. Plain updates and releases carried no number and always meant that command. In build 98858 every update and release names its command, and several commands can be open at once. Three habits of the old recorder have no counterpart there.

| Old habit | In 24 recordings of build 41810 | In 83 recordings of build 98858 | Now written as |
| --- | --- | --- | --- |
| To continue an open command after another one, repeat its full order under the old number | 3,561 returns, all with the descriptor of the command they return to | 0 of 2,414,946 orders reuse a number | The update or release alone, with its number |
| Repeat a unit target when the unit has moved | 6,117 of TEN's 6,272 plain unit updates | 0 of 10,793 unit updates name the same unit again | Nothing |
| Write nothing more for a command that was displaced and not continued, and nothing after a queued order | 382 displaced commands in TEN, 9,855 in the 23 others | All 1,913,174 held commands are released, except 6 that were open when a player left or was reset. All 9,014 queued orders are released by the player's next record on the same tick | A derived release |

The same function that found no breach in the genuine recordings also reads the converted streams:

| Measured rule | Genuine 98858 | Projection with 101,866 inputs | This stage |
| --- | ---: | ---: | ---: |
| Orders on a number already used | 0 | 83 | 0 |
| Unit updates that name the same unit again | 0 | 5,993 | 0 |
| Point updates within 256 units of the last point | 0 | 0 | 0 |
| Queued orders without an immediate release | 0 | 15 | 0 |
| Commands never released | 6, at a leave or reset | 381 | 0 |
| Ordinary orders issued while another ordinary one is open | 0 | 249,614 pairs | 0 |
| Most commands of one player open at once | 4 | 140 | 2 |

## What changes

| Recorded inputs | Before | After |
| --- | ---: | ---: |
| With a record in the stream | 101,866 | 95,815 |
| Repeat a target that is already set, no record needed | – | 6,052 |
| Releases without an object on 98858 | 258 | 258 |
| Still unresolved | 2,133 | 2,132 |
| All | 104,257 | 104,257 |

* 6,051 records that only repeat a target disappear. One more had no translation, and needs none for the same reason.
* 25 returns that bring a new target become an update with the number of their command.
* 396 releases are **derived**. No recording contains them. They are listed separately with their reason and are never counted as recovered inputs.

The stream now has 80,823 records. The private archive has 14,165,209 bytes, SHA-256 `c02f2201bb2519c0d8ca1eec686671d120bb6c4e73f0053642c2c17a238eb77b`. Two builds are identical.

## What is still open

| Cause | Recorded inputs |
| --- | ---: |
| Order on a soldier of the first wave, whose tag must change ([why](WAVE_READY_98858.md)), with its later updates and release | 342 |
| Order on a cloaked clone of Nova, whose type no longer exists, with the same | 56 |
| Order without a number, or on a stored unit target | 7 |
| Click on a soldier of the first wave | 34 |
| Sound positions reported by the client | 998 |
| Dialog controls | 313 |
| Transmissions and cutscene ends | 353 |
| Talent choices | 29 |
| All | 2,132 |

## Where a derived release goes

For a queued order the genuine recordings leave no choice: directly after it, on the same tick.

For a displaced command the recording does not say when the button came up. The release is placed directly after the order that displaced the command, on the same tick. That is the last moment at which the old recording can still refer to it. It is also a normal place: 21,174 of 80,834 displaced commands in the genuine recordings are released on that very tick. The others follow later or receive another target first. This is a choice, not a measurement.

In the [static receiver model](REPLAY_COMMAND_MANAGER_98858.md) a release retires the command object and dispatches nothing. A second order on an open number can retire the object early, so that the player's following updates and release find nothing. A repeated unit target [can reach dispatch again](ORDINARY_TARGET_DELIVERY_98858.md). Whether that second dispatch mattered in the original match is unknown. This stage drops the repeats because the current client never writes them, not because they are proved to be without effect.

## Checks

The audit does not call the builder. It takes the command structure from the separate index of the [offline checkpoint](OFFLINE_CHECKPOINT_90851.md), replays each of the 20,813 commands once as recorded and once as written, and requires a reason for every difference. A second codec reproduces all 80,823 records. The unit tests corrupt a small result in 22 ways, and the audit refuses each of them.

## Limits

* The rules describe what a recorder writes. They do not show that the simulation reaches the same state from it.
* 2,132 inputs still have no translation. The first is at ordinal 33, loop 68.
* None of the 308 target synchronization values is known, and nothing was played back.

## Reproduction

```text
python recorder_rules_98858.py TEN INDEX observations CONTROLS PUBLIC --output observations/recorder-rules-98858.json
python recorder_form_98858.py TEN PROJECTION --private-output PRIVATE_ZIP
python audit_recorder_form_98858.py TEN PROJECTION PRIVATE_ZIP
python -m unittest test_recorder_form_98858
```

INDEX comes from `reference_cohort_98858.py`. CONTROLS and PUBLIC are the private lists of old recordings used by `command_descriptor_history_98858.py`. A later projection needs its length and digest in `PROJECTIONS`.
