"""Form a separate, conditional lobby from measured table defaults. Never promote it to a TEN selection."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from attribute_choices_98858 import HEADER, RECORD, inspect, read_member_records, resolve_slots
from battlelobby_attribute_layer import decode_layer, encode_layer
from literal_inputs_98785 import SOURCE, check, digest, pinned
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import ROOT
from opening_birth_wire import target_protocol
from public_qm_fixtures import CASES
from quick_match_loop_zero import BRAXIS
from reference_cohort_98858 import PINS, recordings

PARENT = (4188447, "9e29ea78a61bd4bc97c716fcf74116fb244610eeaec63aff81a8e3dec76b285a")
QUICK = {CASES[0][1]: (75589, 2268776), CASES[1][1]: (95301, 1130873), BRAXIS: (98285, 980725)}
READY, ROLES, EXPANDED = set(range(4036, 4043)), set(range(4047, 4053)), {4053}
TARGETS = READY | ROLES | EXPANDED
VOICE = (999, 4034, 1)
CANDIDATE = "lobby-581.conditional.bin"
ADDED = "declared-choices.conditional.bin"
VALUES = "layout-values.conditional.bin"
MASK = "layout-mask.conditional.bin"


def code(text):
    return int.from_bytes(text.encode("ascii"), "big")


def declared(rows, tables, selections, defaults, quick):
    data = {(n, i, s): v for n, i, s, v in rows}
    check(len(data) == len(rows) and data[999, 3009, 16] == code("Amm" if quick else "Priv"),
          "Different matchmaking context")
    scopes = resolve_slots(rows, tables, selections)
    check(set(scopes) == set(range(1, 11)), "Expected ten unique human scopes")
    result = {}
    for i in sorted(TARGETS):
        table = tables[999, i]
        values = defaults[999, i]
        allowed = ("met", "umet") if i in READY else ("yes", "no") if i in ROLES else (
            "", "Tank", "Heal", "RAsn", "Brus", "Supp", "MAsn")
        check(tuple(table) == tuple(map(code, allowed)) and values == {table[0]},
              "Different declaration, order or default")
        role, selected, indices = selections[999, i]
        check(role == 1, "Different scope kind")
        for slot, pos in scopes.items():
            key = 999, i, slot
            check(indices[pos][0] == 0 and data[key] == selected[pos] == table[0],
                  "An actual selection differs from the declared default")
            result[key] = table[0]
    return result, scopes


def older(index):
    files = json.loads(index.read_bytes())
    check(files.keys() == QUICK.keys(), "Historical Quick Match set differs")
    for key, (build, size) in QUICK.items():
        path = Path(files[key])
        pinned(path, size, key)
        p = target_protocol()
        with closing(MPQArchive(path)) as arc:
            h = p.decode_replay_header(arc.header["user_data_header"]["content"])
            check((h["m_version"]["m_build"], h["m_version"]["m_baseBuild"], h["m_dataBuildNum"]) == (build,)*3,
                  "Different historical build")
            _, rows = read_member_records(read_member(arc, "replay.attributes.events"), p)
            raw = read_member(arc, "replay.server.battlelobby")
        layer = decode_layer(raw, "observed-11")
        check(encode_layer(layer, "observed-11") == raw, "Quick Match lobby round trip")
        tables = {(a.namespace, a.identifier): a.values for a in layer.attributes}
        defaults = {(a.namespace, a.identifier): {a.values[i] for i, _ in a.default_choice.values}
                    for a in layer.attributes}
        picks = {(e.namespace, e.identifier):
                 (e.choice.tag, [tables[e.namespace, e.identifier][i] for i, _ in e.choice.values], e.choice.values)
                 for e in layer.selections}
        yield build, declared(rows, tables, picks, defaults, True)[0]


def verify_source(source):
    meta, rows, tables, _, players, _, _ = inspect(source, SOURCE, 41810)
    data = {(n, i, s): v for n, i, s, v in rows}
    check(meta["records"] == 428 and len(players) == 10 and data[999, 3009, 16] == code("Amm") and
          data[999, 4002, 1] == code("Faer") and data[999, 4003, 1] == code("Rand") and
          all(data[999, 4002, s] not in (0, code("Rand")) for s in players), "Source roster changed")
    check(all((999, i) not in tables for i in TARGETS | {4034}), "Historical definition already exists")


def evidence(index, old_index, observations):
    result, order = None, None
    samples, stats = Counter(), Counter()
    for group, key, path in recordings(index, observations):
        m, rows, tables, picks, _, _, defaults = inspect(path, key, 98858)
        choices, scopes = declared(rows, tables, picks, defaults, False)
        ids = [row[:3] for row in rows]
        check(m["header"] == [0, 999] and len(ids) == 582, "Current lobby dimensions")
        if result is None:
            result, order = choices, ids
        check(result == choices and order == ids, "Different lobby layout")
        samples[group] += 1
        stats["nonidentity_server_slots"] += not m["identity_scope_map"]
        with closing(MPQArchive(path)) as arc:
            setup = target_protocol().decode_replay_initdata(read_member(arc, "replay.initData"))
        slots = setup["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        physical = {r[:3]: r[3] for r in rows}
        for s in scopes:
            # Attribute scopes identify initData slots directly. BattleLobby indices can differ.
            seat = slots[s-1]
            rand = physical[999, 4003, s] == code("Rand")
            check(rand == (seat["m_skin"] == b"Random"), "Inconsistent random skin")
            stats["random_skin"] += rand
            if physical[999, 4002, s] == code("Faer"):
                check(seat["m_hero"] == b"FaerieDragon", "Different Brightwing slot")
                stats["brightwing"] += 1
                stats["brightwing_random"] += rand
        stats["slots"] += len(scopes)
    for build, choices in older(old_index):
        check(choices == result, "Current choices differ from a Quick Match")
        samples[str(build)] += 1
    check(samples == {"primary": 80, "extra": 3, "75589": 1, "95301": 1, "98285": 1}, "Evidence count")
    return order, result, samples, stats


def encode(rows):
    return HEADER.pack(0, 999, len(rows))+b"".join(RECORD.pack(*row) for row in rows)


def extend(qualified, values, mask, order, choices):
    header, before = read_member_records(qualified, target_protocol())
    retained = {r[:3]: r[3] for r in before}
    check(header == (0, 999) and len(retained) == 441 and len(order) == len(set(order)) == 582 and
          len(choices) == 140 and retained.keys().isdisjoint(choices) and
          set(order) == retained.keys() | choices.keys() | {VOICE} and VOICE not in retained.keys() | choices.keys(),
          "Unresolved voice or prior selections changed")
    check(len(mask) == len(values) == 7575 and values[:9] == HEADER.pack(0, 999, 582) and
          sum(b.bit_count() for b in mask) == 59303, "Parent mask")
    received, additions = [], []
    revised, coverage = bytearray(values), bytearray(mask)
    for i, key in enumerate(order):
        start = 9+13*i
        row = RECORD.unpack_from(values, start)
        check(row[:3] == key, "Different table position")
        if key == VOICE:
            continue
        v = choices[key] if key in choices else retained[key]
        payload = RECORD.pack(*key, v)
        check(bytes(x & y for x, y in zip(payload, mask[start:start+13])) == values[start:start+13],
              "Contradicts previously determined bits")
        if key in choices:
            additions.append((*key, v))
            revised[start:start+13] = payload
            coverage[start:start+13] = bytes([255])*13
        else:
            check(mask[start:start+13] == bytes([255])*13, "Incomplete retained row")
        received.append((*key, v))
    sparse = encode(received)
    check(read_member_records(sparse, target_protocol())[1] == received and
          encode([row for row in received if row[:3] in retained]) == qualified, "Retained bytes changed")
    return {CANDIDATE: sparse, ADDED: encode(additions), VALUES: bytes(revised), MASK: bytes(coverage)}


def project(source, parent, index, quick, observations, output):
    check(not output.exists(), "Use a fresh private destination")
    verify_source(source)
    raw = pinned(parent, *PARENT)
    with ZipFile(BytesIO(raw)) as archive:
        check(archive.read("original/41810.StormReplay") == source.read_bytes(), "Earlier original differs")
        base = [archive.read("lobby/"+name+".bin") for name in ("qualified-attributes", "layout-values", "layout-mask")]
    ids, choices, samples, stats = evidence(index, quick, observations)
    files = extend(*base, ids, choices)
    report = dict(build=98858, root=ROOT, source=SOURCE, checkpoint=PARENT[1], references=PINS[1],
                  games=samples, current_slots=stats, current_default_matches=83*140, earlier_qm_matches=3*140,
                  qualified_before=441, qualified_after=441, conditional_defaults=140, conditional_assignments=581,
                  current_layout=582, unresolved_even_with_defaults=[list(VOICE)],
                  known_bits_before=sum(b.bit_count() for b in base[2]),
                  bits_with_defaults=sum(b.bit_count() for b in files[MASK]),
                  assignment_counts={"ready": 70, "role_fill": 60, "expanded_role": 10},
                  selected_by_historical_server=False, authentic_target_lobby=False,
                  target_sync_values=0, playback_verified=False,
                  files={k: dict(bytes=len(v), sha256=digest(v)) for k, v in files.items()})
    with TemporaryDirectory(dir=output.parent) as tmp:
        dest = Path(tmp)/"conditional"
        dest.mkdir()
        for k, v in files.items():
            (dest/k).write_bytes(v)
        (dest/"receipt.json").write_bytes((json.dumps(report, indent=2, sort_keys=True)+"\n").encode())
        dest.rename(output)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("source", "parent", "index", "quick", "observations", "output"):
        cli.add_argument(key, type=Path)
    print(json.dumps(project(**vars(cli.parse_args())), indent=2, sort_keys=True))
