# What the gate query can and cannot tell us

The normal Dragon Shire script enumerates a group in its stored order. The adapted WELLS map issues the same two queries but chooses each removal by Y then X. This difference changes how the [one-pass result](ACTIVE_ORDER_98858.md) applies to TEN. **The sorted 54 removals alone cannot fix any one first reused slot.** In particular, the four leading candidates and minimum changes in the [stock-order experiment](BLOCKER_REUSE_TURN_98858.md) require the extra assumption that death rank carries active visitation order. The adapted handler discards that information.

[Native and script verification](../unit_group_visit_98858.py) · [Measured results](../observations/unit-group-visit-98858.json) · [Initialization](ACTIVE_SEED_98858.md)

## Reading the group

Static 98348 IDA ranges, the Galaxy registration stream, the native VM jump table and the previous unit-retirement checks all use the pinned files. The checker verifies each PE and reference text by total length and SHA-256 first. Addresses below are hexadecimal RVAs in the old reference.

* The five integer registration sequences pass 16 for any player, 0 for count-all and 21, 34 and 36 for missile, dead and hidden. AEEA40 passes the integer to 200F380 which stores it at +28h. The identical literal strings can also be found on 98858.
* UnitGroup has VM index 1799. The dispatch at 2007E2E calls 20C69E0. It obtains a group and calls 20C59C0 at 20C6A77. The null-region branch at 20C5A4F goes to 20C5C66 after successful type resolution. The head helper 992F50 reads the same 2F3D470 as the reorder and retirement passes. A zero limit removes the count cutoff and owner 16 bypasses the single-player comparison. The type and filter gates precede the append. The successor comes from +14h at 20C5D61 after that work. A non-null region takes a different path.
* With a real destination, 20C5420 takes the packed tag from unit+10h, grows the array if needed and writes it at index new-count minus one via group+28h. For a valid object, UnitGroupCount (1818) with mode zero reads the count at +18h. UnitGroupUnit (1819) uses position minus one. UnitGroupUnitFromEnd (1820) subtracts the positive position from the count. The latter returns null outside the valid interval.
* In GameLib lines 16360–16373, each group starts at its count and counts down. Thus the first read is element zero. UnitRemove resolves through index 1459. The model requires stable traversal, successful filter results for the indicated units and no disruptive changes to each group while consuming it. The tests do not reconstruct the complete unit filter, movement or possible callbacks between queries.

On WELLS, the timer binding at map lines 883–885 and call at line 950 lead to the historical handler. Its lines 863–866 pass the two groups to the helper at lines 22–55. Each step takes the smallest Y then X and removes the chosen member. The 30 ordinary and 24 diagonal coordinates are integral and unique within type. The predicted sequence matches all 54 historical deaths on TEN using the authored coordinates. The script check also covers the normal and optional library files of the [startup study](GALAXY_SCRIPT_LOAD_98858.md). It found no GameSetSeed token. The only GameSetSeedLocked mentions are the two branches of the cinematic helper. The check does not establish which functions were executed.

## Construction and limits

For fixed branch decisions by position, one pass is a permutation. Reverse the chosen prefix of the proposed output, then interleave those entries with the retained suffix in the positions indicated by the decisions. This gives one possible input order. The ordinary pool reproduces the proposed output after a single retirement batch. The sorted map gives exactly the same recorded deaths for each such input.

The checker puts each of the 54 blockers first under three synthetic schedules. All 162 examples pass the same death-order test. Three reproduce the entire sequence of 48 observed generation-two occupants with six unobserved slots left at the end. None of those three reproduces TEN's deaths through the unmodified script. An exhaustive small case checks all 120 input orders and all 32 five-position schedules. The schedules illustrate non-uniqueness. No simulation state, unobserved lifetime or active order was selected for the replay.

The current PE supplies name data and layout matches only. The actual pre-removal active list, stream consumption and retirement schedule are still needed. This result leaves the tracker through loop 690, original synchronization data and current partial projection intact. No client or playback test was run.

```text
python unit_group_visit_98858.py PE98348 TEXT98348 PE98858 MEMBERS INDEX WELLS XML_ROOT TEN FRESH_JSON
python -m unittest test_unit_group_visit_98858
```

Use the same pinned members and XML subset as the script startup study. The JSON contains aggregate evidence and no private paths.
