# Paired command creation and sequence reuse

The [listener](COMMAND_MANAGER_LOOKUP.md) looks up an existing command on updates. The pinned **98348** reference also exposes a separate producer path. All offsets below are RVAs or hexadecimal field offsets. The executable and static text each have a whole-file length and SHA-256 check.

* At `6D2060` the setup copies manager data twice. The routine at `2031A50` copies fields +20 and +24. At `6D20A3` the caller reads +20 of manager `2F36D58` into EAX and at `6D20BA` seeds the DWORD at `33A0E40` with that value.
* At `6D3D2C` the producer increments this DWORD **before** allocating the wrapper. It stores the incremented value at wrapper +2C. Calls at `6D3D98` and `6D3DAC` pass that same key to `2031640` for two managers, `2F36D58` and `2F36D30`. The two returned pointers occupy wrapper +30 and +38. The cleanup path at `6D4152` passes the single key to `2031EA0` for both managers.
* On an existing key the lookup returns before insertion. After insertion the unsigned comparison at `20316E9` updates manager +20 to the maximum of its previous value and the inserted key. A lower key can therefore be inserted without lowering that field. The manager's +38 factory at `6D1020` passes the key to `2031590`, which stores it at object +50 and clears +58.
* For **this factory's class**, slot +28 at `2031620` updates +58 when the requested boolean changes. The event 103 producer at `6D4540` first tests `6D57B0`. After that guard it requires both nonzero +58 on the wrapper's first object and a successful descriptor check at `2031C20` to emit state 1 or 2. It adds one to descriptor flag bit 19. If either of those last two checks fails it emits state 0. The object at wrapper +38 also receives work on the nonzero branch.

The [comparison](../observations/command-creator-98858.json) checks 23 sites in build order 98348, 98785, 98858. Unique seven-entry unwind neighborhoods and gap lengths agree directly and via 98785. The contiguous pair of manager headers appears once in each file. The factory, state and target slot addresses independently agree with the PE pointers. The 98858 manager pair starts at `2F39D30` and its factory is `6D18A0`. These data locate candidates. Instruction behavior was verified only in 98348. The local factory's class has not been shown to govern every replay-side command object.

Allocation and publication are distinct. A later observed key can give a lower bound on prior allocation under a continuous counter, but it does not prove which command was active at a given loop. Tests must consider reinitialization and delayed issuance. No 41810 creator, missing target, command input or synchronization value is inferred.

```text
python command_creator_98858.py PE98348 PE98785 PE98858 TEXT98348 OUTPUT_JSON
```
