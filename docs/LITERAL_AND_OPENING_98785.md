# TEN's first 33 game inputs on build 98785

The private 98785 game projection contains all source ordinals 0–32 through loop 65, including the first sync boundary at loop 64. The sparse stream then retains the original cameras, literal trigger chat, and qualifying final departures through loop 19,732. It contains 17,630 of 104,257 source inputs and occupies 141,205 bytes. The first unrepresented input is ordinal 33, the sound-instance report at loop 68. No target state checksum has been verified.

| Private output | Frames | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| Literal loading, sound and client options at loop zero | 22 | 539 | `00e67decdb443c01b2193479b43fee74a21c5a6c13404ff2c79c64cc47416222` |
| Consecutive opening through loop 64 | 30 | 671 | `314387499174606f72cff46774abec3b634c1f09baf8f562c0c30db241f55e92` |
| Consecutive opening through loop 65 | 33 | 701 | `c50b8e79e9ef5aa20be56dc0abb0df4cfa061b85aeb1c19977e4828b7516380a` |
| Sparse game stream | 17,630 | 141,205 | `6f62b863c8ed893e37f47ec0ab0288adf1df661a805c3006e338cb992cf2959a` |

The historical build and base-build values in each of TEN's ten options records become 98785. All other option values, including the original synchronization settings and private hotkey profiles, are preserved. TEN reports the same ordered sound-hash and length lists in all ten opening sound events. A genuine 98785 Dragon Shire recording repeats that descriptor ten times. The three other map controls have different sound lists. The map-specific witness establishes the descriptor values. It cannot determine the later sound-instance handles. [Dragon Shire control](https://heroeslounge.gg/match/view/27750) · [Literal input receipt](../observations/literal-inputs-98785.json)

The candidate retains the same MapInfo, Objects and terrain XML as the verified gate map. The original game's 17,593 camera events encode identically at their actual enclosing frame deltas. Four current controls cross-check 156,130 physical camera frames, 34 literal chat frames and 11 qualifying final departures. The original replay supplies every converted payload and its user and time.

Seven genuine 98785 recordings establish all four hero unit links, subgroup priority 15, intra-subgroup priority 1, unit count 1, and the sequence layout of 65 initial point commands, 845 associated point updates and 64 state-zero closes. Each of the four links has a physical single-unit selection strictly later than the corresponding hero birth and before any recorded death or owner change. In particular Greymane also has a same-loop case, while two independent recordings establish strict ordering. In TEN the historical links 807, 64, 739, 827 become Greymane 614, Brightwing 470, Anub'arak 468 and Kael'thas 632, respectively. TEN's own slot and generation are repacked using the 22-bit generation field. The four projected opening slots and birth times remain conditional on the verified 98348 startup allocation also occurring on the 98785 candidate. The opening wire and the receipt for the relationships are reproducible offline. [Selection and command receipt](../observations/opening-inputs-98785.json)

The separate 98348 and 98785 executable protocol measurements support the native-derived game codec. Each 98785 recording is also pinned by whole length, SHA-256, build fields and data root. Both named and native-derived encoders reproduce the output. Removing the eleven source ordinals admitted by the opening calculation restores the 17,619-frame literal stream byte for byte. [Protocol comparison](LIFT_PROTOCOL_98785.md)

Run with the repository, its pinned Blizzard protocol modules and MPQ dependency on PYTHONPATH. CONTROLS contains the three November fixture files named `SHA256.StormReplay`. EXTRA contains the four additional Heroes Lounge replays named `SHA256.private.StormReplay`. DRAGON is the `5cb12413…` archive in EXTRA. Both output directories must be new. The source recordings, generated game bytes and ledger remain private.

```text
python literal_inputs_98785.py TEN GATE_ORDER_MAP SEASONED_MARKSMAN_MAP CONTROLS DRAGON NEW_LITERAL_DIR
python opening_inputs_98785.py TEN TRACKER_98348_THROUGH_FIRST_SYNC NEW_LITERAL_DIR CONTROLS EXTRA NEW_JOINED_DIR
```
