"""Verify Living Bomb target snapshots and detached streams against original and native captures."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
from command_authored_xy import fixed
from command_snapshot_owners import OWNER_FIELDS, OwnerHistory
from encoders import encode_game_events
from literal_inputs_98785 import check, pinned
from map_startup_identity import parse_objects
from match_selections import at, remove_items, timeline
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from protocol_loader import load_protocol
from terrain_snapshot_height import SyncTerrain


CONTROLS = {
    "efae33cc2b3e66afc3cff542c37613a80b6e6380a9a8ba5f19ca137c5a8e3892": 1246978,
    "dfd8454ed84aca3bd176097e0b84a003babf4676d59428762aee87cb2c920d1f": 868842,
    "61eb4dbe95e4593a77f722e479c6bc015f6d0ec625b2329c088e1f559e4e996a": 1498480,
}


def physical(path, protocol):
    with closing(MPQArchive(path)) as arc:
        raw = read_member(arc, "replay.game.events")
        tracker = list(protocol.decode_replay_tracker_events(read_member(arc, "replay.tracker.events")))
        slots = protocol.decode_replay_initdata(read_member(arc, "replay.initData"))["m_syncLobbyState"]["m_lobbyState"]["m_slots"]
        header = protocol.decode_replay_header(arc.header["user_data_header"]["content"])
    setup = {r["m_userId"]:r["m_playerId"] for r in tracker if r["_eventid"] == 9}
    caster = {s["m_userId"]:setup[s["m_userId"]] for s in slots if s.get("m_hero") == b"Kaelthas" and
              s["m_control"] == 2 and not s["m_observe"]}
    heroic = {}
    for user, player in caster.items():
        picks = [r["_gameloop"] for r in tracker if r.get("m_eventName") == b"TalentChosen" and
                 any(x["m_key"] == b"PlayerID" and x["m_value"] == player for x in r["m_intData"])]
        heroic[user] = picks[3]
    return raw, tracker, caster, heroic, header


def native_links(paths, receipt, current):
    check(sha256(receipt.read_bytes()).hexdigest() == "20c9e6668e8fcb350a925481a43de750065de2fc132354d72948c209d9b340c7",
          "wrong typed-control supplement")
    links = defaultdict(set)
    modes, preheroic = Counter(), {}
    keys = set()
    for path in paths:
        key = sha256(path.read_bytes()).hexdigest()
        pinned(path, CONTROLS[key], key)
        keys.add(key)
        raw, tr, caster, heroic, h = physical(path, current)
        check([h["m_version"]["m_build"], h["m_version"]["m_baseBuild"], h["m_dataBuildNum"]] == [98858]*3 and
              h["m_ngdpRootKey"]["m_data"].hex() == "38e51a5494abb1b49d61d36343cf9ec3", "wrong native root")
        states, owners = timeline(tr), OwnerHistory(tr)
        before = 0
        for r in current.decode_replay_game_events(raw):
            if r["_eventid"] != 27 or not r["m_abil"] or "TargetUnit" not in r["m_data"]:
                continue
            u, t = r["_userid"]["m_userId"], r["_gameloop"]
            s = r["m_data"]["TargetUnit"]
            tag = s["m_tag"]
            unit = at(states.get(divmod(tag, 1 << 22), ()), t)
            pair, reason = owners.lookup(tag, t, 22)
            if not (unit and unit[3] and unit[0] < t and reason in ("alive", "revived") and
                    pair == tuple(s[n] for n in OWNER_FIELDS) and s["m_targetUnitFlags"] == 111 and s["m_timer"] == 0):
                continue
            links[unit[1]].add(s["m_snapshotUnitLink"])
            if r["m_abil"] == dict(m_abilLink=387,m_abilCmdIndex=0,m_abilCmdData=None):
                check(u in caster, "unexpected native caster")
                modes[r["m_cmdFlags"]] += 1
                before += t < heroic[u]
        check(before > 0, "missing pre-heroic Living Bomb units")
        preheroic[key] = before
    check(keys == set(CONTROLS) and len(paths) == len(keys), "wrong controls")
    for name,item in json.loads(receipt.read_bytes())["targets"].items():
        if item["roles"].get("updates") and item["roles"].get("explicit_flags111_timer0"):
            links[name].add(item["link"])
    return links, modes, preheroic


def verify(source, package, baseline, points, controls, snapshots, streams):
    current, old = target_protocol(), load_protocol(41810)
    links, modes, preheroic = native_links(controls, snapshots, current)
    pinned(source,635140,SOURCE)
    pinned(package,2240899,"3e76baaf8905017fc36a782a80fde8db620552d585ab0e2a0596cb9dd6ad489e")
    with closing(MPQArchive(package)) as arc:
        objects = parse_objects(read_member(arc,"Objects"))
        plane = SyncTerrain(read_member(arc,"t3SyncHeightMap"))
    expected, summaries = {}, {}
    for branch in ("fixed","recorded"):
        stem = streams/branch
        wire = (stem/"game-inputs.private.bin").read_bytes()
        index = (stem/"ordinals.private.json").read_bytes()
        rows = [{k:v for k,v in r.items() if k != "_bits"} for r in current.decode_replay_game_events(wire)]
        ledger = json.loads(index)
        order = [v[0] for v in ledger]
        check(order == sorted(set(order)) and len(ledger) == len(rows) and encode_game_events(rows,current) == wire,
              "inconsistent independent decoder or ledger")
        for (i,t,k),r in zip(ledger,rows):
            check(i not in expected and (r["_gameloop"],r["_eventid"]) == (t,k) and k == 27, "duplicate or wrong key")
            expected[i] = branch,r
        summaries[branch] = dict(rows=len(rows), game_bytes=len(wire), ledger_bytes=len(index),
                                 game_sha256=sha256(wire).hexdigest(), ledger_sha256=sha256(index).hexdigest())
    for path,key in ((baseline,"e58cc6f0a75ba8867371b6e5b7f9993106b82284546a234b03712b841f6fab82"),
                     (points,"d7347db1f3a1d2fba2b7f4159ee52c2465020b167b79dc36ee9954d2deb46f15")):
        content = path.read_bytes()
        check(sha256(content).hexdigest() == key and not set(expected) & {r[0] for r in json.loads(content)},
              "overlapping or unexpected prior ledger")
    raw,tr,casters,heroic,_ = physical(source,old)
    states,owners = timeline(tr), OwnerHistory(tr)
    selections = defaultdict(set)
    before = Counter()
    matched, cursor, prev = set(), 0, 0
    for i, orig in enumerate(old.decode_replay_game_events(raw)):
        r = {k:v for k,v in orig.items() if k != "_bits"}
        k,t,u = r["_eventid"],r["_gameloop"],r["_userid"]["m_userId"]
        size,remain = divmod(orig["_bits"],8)
        check(not remain,"unaligned original")
        if k == 28 and u in casters:
            d = r["m_delta"]
            selections[u] = set(remove_items(sorted(selections[u]),d["m_removeMask"])) | set(d["m_addUnitTags"])
        if k == 27 and r["m_abil"] and r["m_abil"]["m_abilLink"] == 572 and t < heroic[u]:
            before[u] += 1
        if i in expected:
            check(k == 27 and len(selections[u]) == 1 and
                  encode_game_events([{**r,"_gameloop":t-prev}],old) == raw[cursor:cursor+size] and
                  r["m_abil"] == dict(m_abilLink=572,m_abilCmdIndex=0,m_abilCmdData=None), "wrong source frame")
            caster = at(states[divmod(next(iter(selections[u])),1 << 18)], t)
            check(caster and caster[0] < t and caster[1:] == ("HeroKaelthas",casters[u],True), "inactive caster")
            s = r["m_data"]["TargetUnit"]
            tag = divmod(s["m_tag"],1 << 18)
            unit = at(states[tag], t)
            pair,reason = owners.lookup(s["m_tag"],t,18)
            xyz = tuple(s["m_snapshotPoint"][n] for n in "xyz")
            check(unit and unit[0] < t and unit[3] and reason in ("alive","revived") and
                  tuple(s[n] for n in OWNER_FIELDS) == pair and plane.sample(*xyz[:2]) == (xyz[2],0) and
                  (s["m_targetUnitFlags"],s["m_timer"]) == (111,0), "invalid source target snapshot")
            name = unit[1]
            branch,projected = expected[i]
            if branch == "fixed":
                o = objects[tag[0]]
                check(tag[1] == 1 and name.startswith("Town") and (o.unit_type,fixed(o.x),fixed(o.y)) == (name,*xyz[:2]),
                      "different authored placement")
            else:
                check(name.startswith("Hero"),"unexpected mobile target")
            native, = links[name]
            flag = {256:256,2097408:1048832}[r["m_cmdFlags"]]
            check(modes[flag] > 0 and projected == {**r,"m_abil":{**r["m_abil"],"m_abilLink":387},
                  "m_cmdFlags":flag,"m_vector":None,"m_data":{"TargetUnit":{**s,"m_snapshotUnitLink":native,
                  "m_tag":(tag[0] << 22) | tag[1]}}}, "unexpected changed field")
            matched.add(i)
        cursor,prev = cursor+size,t
    check(matched == set(expected) and cursor == len(raw) and set(before) == set(casters), "incomplete original audit")
    return dict(parts=summaries, source_before_heroic=sum(before.values()), controls_before_heroic=preheroic,
                overlapping_prior_ordinals=0, sync_records_added=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for item in ("source","package","baseline","points","snapshots","streams","report"):
        cli.add_argument(item,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    args = vars(cli.parse_args())
    out = args.pop("report")
    out.write_bytes((json.dumps(verify(**args),indent=2)+"\n").encode())
