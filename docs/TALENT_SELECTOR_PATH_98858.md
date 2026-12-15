# A second calculation of TEN's 98858 talent indices

The [path verifier](../check_talent_selector_path_98858.py) erases all 70 historical indices. It recovers them from the following-loop purchase names, player setup, hero spawns and the original trees. Encoding the reconstructed 41810 input member must restore every byte. The verifier then applies the existing explicit aliases and checks the [resolved well-map trees](../research/casc-98858/TALENT_INPUTS_98858.md) against the original map bytes, current XML and the map reader's pinned result.

For each owner, look up the translated name in the flat array. Require exactly one match, a definition and an unchanged tier. Apply the [98348 first-store model](TALENT_SELECTOR_GATE_98858.md) to that array with the last historical level recorded by the input tick. Immediately trying the same write again must fail. Stop following an owner at the first missing entry or mismatched tier. One different tier and six missing or ambiguous names or definitions leave 22 later choices behind gaps. The remaining 41 purchases all pass the modeled gate.

The model assumes that the initial player checks succeed, the seven ordinary tier bits are enabled, identifiers resolve uniquely and no additional restriction applies. It uses historical experience as an input. Reconstructing experience in a 98858 simulation and proving that the callback executes remain open.

## Comparison

After selection, use the baseline report to identify its 28 ordinals. The other 13 consist of three tier-two selections in column four and ten later choices on those same three players. The first three have selector 6 at source ordinals 14,242, 14,854 and 14,911. No existing target-build control exercises this cell. The [72-file test](TALENT_INVERSE_98858.md) checks the award-to-index direction on stock trees.

Both independent game writers, both readers and the named tracker encoder reproduce the expected branch streams. The [receipt](../observations/talent-selector-path-98858.json) pins the streams, sparse awards and index ledgers. The 28-input branch occupies 213 input bytes. The 41-input branch occupies 309. The two projections share map parsing and known name translations. Their agreement tests the selector calculation only. The extended branch remains conditional and adds no event to the 26,861-input checkpoint.

Use the output directories from the two earlier map calculations. The command prints an aggregate report.

```text
python check_talent_selector_path_98858.py TEN ROSTER41810 WELLS observations/ten-catalog-inputs-98785.json SELECTED98858 TREE_REPORT INPUTS28 INPUTS41 TALENT_INPUTS_JSON
python -m unittest test_check_talent_selector_path_98858
```
