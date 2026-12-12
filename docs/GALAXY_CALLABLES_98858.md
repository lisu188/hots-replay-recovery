# Callable names in the adapted Galaxy sources

[The inventory](../galaxy_callables_98858.py) expands the adapted map at each
`include "TriggerLibs/..."` statement, using the first visit to each file.
It records 167 directives, 22 first visits and 145 repeat visits. File identity
comes from the [pinned source loader](../sound_live_globals_98858.py). The map
and dependency tree supply 4,605 distinct definitions. Every one of the 2,043
prototypes precedes a definition with the same result and parameter list.
The one-line definition of `OneIn` in `natives.galaxy` is included.

None of these sources explicitly declares a native function. There are
30,790 call expressions naming 866 identifiers without a declaration in the
tree. They remain external to this inventory. Their native bindings and
indices require independent evidence.

## Callbacks and wrappers

All 1,303 literal `TriggerCreate` calls have unique names and a single
matching definition with signature `bool (bool testConds, bool runActions)`.
This includes every one of the 1,202 [direct registrations](GALAXY_CONSTANT_SLOTS_98858.md).
Five direct callback names differ from the destination with `_Func` appended.
The inventory uses the string in the actual assignment. It retains all 90
additional callbacks named with the generated `auto_` prefix and 11 other
callback definitions without claiming their creation runs at startup.

There are 1,302 functions containing these creation calls. Two of those
owners are themselves callbacks. In the [aggregate](../observations/galaxy-callables-98858.json)
the callback role takes priority, leaving 1,300 other creation owners. Each
individual creation record retains its actual owner.

## Ordering limits

Comparing the same names at successive source positions gives two distinct
results. First declaration order differs from definition order at 4,208 of
4,605 positions. Among direct callbacks, registration order differs from
definition order at 1,105 of 1,202 positions. The receipt includes separate
ordered hashes for all four lists. Neither comparison determines code
generation, native keys, VM indices or synchronization.

Run `python galaxy_callables_98858.py MEMBERS CATALOG ADAPTED_MAP` and
`python -m unittest test_galaxy_callables_98858`. The scanner accepts the
declaration forms and straight-line literal callback assignments present in
these pinned sources. It rejects unresolved includes, indirect creations,
overloaded definitions, malformed scopes and mismatched prototypes.

```python
from galaxy_callables_98858 import inventory
from sound_live_globals_98858 import load_sources

data = inventory(*load_sources(root, index, wells))
source_definitions = data.definitions
direct_callback_definitions = data.callback_definitions
```

Each declaration includes its exact name, result, parameter text, source file,
one-based line, kind and role. `data.declarations` preserves prototypes and
definitions in expanded source order. `data.callback_definitions` follows
direct registration order. `data.creations` includes the destination and
enclosing function for all literal creation sites.
