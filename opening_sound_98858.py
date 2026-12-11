"""Audit the first unresolved TEN sound and repeated physical sound reports on 98858."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from encoders import encode_game_events
from first_sync_game import sound_key
from literal_inputs_98785 import check, native_row
from mpq_mixed_sectors import read_member
from mpq_reader import MPQArchive
from native_controls_98858 import BUILD, ROOT, EXPECTED
from native_game_events import encode_game_events as native_encode
from opening_birth_wire import target_protocol
from opening_inputs_98858 import KAEL
from opening_sound_roles import COMMON, leave_one_out, role_order
from project_custom_details_98785 import PROFILES, SOURCE, protocol


def digest(value):
    return sha256(value).hexdigest()


def numbers(value):
    if type(value) is int:
        yield value
    elif isinstance(value, dict):
        for key, child in value.items():
            if not key.startswith("_"):
                yield from numbers(child)
    elif isinstance(value, (tuple,list)):
        for child in value:
            yield from numbers(child)


def role_values(groups, build):
    order = role_order(build)
    first = {p:words[:10] for p,words in groups.items()}
    if len(first) != 10 or any(len(words) != 10 for words in first.values()):
        return None, 0, 0, 0
    strict, roles = leave_one_out(first, order)
    reversed_matches = leave_one_out(first, role_order(BUILD if build==41810 else 41810))[0]
    if strict == 10:
        return roles, strict, reversed_matches, 0
    # Some players include their own sound. Infer a candidate common-first sequence from a
    # different player in each trial, then require a single assignment consistent across trials.
    if build == 41810:
        return None, strict, reversed_matches, 0
    cycles = {player:words[:words.index(words[0],1)] for player,words in groups.items() if words[0] in words[1:]}
    if len(cycles) != 10:
        return None, strict, reversed_matches, 0
    recovered = []
    for held in sorted(cycles):
        training = {tuple(seq) for p,seq in cycles.items() if p != held and len(seq)==11 and len(set(seq))==11}
        if len(training) == 1:
            seq = next(iter(training))
            if all(tuple(words) in (seq,seq[:p]+seq[p+1:]) for p,words in cycles.items()):
                recovered.append(seq)
    if len(recovered) == 10 and len(set(recovered)) == 1:
        return dict(zip(order,recovered[0],strict=True)), strict, reversed_matches, 10
    return None, strict, reversed_matches, len(recovered)


def inspect(path, fingerprint, size, build):
    p = protocol(41810) if build==41810 else target_protocol()
    check(path.stat().st_size==size and digest(path.read_bytes())==fingerprint, "Wrong replay")
    with closing(MPQArchive(path)) as arc:
        header=p.decode_replay_header(arc.header["user_data_header"]["content"])
        version=header["m_version"]
        check((version["m_build"],version["m_baseBuild"],header["m_dataBuildNum"]) == (build,)*3 and
              header["m_ngdpRootKey"]["m_data"].hex() == (ROOT if build==BUILD else PROFILES[41810][3]), "Wrong target")
        handles = p.decode_replay_details(read_member(arc,"replay.details"))["m_cacheHandles"]
        lobby = p.decode_replay_initdata(read_member(arc,"replay.initData"))["m_syncLobbyState"]
        check(handles == lobby["m_gameDescription"]["m_cacheHandles"],"Different resource stacks")
        tracker = read_member(arc,"replay.tracker.events")
        game = read_member(arc,"replay.game.events")
    groups, all_words, descriptors = defaultdict(list), Counter(), []
    map_users = {r["m_userId"]:r["m_playerId"] for r in p.decode_replay_tracker_events(tracker)
                 if r["_eventid"]==9 and r["_gameloop"]==0 and r["m_userId"] is not None}
    check(set(map_users.values())==set(range(1,11)) and len(map_users)==10,"Ambiguous participant groups")
    first=None
    previous=offset=0
    preceding=set()
    for i,r in enumerate(p.decode_replay_game_events(game)):
        tick, kind, uid = r["_gameloop"],r["_eventid"],r["_userid"]["m_userId"]
        n,bits = divmod(r["_bits"],8)
        check(n and not bits and offset+n<=len(game),"Bad frame boundary")
        if first is None and kind!=46:
            preceding.update(numbers(r))
            if kind==56:
                descriptors.append((tick,map_users[uid],sound_key(r)))
        if kind==46:
            word=r["m_sound"]
            if first is None:
                first = dict(ordinal=i,loop=tick,player=map_users[uid],word=word)
            physical=game[offset:offset+n]
            if build==BUILD:
                check(native_encode([native_row(r,previous,p)]) == physical, "Native sound layout differs")
            else:
                check(encode_game_events([dict(r,_gameloop=tick-previous)],p)==physical,"Source sound differs")
            if tick<=first["loop"]+100:
                groups[map_users[uid]].append(word)
            all_words[word]+=1
        previous,offset=tick,offset+n
    check(first and offset==len(game),"No first event or partial wire")
    tracker_before = set()
    for r in p.decode_replay_tracker_events(tracker):
        if r["_gameloop"]>=first["loop"]:
            break
        tracker_before.update(numbers(r))
    roles,strict,reverse,extended=role_values(groups,build)
    pool=set(roles.values()) if roles else set()
    first_ten_seqs = [sequence[0] for sequence in groups.values()]
    repeat_runs = []
    if roles:
        for player,seq in groups.items():
            expected = [roles[role] for role in role_order(build) if role!=player]
            complete = list(roles[role] for role in role_order(build))
            count=0
            while seq:
                fits = next((v for v in (complete,expected) if seq[:len(v)]==v),None)
                if fits is None:
                    break
                count+=1
                seq=seq[len(fits):]
            repeat_runs.append(count)
    return dict(sha256=fingerprint, resource_stack_sha256=digest(b"".join(handles)), first=first,
                descriptor_values_sha256=digest(json.dumps(sorted({v[2] for v in descriptors})).encode()),
                descriptor_rows_sha256=digest(json.dumps(descriptors).encode()),descriptor_rows=len(descriptors),
                earlier_game_value_matches=first["word"] in preceding,
                earlier_tracker_value_matches=first["word"] in tracker_before,
                matching_setup_lobby_or_description_integer=first["word"] in set(numbers(lobby)),
                reporting_players=len(groups), same_first_word_all_ten=len(first_ten_seqs)==10 and len(set(first_ten_seqs))==1,
                strict_heldout=strict, reversed_heldout=reverse, full_or_omit_heldout=extended,
                complete_matched_player_cycles_first_100_loops=sorted(repeat_runs), full_match_sound_reports=sum(all_words.values()),
                distinct_opening_symbols=len(pool),full_match_reports_reusing_opening_words=sum(all_words[w] for w in pool),
                full_match_reports_reusing_first_word=all_words[first["word"]]), all_words


def report(source, paths):
    old,_=inspect(source,SOURCE,635140,41810)
    pins={**EXPECTED,KAEL:1246978}
    controls={}
    for path in paths:
        h=digest(path.read_bytes())
        check(h in pins and h not in controls,"Unknown or repeated current recording")
        r,words=inspect(path,h,pins[h],BUILD)
        r["native_reports_equal_to_historical_first_word"]=words[old["first"]["word"]]
        controls[h]=r
    check(controls.keys()==pins.keys(),"Incomplete current cohort")
    pairs=list(combinations(controls.values(),2))
    cases={}
    for label,fields in (("resource_stack_and_descriptor_values",("resource_stack_sha256","descriptor_values_sha256")),
                         ("stack_descriptor_values_and_loop",("resource_stack_sha256","descriptor_values_sha256","loop")),
                         ("stack_and_descriptor_row_sequence",("resource_stack_sha256","descriptor_rows_sha256")),
                         ("stack_descriptor_row_sequence_loop_player",("resource_stack_sha256","descriptor_rows_sha256","loop","player"))):
        def value(row,key):
            return row["first"][key] if key in ("loop","player") else row[key]
        paired=[(a,b) for a,b in pairs if all(value(a,k)==value(b,k) for k in fields)]
        cases[label]=dict(equal_inputs=len(paired),different_first_handle=sum(a["first"]["word"]!=b["first"]["word"] for a,b in paired))
    return dict(build=BUILD,root=ROOT,source=old,controls=[controls[h] for h in sorted(controls)],
                first_handle_comparison=cases,verified_target_ten_first_sound_word=None)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("replays",nargs=6,type=Path)
    cli.add_argument("--report",required=True,type=Path)
    a=cli.parse_args()
    result=report(a.source,a.replays)
    a.report.write_bytes((json.dumps(result,indent=2)+"\n").encode())
