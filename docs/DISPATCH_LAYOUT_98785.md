# First-sync CRC table and frame routines in build 98785

The installed client contains the same 1,024 CRC lookup words used by the build-98348 replay dispatcher. Both executables have three identical 4,096-byte copies. Thirty-two bytes before the older dispatch copy identify a unique location in each file. An independent 32-byte suffix identifies the same copy at RVA `0x2648210`. All 1,024 words also match a fresh calculation using the reflected CRC-32 polynomial. The 30 projected opening inputs from TEN through loop 64 yield `0xc0697f65` when processed in file order using this current table and the previously recovered dispatch algorithm. [PE evidence](../observations/dispatch-layout-98785.json)

The context table starts at `0x27bc628` in 98785. Seven independently located method candidates give one ordered pointer sequence in each image. Its slot at offset `0x110` points to `0x1324e20`, the independently mapped user-getter candidate. Static IDA read all seven pointers, the getter, the 1,024 CRC words and the four exception entries below directly from the current PE. [IDA readback](../observations/dispatch-layout-ida-98785.json)

| Older routine | 98348 start | 98785 candidate start | Current exception span in bytes |
|---|---:|---:|---:|
| Dispatch enclosing the command CRC update | `0x132e2b0` | `0x132b8c0` | 841 |
| Per-frame accumulator | `0x132f610` | `0x132cc20` | 706 |
| Sync record producer | `0x132fcf0` | `0x132d300` | 382 |
| Primary simulation vector builder | `0x9707a0` | `0x9708a0` | 1,860 |

Each structural candidate has a unique matching five-entry sequence of function lengths, unwind headers and unwind codes in the current exception directory. For a leaf after an exception entry the verifier also checks the length of the gap. These tests establish data and code locations to inspect. Instruction semantics, current dispatcher admission, the setup state and the simulation vector still need independent evidence. The target checksum at loop 64 remains unknown. [Older algorithm and projected inputs](FIRST_SYNC_DISPATCH_98785.md)

```text
python dispatch_layout_98785.py OLD_PE CURRENT_PE VERIFIED_OLD_TEXT ORIGINAL_TEN PROJECTED_GAME_STREAM
idat -A -a -c -LLOG -oFRESH_DB -Sread_dispatch_layout_98785.idc CURRENT_PE
python verify_dispatch_ida_98785.py CURRENT_PE DISPATCH_LAYOUT_JSON LOG
```
