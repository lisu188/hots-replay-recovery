# TEN data and the independent-well map on build 98858

The local 2.57.1.98858 content store supplied 33 decoded members totalling 5,851,093 bytes. The local reader verified the root, size and CASC content key. All fifteen roster and shared catalog files from the 98785 TEN receipt match the new extraction by length and SHA-256.

| Scope | 98785 to 98858 |
|---|---|
| All named content | 1,208,951 identical by content key and size, 22 changed, 133 added, 1 removed |
| All Galaxy scripts | 215 of 215 identical by content key and size |
| Dragon Shire module | 29 of 29 paths identical by content key and size |
| All GameData XML | 5,510 of 5,518 paths identical by content key and size |

Scopes overlap. The eight changed GameData paths belong to Kerrigan, Tinker, Medivh, a Mephisto skin, three Xal'atath catalogs and Zarya. The receipt contains both content keys and sizes. These comparisons cover named CASC content. Native catalog numbering, executable behavior and match synchronization require independent evidence.

With the current core, shared and map unit catalogs, behavior catalog, Deadman's Stand alternate and GameLib, the verifier generated the two well patches from the pinned parent map. The modified UnitData and MapScript match the physical independent-well candidate byte for byte. The checked stock wells have 550 and 700 life. The map uses the authored removal of the invulnerability flag and two immunity behaviors and omits the startup registration for town-hall-triggered well destruction. Full-match playback remains unverified.

## Reproduce locally

1. Retain the decoded 98785 root and the scoped catalog inventory from the earlier CASC comparison.
2. With the verified CascLib binary and installed 98858 storage, run `read_casc_98785.ps1 -TargetBuild 98858 -Installed <HotS-directory> -CascLib <dll> -PathsJson evidence-paths-98858.json -OutputDirectory <new-extraction> -CatalogInventory -SaveDecodedRoot`. The resulting directory supplies both the new root and the selected files.
3. Use `inventory_mndx.ps1 -DecodedRoot <old-root> -CompareTo <new-root> -CascLib <dll> -OutputTsv <fresh-delta>` to enumerate both roots. Preserve the emitted counts and the private TSV.
4. With the repository and its Python dependencies on `PYTHONPATH`, run `python -B verify_casc_lift_98858.py <old-root-directory> <new-extraction> <fresh-delta> <new-extraction> <ten-catalog-inputs-98785.json> <attackable-wells-map-98785.json> <ConcentratedBlast-parent.s2ma> <AttackableWells-candidate.s2ma>`. Compare the output JSON with `casc-lift-98858.json`. Both 98785 reference receipts are in the repository's `observations` directory. Binary inputs are kept locally.
