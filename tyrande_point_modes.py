"""Verify exact original and native Tyrande point modes without projecting an unsupported combination."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from initial_talent_tracker import history
from literal_inputs_98785 import check, pinned, native_row
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from point_sessions_98785 import strip
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from repair_r8_command_sequences import encode_physical, iter_frames


CASES = {41810:(635140,SOURCE,None),
         98785:(1235078,"43fcbbf825cfa696a3247895f0076dd86dfd0d0c5d0bdccea9966b043a0a4093","3df8639047d04a9cdb8b3afdae20a3d8"),
         98858:(933681,"d7f881b8a8970faa9db1564af454470bf960e08a0f5739c32b4e6c19722b743c","38e51a5494abb1b49d61d36343cf9ec3")}


def observe(path,build):
    p = load_protocol(41810) if build == 41810 else target_protocol()
    size,key,root = CASES[build]
    pinned(path,size,key)
    with closing(MPQArchive(path)) as arc:
        h = p.decode_replay_header(arc.header["user_data_header"]["content"])
        check([h["m_version"]["m_build"],h["m_version"]["m_baseBuild"],h["m_dataBuildNum"]] == [build]*3 and
              (root is None or h["m_ngdpRootKey"]["m_data"].hex() == root),"wrong physical client")
        slots = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        tr = list(p.decode_replay_tracker_events(read_member(arc,"replay.tracker.events")))
        raw = read_member(arc,"replay.game.events")
    setup,heroes,_ = history(tr)
    u, = [s["m_userId"] for s in slots if s.get("m_hero") == b"Tyrande" and s["m_control"] == 2 and not s["m_observe"]]
    who = setup[u][1]
    check(heroes[who][1] == "HeroTyrande","unexpected physical caster")
    selected,states = set(),timeline(tr)
    roles = {242:"W",352:"E"} if build == 41810 else {672:"W",675:"E"}
    counts,miss,other = Counter(), Counter(), Counter()
    for r,prev,frame in iter_frames(p,raw):
        if r["_userid"]["m_userId"] != u:
            continue
        typ,t = r["_eventid"],r["_gameloop"]
        if typ == 29:
            raise ValueError("unmodeled control group")
        if typ == 28:
            check(r["m_controlGroupId"] == 10,"unexpected selection bank")
            d = r["m_delta"]
            selected = set(remove_items(sorted(selected),d["m_removeMask"])) | set(d["m_addUnitTags"])
        if typ != 27 or not r.get("m_abil"):
            continue
        link,flag = r["m_abil"]["m_abilLink"],r["m_cmdFlags"]
        if link not in roles:
            if flag == 256:
                other[next(iter(r["m_data"]))] += 1
            continue
        check(r["m_abil"] == dict(m_abilLink=link,m_abilCmdIndex=0,m_abilCmdData=None) and
              not any(r.get(k) is not None for k in ("m_unitGroup","m_vector","m_otherUnit")) and
              set(r["m_data"]) == {"TargetPoint"} and r["m_sequence"] is not None and
              encode_physical(p,r,prev) == frame and (build == 41810 or native_encode([native_row(strip(r),prev,p)]) == frame),
              "field or physical issue mismatch")
        tag = divmod(next(iter(selected),0),1 << (18 if build == 41810 else 22))
        st = at(states.get(tag,()),t)
        if len(selected)==1 and st and st[0]<t and st[1:]==("HeroTyrande",who,True):
            counts[roles[link],flag] += 1
        else:
            miss[roles[link],flag] += 1
    table = lambda ctr: {f"{role}/{flag}":n for (role,flag),n in sorted(ctr.items())}
    return dict(build=build,replay_sha256=key,physical_selected=table(counts),without_live_selection=table(miss),
                other_abilities_flags256_targets=dict(other))


def verify(original,prior,current,prior_xml,current_xml):
    raw = pinned(prior_xml,145936,"13782a68b8966eb57122e1b30a776cac7dae514b7d39011061b4fdfd783a7bc0")
    check(current_xml.read_bytes() == raw,"Tyrande data changed")
    root = ET.fromstring(raw)
    abilities = [e.get("id") for e in root if e.tag.startswith("CAbil")]
    check(abilities[4] == "TyrandeSentinelShot" and abilities[7] == "TyrandeLunarFlare" and
          root.find("CAbilEffectTarget[@id='TyrandeSentinelShot']/Range").get("value") == "500",
          "ability order or global range differs")
    return dict(catalog_bytes=len(raw),catalog_sha256=sha256(raw).hexdigest(),
                observations=[observe(path,b) for path,b in ((original,41810),(prior,98785),(current,98858))],
                accepted_ten_inputs=0)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for item in ("original","prior","current","prior_xml","current_xml","report"):
        cli.add_argument(item,type=Path)
    args = vars(cli.parse_args())
    report = args.pop("report")
    report.write_bytes((json.dumps(verify(**args),indent=2)+"\n").encode())
