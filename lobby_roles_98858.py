"""Compare role controls, declared lobby defaults and recorded choices without guessing any slot."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree

from attribute_choices_98858 import inspect, read_member_records, resolve_slots
from audit_loadout_98858 import COHORT, EXTRA
from battlelobby_attribute_layer import decode_layer, encode_layer
from literal_inputs_98785 import SOURCE, check
from mod_word_98858 import ROOTS
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from protocol_loader import load_protocol
from public_qm_fixtures import CASES
from quick_match_loop_zero import BRAXIS


ROLE_FIELDS = {
    4047: "Tank", 4048: "Healer", 4049: "RangedAssassin",
    4050: "Bruiser", 4051: "Support", 4052: "MeleeAssassin",
}
PANEL = "5bc47854786ee003ee541d4aba8ebb290e75d0e27e023b440c0865fb2978514c"


def word(s):
    return int.from_bytes(s.encode("ascii"), "big")


def physical_roles(path, build):
    p = load_protocol(build) if build in (75589,95301) else target_protocol()
    with closing(MPQArchive(path)) as arc:
        header = p.decode_replay_header(arc.header["user_data_header"]["content"])
        version = header["m_version"]
        check((version["m_build"],version["m_baseBuild"],header["m_dataBuildNum"]) == (build,)*3,
              "Build fields disagree")
        if build == 98858:
            check(header["m_ngdpRootKey"]["m_data"].hex() == ROOTS[build], "Content root differs")
        _, rows = read_member_records(read_member(arc,"replay.attributes.events"),p)
        raw = read_member(arc,"replay.server.battlelobby")
    layer = decode_layer(raw,"observed-11")
    check(encode_layer(layer,"observed-11") == raw, "BattleLobby readback")
    fields = {(a.namespace,a.identifier):a.values for a in layer.attributes}
    defaults = {(a.namespace,a.identifier):{a.values[idx] for idx,_ in a.default_choice.values}
                for a in layer.attributes}
    selected = {}
    for row in layer.selections:
        key = row.namespace,row.identifier
        indices = row.choice.values
        selected[key] = row.choice.tag,[fields[key][i] for i,_ in indices],indices
    return rows,fields,selected,resolve_slots(rows,fields,selected),defaults


def measure(original, panel, controls):
    data = panel.read_bytes()
    check(len(data) == 10766 and sha256(data).hexdigest() == PANEL, "Wrong current Auto Select panel")
    ui = ElementTree.fromstring(data)
    owner, = ui.findall(".//Frame[@type='AutoSelectFilterPanel']")
    buttons = [node.find("HeroRole").get("val") for node in owner.findall("Frame[@type='HeroRoleButton']")]
    check(len(buttons) == 6 and set(buttons) == set(ROLE_FIELDS.values()), "Different UI role controls")
    old, source, tables, _, source_slots, _, _ = inspect(original, SOURCE, 41810)
    source_values = {(i,s):w for n,i,s,w in source if n == 999}
    hero_codes = ["Faer","Anub","Genn","Kael","Nova","Genn","Kael","Tyrd","Abat","Barb"]
    check(old["recorded_day"] == "2016-04-12" and len(source_slots) == 10 and
          source_values[3009,16] == word("Amm") and source_values[4010,16] == word("stan") and
          [source_values[4002,s] for s in sorted(source_slots)] == list(map(word,hero_codes)) and
          all((999,i) not in tables for i in [*ROLE_FIELDS,4053]), "Historical field or queue mismatch")
    hashes = {sha256(p.read_bytes()).hexdigest():p for p in controls}
    queues = {CASES[0][1]:75589, CASES[1][1]:95301, BRAXIS:98285}
    original17 = sorted(hashes.keys() - queues.keys() - EXTRA)
    check(len(controls) == len(hashes) == 22 and queues.keys() | EXTRA <= hashes.keys() and
          sha256(("\n".join(original17)+"\n").encode()).hexdigest() == COHORT, "Wrong physical controls")
    groups = {}
    for digest, path in sorted(hashes.items()):
        build = queues.get(digest, 98858)
        rows, fields, selected, scopes, defaults = physical_roles(path, build)
        known = {(i,s):w for n,i,s,w in rows if n == 999}
        queue = (known[3009,16],known[4010,16])
        expected = ("Amm","stan") if digest in queues else ("Priv","tour")
        check(queue == tuple(map(word,expected)), "Unexpected lobby mode")
        key = str(build)
        group = groups.setdefault(key, dict(recordings=0, slots=0, actual_yes=0, actual_no=0,
                                            choices_equal_declared_defaults=0, expanded_role_words=Counter()))
        group["recordings"] += 1
        group["slots"] += len(scopes)
        for i in ROLE_FIELDS:
            k = 999,i
            check(set(fields[k]) == {word("no"),word("yes")} and len(fields[k]) == 2 and
                  defaults[k] == {word("yes")}, "Role-fill table or default changed")
            for scope,slot in scopes.items():
                w = known[i,scope]
                index = selected[k][2][slot][0]
                check(fields[k][index] == w, "BattleLobby and attribute choices differ")
                group["actual_yes" if w == word("yes") else "actual_no"] += 1
                group["choices_equal_declared_defaults"] += int(w in defaults[k])
        for scope in scopes:
            w = known[4053,scope]
            group["expanded_role_words"][w.to_bytes(4,"big").strip(b"\0").decode() or "empty"] += 1
    return dict(build=98858, source=SOURCE, source_date=old["recorded_day"], source_role_fill_fields=0,
                source_selected_specific_heroes=len(hero_codes),
                panel_sha256=PANEL, panel_roles=buttons, controls=groups,
                target_role_choices_emitted=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original", type=Path)
    cli.add_argument("panel", type=Path)
    cli.add_argument("controls", nargs="+", type=Path)
    print(json.dumps(measure(**vars(cli.parse_args())), indent=2, sort_keys=True))
