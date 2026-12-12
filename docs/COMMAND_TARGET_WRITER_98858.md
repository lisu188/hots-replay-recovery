# How full orders and target updates write the same target

The [static verifier](../command_target_writer_98858.py) checks whole-file size and SHA-256 for the three clients and the separate static 98348 text, then checks the producer instructions. The [receipt](../observations/command-target-writer-98858.json) maps 20 sites directly from 98348 and independently through 98785 to 98858. The latest two mappings use unwind metadata. The instruction findings below apply to **98348**. Hexadecimal addresses are RVAs.

## Choosing an event

Within the wrapper described in [paired creation](COMMAND_CREATOR_98858.md), call the object at offset +30 the primary and the object at +38 the shadow. The comparisons use their +58 state words and predicate 2031C20. The following paths assume the surrounding checks succeed.

* At 6D1B00, when wrapper bit 0 is clear and bit 2 set, the routine takes the update path without testing for a full order. Otherwise an active primary passing the predicate with an inactive shadow reaches the full-order writer at 6D1B6D. That path jumps past the update and manager comparison. At 6D55CA one writer of wrapper bit 2 tests that bits 3 and 19 in primary +14 are both clear. This identifies one writer only.
* The update path at 6D1BEB checks wrapper bit 2 or the primary state and predicate. It requires a point or unit mask in primary +38. It compares primary +18 with shadow +18 at 6D1C21. If unequal, it can call 6D46C0 at 6D1C4E. A successful update copies the primary target into the shadow via slot +30 at 6D4866.
* At 6D1C72 the routine compares the state-and-predicate results of both objects. A mismatch reaches 6D4540 at 6D1CC8. The update can thus precede a manager record in the same pass. The manager writer chooses 0 for an inactive or rejected primary, otherwise 1 plus bit 19. The shadow's state setter is called at 6D1D9C.

The full order at 6D4331 has ID 27. At 6D4385 it passes the primary descriptor at +8 to 202ADB0. The sequence comes from descriptor +48 and the target from +10, equaling primary +50 and +18. The two update writers use those same offsets. Both point paths call 63D0D0 (202AE86 and 6D4789). Both unit paths call 63CD00 (202AED3 and 6D4839). Thus the update describes the primary target **at emission**. A [later full order on the same key](RETURNING_ORDERS_98858.md) can describe a different target.

## The distance test

At 63DC60 the point and unit bits must match separately before comparing coordinates or unit identity. For points, 63D600 supplies two words of 32 bits each. After the exact-equality shortcut, differences are computed in 32 bits, sign extended, squared and added in 64 bits. The unsigned comparison at 63DD31 and `setbe` at 63DD39 include the radius itself. The caller loads 256 from 2FAC298. A unique 68-byte data neighborhood matches in the two newer images including the radius at 2FAF298 in 98858. This proves an initial data value. The [71 modern recordings](POINT_THRESHOLD_CONTROLS_98858.md) independently support this threshold on ordinary point updates. A change to a unit target interrupts the comparison.

[Historical results](../observations/historical-point-threshold-98858.json) use 33 distinct recordings through 65006. Per user, retain 25, 27, 28, 29, 101, 102, 103, 104 and 105. Keep the last point from 27 or 104 across 103 only. Reset on a nonpoint order, a unit update or any other retained event. The ordinary subset requires that the last physical 27 had no ability and flags 0x100108 (41810 and 42178) or 0x80108 (later).

* All 861,670 unkeyed point updates with this ordinary history and an available point exceed the threshold. In TEN, all 21,585 such differences exceed it.
* All 355,610 keyed point starts with this history immediately after a state-zero close also exceed it. They require a following same-key state 1 or 2 in the same loop. TEN contributes 9,929. Of the 195 comparable TEN starts after an order instead of a close, 18 are at or below threshold.
* Removing the ordinary-history filter gives 225 exceptions to the first result and 49 to the second, all in other 41810 recordings after flags 0x300100 and link 172 ([Abathur Stab](ABATHUR_ORDERS_98858.md)). A prior descriptor does not by itself establish the active ability or key.

These tests constrain candidate histories. No distance identifies a unique issuing order. The 41810 producer, the trigger for reusing an old descriptor, and the precise original order of insertion remain unresolved. No input or synchronization value is added by this study.

## Reproduction

Use the [descriptor study](COMMAND_DESCRIPTOR_HISTORY_98858.md) inputs. Run the Python verifier first to pin the binaries. The [headless IDC](../read_command_target_writer_98858.idc) reads the verified text as raw x86-64 data. It produced 1,022 instructions across seven selected ranges, with no gaps. The analysis logs and IDA database stay private.

```text
python command_target_writer_98858.py PE98348 PE98785 PE98858 TEXT98348 OUTPUT
idat -A -a -c -pmetapc -TBinary -bBA00 -LLOG -oDATABASE -Sread_command_target_writer_98858.idc TEXT98348
python historical_point_delta_98858.py TEN CONTROLS_JSON PUBLIC_FIXTURE_DIRECTORY HISTORICAL_REPORT
python -m unittest test_historical_point_delta_98858
```
