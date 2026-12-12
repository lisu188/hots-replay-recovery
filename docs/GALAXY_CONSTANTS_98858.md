# Galaxy constant registration caller

Run `python audit_galaxy_constants_98858.py PE98348 TEXT98348 PE98858 CONSTANTS_TSV`
with the two client files, the independent 98348 text capture and the private
IDA export. Each TSV line holds the function VA, instruction VA, hex bytes and
disassembly. The first two columns may include a segment prefix. The checker
pins each binary by length and SHA-256 first. It converts VAs to RVAs and checks
each instruction against the capture. The on-disk 98348 bytes differ in this
range. The [receipt](../observations/audit-galaxy-constants-98858.json) records
the input identities and the hash of the independently verified code.

One 98348 unwind record spans `[0xAEEAA0,0xB0D7D0)`. All **22,635** instructions
cover 126,256 bytes with no gaps or overlaps. The entry references
`TriggerConstants`. Both short conditional jumps target the start of the first
argument setup at `0xAEEAD7`. From there through the epilogue the decoder accepts
only register and stack argument setup, direct calls to two helpers, stack
restoration and return. The first call has three extra stack writes. Assuming
normal returns from the callees, all **5,654** registration calls execute in order.

| 98348 callee RVA | R8 argument | Calls |
| --- | --- | ---: |
| `0xAEE9E0` | string pointer | 2,396 |
| `0xAEEA40` | 32-bit integer | 3,258 |

Every RCX name pointer and EDX length matches the NUL-delimited name sequence
in a 203,155-byte block at `0x26B5208`. The entire block occurs exactly once
at `0x26B8208` in 98858. It includes 1,942 distinct literal values referenced
by string calls. The other 245 values also occur as strings in 98858, with
eight absent at their former section-relative offset. Four additional ASCII
`c_` identifiers occur outside the block in both versions. This caller does
not register those four.

The check establishes data continuity. It leaves the 98858 code path, callee
side effects, actual call completion, replay synchronization and playback
unverified. The synthetic tests run with
`python -m unittest test_audit_galaxy_constants_98858`.
