# Additional TEN point updates on 98858

The original omitted the command sequence on all 388 newly reconstructed point updates. An independent walk through each player's recorded commands recovered 269 first updates on the issuing loop and 119 later updates. In both cases the destination point comes from TEN. The sequence comes from the eligible, earlier point order for that player, already present in the 20,843-input projection.

The tests cover 14 recordings from 98785 and two disjoint groups of seven and ten recordings from 98858. Each loop count includes the player's command, reset, departure, join and selection events covered by the scanner. All three groups reproduced the numeric sequence and physical enclosing bytes for the two patterns below. The counts for separate patterns can overlap across analyses.

| Pattern | 98785 | 98858 first seven | 98858 remaining ten |
|---|---:|---:|---:|
| Issue and first changed point are the only two relevant records in the issuing loop | 7,600 | 3,128 | 3,886 |
| Later update after that pair, up to the first interruption or loop with multiple records | 5,584 | 2,031 | 3,823 |

Three broader patterns had one or more physical counterexamples in build 98785. The search also confirmed seven historical delayed updates with clean consecutive issue boundaries, all previously reconstructed. Applying the admitted rules found 89 exact overlaps with the existing stream. The additional 388 rows encode to 6,314 bytes. [Measurements and rejected patterns](../observations/interval-controls-98858.json)

```sh
python interval_controls_98858.py ORIGINAL BASELINE_20843 MOD_WORD_98785_RECEIPT OUTPUT CONTROL_REPLAYS...
python audit_interval_inputs_98858.py ORIGINAL BASELINE_20843 OUTPUT
```
