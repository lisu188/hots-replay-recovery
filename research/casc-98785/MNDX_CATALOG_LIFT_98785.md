# Dragon Shire assets across builds 98348 and 98785

The complete 98348 and 98785 MNDX indexes agree on the CASC content key and declared length of all 29 named files within `mods/heroesmapmods/battlegroundmapmods/dragonshire.stormmod/`. Independently extracted copies of DocumentHeader, DocumentInfo and ComponentList.StormComponents also agree byte for byte. These observations establish continuity of the installed Dragon Shire module. The TEN replay's published map handle and target command execution require their own evidence.

| Complete named index | Paths |
|---|---:|
| Old build | 1,208,637 |
| New build | 1,208,974 |
| Equal content key and declared length | 1,208,472 |
| Changed | 149 |
| Added | 353 |
| Removed | 16 |

Both roots enumerate 1,556 package IDs. The gameplay-focused inventory includes every `.galaxy` file, every `.xml` file beneath a `/gamedata/` directory, and every member of the named Dragon Shire module. It contains 5,747 old and 5,753 new paths. Of those, 5,698 agree on content key and length, 49 changed, and six were added. Four Galaxy paths changed globally, comprising UILib, a Cho'gall script, and two Xal'atath scripts. The two added `.s2ma` archives have enUS document names **Trial Grounds** and **Trial Grounds (Mod)**. For each, the SHA-256 of the entire extracted archive matches its depot filename. The other two differing `.s2ma` paths are removals.

Twenty-one of the 22 physically compared Dragon Shire trigger-library files agree byte for byte. The full 5,914,188-byte historical selection and 5,914,201-byte current selection differ in one token. At UILib line 7409, `libUIUI_gf_PartyFrameAllyPing` now tests `c_behaviorCategorySpecialDeathState` where 98348 tested `c_behaviorCategorySlow`. This is the allied party-frame ping path. The observation establishes the source edit. Its effect on TEN inputs and downstream native simulation remains unverified.

## Reproduction on Windows

The two root content keys are `c3b3c8bc82e3a5a62e550fdde9a40c28` for 98348 and `3df8639047d04a9cdb8b3afdae20a3d8` for 98785. Use Windows PowerShell 7.6.9 with .NET 10, Python with the recovery repository modules on its import path, and the `lib/net10.0/CascLib.dll` member from Heroes.XmlData 1.1.1. The scripts check the DLL's SHA-256. Select a fresh private destination for each extractor run. Windows CRLF is part of the frozen TSV digests.

The examples assume the scripts and path lists are accessible from the current directory and that `$private` is an existing private output directory. Set `$installed` to the 98785 installation, `$dll` to the verified CascLib DLL, and `$oldConfig` to the archived 98348 build-configuration file named `a64c9b7ebf1c6a811ffefad97865ed80`. Set `$oldLibraries` to the private 98348 directory containing the original 22 copies and member.json and `$oldDragon` to the private 98348 directory containing the original three components and local-casc-dragon-metadata.json.

```powershell
python -B acquire_old_mndx.py $oldConfig "$private/old-root"
pwsh -NoProfile -File ./read_casc_98785.ps1 -PathsJson ./dragon-paths.json -Installed $installed -CascLib $dll -OutputDirectory "$private/new-root" -SaveDecodedRoot
pwsh -NoProfile -File ./read_casc_98785.ps1 -PathsJson ./trigger-paths.json -Installed $installed -CascLib $dll -OutputDirectory "$private/new-libraries"
pwsh -NoProfile -File ./read_casc_98785.ps1 -PathsJson ./depot-paths.json -Installed $installed -CascLib $dll -OutputDirectory "$private/new-depots"
pwsh -NoProfile -File ./inventory_mndx.ps1 -DecodedRoot "$private/old-root/root.private.mndx" -CascLib $dll -OutputTsv "$private/old.tsv"
pwsh -NoProfile -File ./inventory_mndx.ps1 -DecodedRoot "$private/new-root/root.private.mndx" -CascLib $dll -OutputTsv "$private/new.tsv"
pwsh -NoProfile -File ./inventory_mndx.ps1 -DecodedRoot "$private/old-root/root.private.mndx" -CompareTo "$private/new-root/root.private.mndx" -CascLib $dll -OutputTsv "$private/changes.tsv" > "$private/counts.json"
python -B verify_mndx_delta_98785.py "$private/old.tsv" "$private/new.tsv" "$private/changes.tsv" "$private/counts.json" "$private/new-depots"
python -B verify_trigger_lift_98785.py $oldLibraries "$private/new-libraries" $oldDragon "$private/new-root"
```

Only the old-root acquisition needs network access. It obtained 92,532,104 encoded bytes for the old encoding table and 23,800,578 for the old root from Blizzard's CDN. Each file and decoded content key was checked. The current reader verified the live build, root, and selected members using local storage and recorded zero HTTP attempts. CascLib's final Clear call reported a NullReferenceException in this partial-tree mode after extraction. Each reader ran in its own short-lived PowerShell process. The work used standalone file parsers.
