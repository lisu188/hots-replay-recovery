# Trigger startup order and synchronization slot 46

A clean 98348 loader first generates an include for the native declarations. Under the [adapted Dragon closure](GALAXY_PARSER_98858.md) its first two nonempty buffers are natives and AI. With verbatim inputs and an initial checksum of zero they leave ScriptChecksum at `ada02e07`. Starting with the map changes the full slot 46 result. No branch is selected for TEN.

## Recovered path

All addresses are hexadecimal RVAs. The [verifier](../galaxy_script_load_98858.py) authenticates the two entire original PEs and the separate 98348 instruction capture. It compares 18,855 bytes in 35 IDA ranges, the relevant names, file extension, CRC table and both player jump tables. The current PE supplies data and 29 unique unwind-neighborhood candidates. Neither the startup initializer nor world caller has a unique 98858 match in this test. All instruction semantics come from the older reference.

1. The initializer at 1938B0 supplies MapScript.galaxy to 35D39E0. The path 986DBD → AC0B40 → 6AB210 checks the root before constructing a wrapper. At 6AB379 the first 31 bytes are the natives directive including CRLF. A catalog loop follows, then a loop over 16 player slots and finally the map directive at 6AB81A. At 6AB879–6AB887 the assembled buffer and extent enter the initial parser input. 1FF24D0 → 1FF24F0 clears the include cache at 1FF2516 and starts the scanner. This root buffer goes straight to the parser. Only the files subsequently accepted via 1FF2D60 contribute the per-file CRC updates on this path.
2. The helper 2A0350 finds the extension in the final component and replaces that span. A supplied .galaxy suffix therefore stays single. The names of accepted files enter the cache before parsing their contents. At 1FF31C4 the size chooses a 0x96000-byte scratch area or a separate allocation. Three files require the larger branch. On full successful reads 1FF3226 writes the pointer and 1FF322F the requested size. The [per-file CRC](SCRIPT_SYNC_WORDS.md) consumes that buffer before the scanner. A loader override, partial read or preprocessing below the file interface would require separate evidence.
3. The CGame descriptor at 2B9F3F0 and registration at 33E8AB lead to the AI and TriggerLibs fields at 3401AA and 340275. Adding the 0x90-byte base adjustment at 3298D9 yields 27E0 and 2B98. Both count/pointer pairs also occur in the destructor. The trigger loop steps by 0x30 bytes as registered for STriggerLib. When no filename is specified it tries Lib plus the ID and extension. At 6AB5D9 an unavailable file skips the directive.
4. The player loop at 6AB730 tests byte +1D against 2 and checks the AI index before including its file. PlayerType registration 232EB7 selects case 406, thunk 20C46A0 and lookup 9D4E90. Normalizing five global load displacements, the image base, switch and 16 calls establishes equality to the 9D5080 lookup used by the loader. The separate constant registrations at AFB05C and AFB089 set User to 1 and Computer to 2. A lobby control value of 2 alone does not establish this condition.

## Evidence and branches

Each of TEN's ten explicit player setups pairs tracker type 1 with a lobby user and control 2. The corresponding 170 users across 17 build-98858 recordings and 20 users in two earlier Quick Matches give the same join. The six unused slots have lobby control 1 in TEN and the earlier Quick Matches and 0 in the modern tournaments. These observations leave the native type at load time open. [Queue comparison](QM_LOBBY_98858.md)

The CASC read checked 39 GameData.xml files totaling 43,899 bytes against the current content keys. The shared HeroesData declaration HHUP has no matching Galaxy member in the scoped inventory. A separate file under GennData declares HGEN, whose only named script is under the Genji mod. TEN has no Genji. File location alone cannot establish mount or catalog membership. Core's Comp entry names Computer.galaxy, a **two-byte CRLF** file. The adapted map lists one script and 17 XML files without a CGame or TriggerLibs declaration.

The [results](../observations/galaxy-script-load-98858.json) assume a fresh cache, the ordinary closure, no other optional libraries, full successful reads and a cleared seed. The two optional inputs are varied independently. The final column tests the effect of normalizing line endings before hashing.

| HGEN | Computer | Accepted | Map position, zero based | File bytes | Slot 46 verbatim | Slot 46 with LF |
|---|---|---:|---:|---:|---|---|
| absent | absent | 23 | 2 | 6,012,468 | 10d4169f | 1b10d227 |
| absent | present | 24 | 3 | 6,012,470 | 988191f8 | 791b2db3 |
| present | absent | 25 | 24 | 6,047,446 | 23b373c2 | 0af0cf40 |
| present | present | 26 | 25 | 6,047,448 | 2bbe40da | 2abe80fc |

The parser and an independent line walk agree on all directives, including cache hits. HGEN adds 40 definitions and seven prototypes. Filtering out its sources recovers the full 6,648-entry prior trace. A map-first walk over the ordinary files gives 6dd85d1e. All four branches differ from it. No marker in TEN discloses a vector. Even a verified slot on a clean full build would leave the [history choice](SYNC_HISTORY_98858.md), remaining world state, dispatch and fold unresolved. No synchronization checksum or command was promoted.

## Reproduction

Use the same pinned scripts, index and attackable-wells map as the parser. Include the two Genji files and the Computer file under their indexed paths. Extract the 39 paths from `catalog_paths(index)` under a separate XML root. Use the two earlier public recordings and 17 tournament files from the queue comparison.

```text
python galaxy_script_load_98858.py PE98348 TEXT98348 PE98858 MEMBERS INDEX WELLS XML_ROOT TEN GARDEN_75589 HANAMURA_95301 CURRENT_17_FILES
python -m unittest test_galaxy_script_load_98858 test_galaxy_parser_98858
```
