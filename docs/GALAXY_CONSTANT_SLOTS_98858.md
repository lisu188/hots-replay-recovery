# Which startup objects share the sound registry?

Run `python galaxy_constant_slots_98858.py PE98348 TEXT98348 PE98858 MEMBERS CATALOG ADAPTED_MAP TEN`. The [receipt](../observations/galaxy-constant-slots-98858.json) pins the first historical sound report, 18 reference windows covering 128,187 bytes, and the ordered results. The [caller audit](GALAXY_CONSTANTS_98858.md) checks every instruction in the registration function independently. All instruction RVAs below refer to the separately pinned 98348 text capture. The 98858 data block matches across 203,155 bytes at a displacement of +0x3000. The eleven unwind matches are candidates only. We have no equivalent 98858 instruction proof.

## Constant values

At `830F9C` the callback argument is `AEEAA0`. The jump to `1FF3300` installs it at `3B8C910`. The setup path checks that cell at `1FF25CC` and conditionally calls it at `1FF25D8` before compilation at `2016610`. The callback registers 3,258 integers and 2,396 nonempty strings. The first call at `AEEB03` passes `c_animNameDefault` and `Default` with extra stack writes. The other 2,395 follow a shorter pattern.

Each string call to `AEE9E0` passes its value to `200F460`, then `1FF6B50`. A null or empty value gets reserved word 1. For a nonempty argument, `1FF73C0` obtains a cached box or creates one with vtable `26B4FA0`. Its +32 entry points to `AE8110`, returning class 17. Both paths use `1FF7240` at `1FF740D` before interning the payload. This is the allocator used by class 15 sounds. Merging equal contents would count 2,187 objects and lose 209 registrations.

The table at `4020980` has 16-byte entries. The initialization at `229E79` and `229E8B` sets its alias at `4020970`. On success, `200F492` increments the reference count at offset 4 of the entry indexed by the low 16 bits. The store at `200F4E7` preserves the full handle in the descriptor's cell at `3D0C920` plus its offset.

## Trigger identifiers

VM entry 1414 (`TriggerCreate`) dispatches via `20048D2`, `20DC850`, `AC11A0` and `ABFCD0`. It uses a separate pool of up to 4,096 entries with an index shifted by 20 and a low 20-bit component. The routine returns the word from the object at `20DC8D5`. It also reads an existing class 17 argument through `1FF6BE0`. Do not charge a shared sound slot for the trigger identifier itself.

Expanding direct trigger assignments on the adapted map yields 1,202 unique destinations. The countdown registration is 88th in this list. Its list position cannot establish a handle. Script literals, indirect side effects and object lifetimes require separate evidence.

## Conditional bound

Assume a fresh ordinary registry, successful calls, retention of all constant references alongside [1,818 non-audio globals](LIVE_GLOBALS_98858.md), and continuity of the 98348 behavior in 98858. Exclude the 288 conditional links. Then at least **4,214** slots have been simultaneously occupied. Starting at slot 2, the next never-used index is at least 4,216. A generation-one sound in that earlier range after a full generation wrap would require at least 65,537 allocations of its slot plus 4,213 others, or 69,750 allocations through the sound. This bound excludes restoration and says nothing about the actual free list.

`apply_strings` advances a supplied model. `projected_state` isolates only the counted contributions. Neither fixes the startup history. TEN's original word `0x003A0C7B` at ordinal 33, loop 68 remains historical. See [sound bindings](SOUND_BINDINGS_98858.md) and [first sound bits](FIRST_SOUND_BITS_98858.md). No sound input or synchronization value was added.
