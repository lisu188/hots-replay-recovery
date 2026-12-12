# Which native branch can emit an update and state two together?

The [offline model](../implicit_command_path_98858.py) checks a single successful pass of the **98348** producer. Its inputs describe one paired wrapper with a stable, active primary and ordinary implicit descriptors on both objects. Under these assumptions, the update and state-two manager can occur together only when wrapper bit 2 is set, bit 0 is clear, and the shadow is inactive. The target comparison must also detect a change. Other routes need separate analysis.

The [receipt](../observations/implicit-command-path-98858.json) checks the three original executables and the separate static text by length and SHA-256. IDA provided the 98348 disassembly. A direct unwind mapping and an independent mapping through 98785 agree for ten sites. Five slots also agree with each PE's vtable pointers. Later instruction bodies and the 41810 producer are unverified. Addresses and offsets below are hexadecimal.

## Object operations

| Slot | 98348 RVA | 98858 candidate | Observed 98348 behavior |
| --- | --- | --- | --- |
| +08 | 2031900 | 2034B70 | Conditionally install a descriptor, including target and sequence |
| +10 | 6D0EC0 | 6D1740 | Resolve object +60 through A35360 |
| +18 | 6D0EE0 | 6D1760 | Compare and update the +60 reference |
| +28 | 2031620 | 2034890 | Set the active state at +58 |
| +30 | 20320C0 | 2035330 | Compare and conditionally assign the target at +18 |

The +08 method passes comparison mask DB and radius zero to 202B590. That comparison includes the ability index or FFFF, command byte, selected flag bits and the +48 sequence via mask bit 4. Equality exits without installing. A null ability path also checks the command byte against a sentinel and excludes a valid +44 other-unit handle. On the successful path 2031982 copies the ability pointer. It writes the flags at +14 and sequence at +50. It only toggles an already active +58, conditionally restoring it after the basic predicate. The 6D43AB caller invokes +08 on the shadow after dispatching a full order, followed by +18. Those two calls alone do not turn an inactive shadow on. The later call at 6D1D9C explicitly sets +58 from the primary state and the selected branch.

## Implicit target acceptance

The full writer starts with an absent ability at 6D434A. A nonzero internal ability pointer sets the presence byte in 202ADB0. Restrict this path to a null pointer and flags 80108. Bit 3 satisfies 202AF70. Predicate 2031C20 then passes the descriptor to 2031C50. A null pointer takes the branch at 2031C8C to 2031D00. Bit 3 selects class 3 at 2031D12. With bit 18 clear, this requires a point or unit mask at descriptor +30.

For the target slot, 20317B0 independently returns class 3 for this null-pointer form. After the [target comparison](UNIT_TARGET_EQUALITY_98858.md), a changed point or unit passes the mask test at 203212E. The copy at 2032165 transfers the target, including its type, and clears flags 600. It leaves +58 untouched. An unchanged target keeps the shadow valid.

## One dispatch

Require successful producer guards and writes, stable objects, primary and shadow of this class, and no mutations from callbacks. A point or unit is present on the primary. At 6D1B00 the low wrapper bits decide whether to test for a full order.

| Wrapper & 5 | Shadow +58 | Changed target | Equal target |
| --- | --- | --- | --- |
| 0, 1 or 5 | zero | 27 | 27 |
| 4 | zero | 104 or 105, then 103 state 2 | 103 state 2 only |
| any | nonzero | 104 or 105 only | no event in this model |

The full-order branch skips the state comparison. On the other path a successful update calls the shadow target slot before comparing active and valid status at 6D1C72. A valid primary and inactive shadow differ. Bit 19 in 80108 selects state 2. A valid active shadow compares equal. The 64 combinations include both target classes and an empty shadow. Equality is allowed only for matching classes. A first-byte change in any of the 17 checked spans failed verification.

The [known bit-2 writer](COMMAND_TARGET_WRITER_98858.md) at 6D55CA cannot newly set it with either bit 3 or bit 19 present. This leaves an earlier setting, a different writer, another object class or different historical behavior unresolved. This model does not establish that the special state is reachable on an ordinary command. In particular, it does not turn a [legacy paired start](UNIT_OVERLAY_98858.md) into a verified full order. The [modern exposure test](ORDER_EXPOSURE_98858.md) also has no state-two witness.

```text
python implicit_command_path_98858.py PE98348 PE98785 PE98858 TEXT98348 FRESH_REPORT
python -m unittest test_implicit_command_path_98858
```
