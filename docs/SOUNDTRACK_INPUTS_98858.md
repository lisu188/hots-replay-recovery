# Dragon Shire intro acknowledgements on build 98858

All 46 event-64 reports from TEN use soundtrack link 96. Five authentic build-98858 Dragon Shire recordings identify its current value as **194**. The previously measured build-98348 recording cohort used 195 for the same intro. The new detached stream retains each original reporting user and loop. It spans loops 887–1130 and occupies 324 bytes, SHA-256 `3aa4e545385e14b8facc11d204ddb731bb653a7a50a935b485abeaabeb9a9d6c`. When the file contains only this event group, its first delta starts at loop zero and later deltas refer to the preceding included event.

The original Dragon Shire package, the stock map named by both the current lobby and recording, and the independent-well candidate each assign `MX_Dragonshire_Intro` to soundtrack slot zero. The candidate contains no local Soundtrack or GameUI catalog record. On the authenticated 98858 root, HeroesLib invokes the map-intro routine. SoundLib reads slot zero, plays the track to all players and waits for it. The catalog binds the named music cue to a non-continuous soundtrack. These observations support carrying the stock map's link for this role on the candidate. A runtime export of the complete custom map's soundtrack table remains unavailable.

Counting first appearances in the three checked catalogs gives the Dragon intro a relative index of 165, one below its 98348 value. The seventeen recordings supplied 820 physical acknowledgements. All 280 Dragon Shire frames used 194. The other 540 covered six different intros. Five of those maps have physical recordings in both builds: Battlefield of Eternity, Tomb of the Spider Queen, Infernal Shrines, Towers of Doom and Volskaya Foundry. Their own observed IDs stayed constant. Applying their zero change to Dragon would predict 195, contradicting all five current Dragon recordings.

Eight original players reported four completions apiece. The other two reported six and eight. The earlier codec study's 322 bytes use deltas from preceding events in the full original stream. This standalone stream uses the detached event sequence. The independent audit checks all 46 original physical frames and the source ordinals, matches both target encoders, and checks for overlap with the 21,338-input checkpoint and the new 321 Greymane orders. Timing is inherited from the original clients. Actual target audio-completion times, target synchronization and playback remain unverified.

## Reproduce

Use the seventeen native control recordings from the Quick Match lookup and the depot holding their map packages. The existing read-only CASC extractor supplies the five catalog and script files. Use fresh private destinations.

```text
read_casc_98785.ps1 -TargetBuild 98858 -Installed HOTS_DIR -CascLib DLL -PathsJson soundtrack-paths-98858.json -OutputDirectory CATALOGS
python soundtrack_inputs_98858.py TEN_ORIGINAL MAP_DEPOT WELL_MAP CATALOGS observations/soundtrack-done.json FRESH_OUTPUT CONTROL_1 ... CONTROL_17 --report soundtrack-inputs-98858.json
python audit_soundtrack_inputs_98858.py TEN_ORIGINAL FRESH_OUTPUT PRIOR_21338_ORDINALS GREYMANE_321_ORDINALS --report soundtrack-inputs-audit-98858.json
```
