# Galaxy native function signatures and call sites

The [reader](../galaxy_native_signatures_98858.py) recovers 2,016 distinct names, their return codes and declared argument codes in the 98348 reference. It checks every external call site in the adapted script closure. All 30,790 calls to 866 distinct external names have the recorded argument count. None of the 4,605 script definitions shares a native name.

## From registration to the script

The straight-line initializer at RVA 229F30 spans 72,893 reference bytes. Each call sets up a name literal in RDX and a destination in RCX. Destinations start at 4120B50 and increase by 24 bytes per entry. The register and stack stores may be interleaved with both address calculations. The reader accepts only the observed instruction forms, validates field completeness and uniqueness at each call and checks that every argument is consumed before the epilogue.

Eleven IDA-reviewed helpers at 200E0A0 through 200E507 write a transformed name pointer and the bytes at offsets 8, 9 and A onward. R8B gives the argument count, R9B the return code and successive stack slots the parameter codes. Zero and one argument share a helper. All 248 zero-argument entries have a dash in the first parameter slot. The descriptor index runs from zero through 2015. The branch at 1FFA994 limits its jump-table index to 7DF hex. The 8,064 bytes at 200ACCC contain 2,016 different destinations. [Results](../observations/galaxy-native-signatures-98858.json) give selected reference cases.

| Name | Reference index | Case RVA | Argument codes | Result | Script calls |
| --- | ---: | --- | --- | --- | ---: |
| TriggerAddEventMapInit | 752 | 2000104 | T | - | 4 |
| TimerCreate | 1361 | 20042B7 | empty | t | 92 |
| TriggerCreate | 1414 | 20048D2 | s | T | 1,303 |
| TriggerEnable | 1417 | 2004919 | T? | - | 1,578 |
| TriggerExecute | 1424 | 2004A1D | T?? | - | 276 |
| UnitCreate | 1453 | 2004CF2 | 4s44p3U | u | 23 |

Using the [recovered lexer](GALAXY_PARSER_98858.md), the argument counter follows nested parentheses and treats strings as single tokens. Counts per name must independently match the [source inventory](GALAXY_CALLABLES_98858.md). This checks arity, leaving type correctness and execution order unresolved.

## Build limits

The tool checks whole-file size and SHA-256 for both PEs and the separate text. All instruction and case evidence is specific to 98348. The 98858 unwind metadata places the initializer and the dispatch site at candidate RVAs 229230 and 1FFDC01. It also contains each complete NUL-terminated name at a checked offset. The observed RVA differences are +3000 for 2,004 names, +2DC0 for eleven and +2F90 for one. The later instructions, signatures and slot order remain unverified. These native indices cannot be used as [script callback indices](GALAXY_CALLBACK_RANK_98858.md). No synchronization value is inferred.

```text
python -B galaxy_native_signatures_98858.py PE98348 TEXT98348 PE98858 GALAXY_MEMBERS INDEX98858 ADAPTED_MAP
python -B -m unittest test_galaxy_native_signatures_98858
```
