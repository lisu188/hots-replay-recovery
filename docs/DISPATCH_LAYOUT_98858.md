# First synchronization metadata in 2.57.1.98858

The original Windows x64 executable contains the same 1,024 CRC lookup words at RVA `0x264B210` as in builds 98348 and 98785. Each file contains three identical copies. The dispatch copy is uniquely identified by its left flank and, independently, by the offsets of six pointers after the table. The first 24 bytes at each pointer destination also match in all three images. The right-hand pointers moved by `0x3000` since 98785, so a literal comparison across that boundary fails.

The first seven context pointers and the getter at offset `0x110` locate the table at RVA `0x27BF518`. For 15 sites, directly matching the five adjacent exception descriptors of 98348 against 98858 gave the same candidates as matching via 98785. For sites falling between exception entries the verifier also checks the gap length. Direct matches come from PE metadata. The 98348 instruction checks use the separately pinned static reference.

| 98858 candidate | RVA range, end exclusive |
|---|---|
| Build synchronization vector | `0x96F2E0–0x96FA24` |
| Dispatch CRC enclosing function | `0x132BD70–0x132C0B9` |
| Frame accumulator | `0x132D0D0–0x132D392` |
| Synchronization record producer | `0x132D7B0–0x132D92E` |

Headless IDA 9.0 read all 1,024 CRC words, all eight context pointers and the four exception entries directly from the 98858 PE. Current instruction behavior, synchronization records and playback remain unverified. These checks do not require a game process.

To reproduce, use the three pinned PE files, the existing private 98348 static text and an empty temporary directory for the IDA database. Use the repository root and its standard Python dependency paths.

```sh
python dispatch_layout_98858.py PE_98348 PE_98785 PE_98858 STATIC_TEXT_98348 > layout.json
idat -A -a -c -Lreadback.log -otmp/dispatch.i64 -Sread_dispatch_layout_98858.idc PE_98858
python verify_dispatch_ida_98858.py PE_98858 layout.json readback.log
```

## What the 30 TEN commands contribute at loop 64

The decoded 98348 dispatcher starts the raw command register at `0xffffffff`. For each admitted event, it processes the absolute loop (little-endian 32 bits), mapped player (one byte), and standalone payload CRC32 (little-endian 32 bits). Applied in that order to the 30 projected 98858 TEN inputs, these fields form 270 bytes with SHA-256 `6f5029f004a30e6155a83f9c100abd64f698e13948214ac9d1e92f307f703403`. The current lookup words, a bitwise calculation and zlib give the same conditional command register, `0xdd0bb8e0` after loop 64. The first update gives `0x79167cd3`. The offline harness also checks each of 104 independent state or input bits, the all-zero case and one mixed case.

The current PE's stored bytes at the candidate seed, getter and frame-publication calls differ from the 98348 instruction reference. Only four of 204 positions in the dispatch update, four of 706 in the per-frame accumulator and two of 382 in the record producer match those old decoded bytes. This leaves the current instruction behavior unverified. Confirming it requires a build-specific static reference or independent observations that can distinguish the seed, admitted inputs, byte ordering and frame/record recurrence.

In the 98348 reference the first recorded word also depends on the preceding frame state, setup and ordered queues, and the simulation history vector. The actual history of those values through loop 64 for TEN in 98858 remains unknown. The command-register result supplies one conditional input to that calculation. The target record count verified is 0 of 308.

```sh
python dispatch_contribution_98858.py PE_98348 PE_98858 STATIC_TEXT_98348 layout.json ORIGINAL_TEN TEN_98858_THROUGH_LOOP64
```
