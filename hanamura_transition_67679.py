"""Audit the newly retrieved intermediate public replay against the existing point rules."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha1
import json
from pathlib import Path
from urllib.parse import quote

from bounded_point_sequences_98858 import BREAKS, FAMILY
from encoders import encode_game_events
from fetch_hanamura_67679 import EXAMPLE
from implicit_point_issues import eligible
from isolated_order_controls_98858 import proposals
from literal_inputs_98785 import digest, check
from mpq_reader import MPQArchive
from protocol_loader import load_protocol
from repair_r8_command_sequences import iter_frames
from score_public_command_transition import SCHEMAS, UPSTREAM

REPLAY = "8bd047ca45dd74760049aece6e11b82a05602e1aee46a9df5e31e6762baf8140"
GAME = "a255953eefdb4bb1a336c7d59f58e7bd4e53941eca000a3540968fc07020dff1"


def inspect(folder):
    (repo, ref, prefix), name, blob, length = EXAMPLE
    path = folder / (blob+".private.StormReplay")
    body = path.read_bytes()
    check(len(body)==length and digest(body)==REPLAY and
          sha1(f"blob {length}\0".encode()+body).hexdigest()==blob, "Different public replay")
    p = load_protocol(67679)
    checked = {}
    for build in (66488, 67679, 68509):
        data = Path(load_protocol(build).__file__).read_bytes().replace(b"\r\n",b"\n")
        checked[str(build)] = digest(data)
        check(digest(data)==SCHEMAS[68509 if build==67679 else build], "Different upstream protocol")
    with closing(MPQArchive(path)) as arc:
        content = arc.header["user_data_header"]["content"]
        for protocol in (p,load_protocol(96477)):
            h = protocol.decode_replay_header(content)
            check(h["m_version"]["m_baseBuild"] == h["m_version"]["m_build"] == h["m_dataBuildNum"] == 67679,
                  "Wrong physical build")
        raw = arc.read_file("replay.game.events")
    check(digest(raw)==GAME, "Wrong game member")
    rows, users, issues = [],defaultdict(list),defaultdict(list)
    offset = 0
    for i,(r,prev,frame) in enumerate(iter_frames(p,raw)):
        code = r["_eventid"]
        rows.append(r)
        if code in FAMILY | BREAKS:
            uid = r["_userid"]["m_userId"]
            key = r.get("m_sequence")
            if code == 27:
                issues[uid,key].append(i)
            flags = r["m_cmdFlags"] if eligible(r) else None
            users[uid].append((i,r["_gameloop"],code,key,flags,r.get("m_state"),offset,len(frame),prev))
        offset += len(frame)
    check(offset==len(raw) and encode_game_events(rows,p)==raw,"Partial or different encoding")
    references,states,labels,misses,max_points=Counter(),Counter(),Counter(),Counter(),Counter()
    examples = {}
    for uid,items in users.items():
        for i,_,kind,key,_,state,*_ in items:
            if kind not in (103,104,105):
                continue
            check(key and len(issues[uid,key])==1 and issues[uid,key][0]<i,"Unresolved reference")
            references[kind]+=1
            if kind==103:
                states[state]+=1
        for method,issue,items_to_score,anchors,gap in proposals(items,False):
            labels[method]+=len(items_to_score)
            max_points[method]=max(max_points[method],len(anchors) or len(items_to_score))
            misses[method]+=sum(r[3]!=issue[3] for r in items_to_score)
            for record in items_to_score:
                if record[3]!=issue[3] and method not in examples:
                    prior, = issues[uid,record[3]]
                    examples[method] = dict(issue=issue[0],issue_loop=issue[1],predicted=issue[3],
                        event=record[0],loop=record[1],actual=record[3],actual_issue=prior,
                        issue_loop_actual=rows[prior]["_gameloop"],gap=gap,
                        frame_sha256=digest(raw[record[6]:record[6]+record[7]]))
    check(len(issues)==sum(len(v) for v in issues.values())==35439 and None not in [key for u,key in issues],
          "Unexpected issue history")
    return dict(build=67679, public_url=f"https://raw.githubusercontent.com/{repo}/{ref}/"+quote(prefix+name),
                git_blob=blob,replay_sha256=REPLAY,bytes=len(body),game_sha256=GAME,game_bytes=len(raw),
                protocol_commit=UPSTREAM,protocol_lf_sha256=checked,game_roundtrip=True,events=len(rows),
                issues=len(issues),unique_earlier=references,states=states,mask_counts=labels,
                mask_errors=misses,maximum_points=max_points,examples=examples,legacy_creator_proven=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    result = inspect(args.folder)
    with args.output.open("xb") as f:
        f.write((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
    print(result["mask_counts"],result["mask_errors"],result["maximum_points"])
