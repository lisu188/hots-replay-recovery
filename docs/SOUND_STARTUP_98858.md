# First-announcement creation time and registry activity

The original TEN match and all seven stock Dragon Shire recordings on 98858 contain a report for each of the eleven distinct opening sound objects by loop 68. One current recording already covers all eleven by loop 67. Each word must have been supplied to a reporting client by the time of its earliest recorded report. The six current recordings with no occupied observer slot still have the shared sound. The remaining current recording has one spectator. The logical observer player in Galaxy exists independently of those occupied lobby slots.

## What plays on the candidate

All ten projected player slots select `NoAnnouncerPack`. This entry has no voice override. The current loader returns before setting its player-assigned flag if the voice field is empty. The attackable-wells map sets `LadyofThorns` as the default after ordinary initialization. The catalog template sets the pack hero to `AI`. All original human slots have named heroes other than AI. On the regular countdown path, the hero comparison therefore selects `HeroSelect`. Its sole configured variant is `LadyofThorns_HeroSelect00`.

The same regular selection applies to logical player 0 if its hero record is unassigned and no other override has run. The ordinary hero initializer rejects slot 0. The pack-selection loop starts at 1. In the 98348 native reference `PlayerGroupAll` (VM 1130) creates a group and ORs the mask `0xffff` at object offset 16, including bit 0. On this path the map sets the default for player 0 and the countdown can play the same cue in eleven singleton groups. The replay's 32-bit notification carries the instance word alone. Attributing the shared word to this particular script remains conditional. [Opening announcer evidence](DRAGON_OPENING_ANNOUNCER.md)

Five of the seven current recordings have multiple human roles using the Dragon default. All 13 within-recording pairs have different numerical sound handles despite the common catalog choice. Across the seven recordings, sixteen human recipients have the default pack. Their first own reports follow the earliest peer reports of the same handle by 33–50 loops. The current enUS audio has 124,641 samples at 44,100 Hz, or 45.22 game loops. Subtracting even 46 loops from the first own report puts creation **after** a peer has already reported that same object for 15 of the 16 recipients. The other recipient's 33-loop gap does not establish a creation time either. The test rejects that arithmetic rule without assuming a network delay, the client locale or the round trip of a new TEN recording.

## Which allocations precede the opening

The custom map initializes HeroesLib. Its initialization chain invokes the variable initializers for nine authenticated 98858 libraries. Counting direct constructor calls inside constant-bound loops gives 305 empty player groups, 713 empty unit groups and 713 timers. The verifier checks the individual loop bounds from the current headers and rejects any unresolved branch around a counted call. The normal data trigger creates sixteen player-group singletons for indices 0 through 15. The custom map's default announcer assignment creates one more group using `PlayerGroupAll()`.

Together these identify **1,748 earlier constructor calls** from TEN's candidate and its actual target dependencies. In the pinned 98348 static implementation all five native constructors use the same allocator at RVA `0x1ff7240` as the temporary soundlink and the sound. If those semantics hold in 98858 and ordinary initialization and playback succeed, at least 1,750 successful allocations occurred through the first sound in that scenario. Many other constructors are outside the count. Allocation and subsequent retirement can reuse a slot. The count supplies neither a minimum numerical first-sound slot nor its generation. Direct 98858 instruction semantics for these native constructors are unverified. [Prior allocator evidence](FIRST_SOUND_BITS_98858.md)

## Reproduce

Use the 98858 CASC inventory and the nine HeroesData Galaxy libraries and headers from the spatial-flags extraction. The setup ledger comes from the 39-choice loadout projection. Supply the seven native replays named by SHA-256 in the receipt. The current enUS asset can be obtained from the installed CASC root with the pinned reader and the supplied asset path. The Python verifier reads the candidate map and original replay independently. The receipt contains public aggregate counts, archive hashes and recorded common words. [Verifier](../sound_startup_98858.py) [Measurements](../observations/sound-startup-98858.json)

```text
read_casc_98785.ps1 -TargetBuild 98858 -Installed INSTALL -CascLib DLL -PathsJson sound-asset-paths-98858.json -OutputDirectory FRESH_PRIVATE_OUTPUT
python sound_startup_98858.py PE_98348 VERIFIED_TEXT_98348 HEROESDATA_TRIGGERLIBS CURRENT_CATALOG_TSV WELLS_MAP XML_ZIP LOADOUT_CHOICES ENUS_OGG TEN_ORIGINAL SEVEN_CURRENT_DRAGON_REPLAYS...
```
