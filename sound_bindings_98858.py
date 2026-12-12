"""Preserve all source sound reports with symbolic roles and a conditional first-batch permutation."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from literal_inputs_98785 import SOURCE, SOURCE_GAME_SHA256, check, digest, pinned
from opening_report_cycles_98858 import group, load, validate_cycles
from sound_startup_98858 import CHOICES

CONTROLS = "7c80ca47ebe14c8af2261d71229d8374881eaf4164df8658839f5471aea7d21d"


def schedule(reports,roles,trials):
    """Work with source ordinals, never substitute a sound value from a reference."""
    grouped = group(reports)
    check(set(roles)==set(range(11)) and len(trials)==10,"Missing opening roles")
    assignments = {}
    for player,included,expected in trials:
        check(not included and len(expected)==20,"Different first two source cycles")
        batch = grouped[player][:20]
        check(batch[-1][0]==batch[0][0]+19 and batch[0][1]==batch[-1][1],
              "Original reports do not occupy one contiguous tick")
        for start in (0,10):
            src = batch[start:start+10]
            by_word = {row[7]:row for row in src}
            order = [by_word[roles[i]] for i in range(11) if i!=player]
            for at,take in zip(src,order,strict=True):
                check(at[1:4]==take[1:4] and at[0] not in assignments,"Different reporter or tick")
                assignments[at[0]] = take[0]
    check(set(assignments)==set(assignments.values()) and len(assignments)==200,
          "Not a permutation of the two cycles")
    return assignments


def project(source,choices,report,output):
    check(not output.exists() and digest(report.read_bytes())==CONTROLS,"Different reports or existing output")
    check(digest(choices.read_bytes())==CHOICES and
          sorted((slot,name,code) for slot,field,name,code,_ in json.loads(choices.read_bytes()) if field==4035)
          ==[(i,"NoAnnouncerPack","NoAP") for i in range(1,11)],"Different projected announcers")
    dragon = json.loads(report.read_bytes())["groups"]["current_dragon"]
    check(dragon["files"]==dragon["with_shared"]==9 and dragon["default_pack"]==21 and
          dragon["default_included"]==0 and dragon["shared_twice"]==dragon["reporters"]==90,
          "Evidence for the conditional two-cycle order changed")
    pinned(source,635140,SOURCE)
    reports,_,_,_ = load(source,SOURCE,41810,SOURCE_GAME_SHA256,full=True)
    roles,trials = validate_cycles(group(reports),True)
    by_value = {v:k for k,v in roles.items()}
    plan = schedule(reports,roles,trials)
    ledger = []
    bins = Counter()
    for r in reports:
        role = by_value.get(r[7])
        candidate = plan.get(r[0])
        if role is None:
            bins["no_role"]+=1
        elif candidate is not None:
            bins["two_cycle_candidate"]+=1
        elif role==0:
            bins["extra_common"]+=1
        elif role==r[3]:
            bins["own"]+=1
        else:
            bins["other_peer"]+=1
        ledger.append(r+[role,candidate])
    check(sum(bins.values())==len(ledger)==998 and bins["no_role"]==629 and bins["extra_common"]==10
          and bins["own"]==24 and bins["other_peer"]==135,"Source coverage differs")
    data = b"".join((json.dumps(row,separators=(",",":"))+"\n").encode() for row in ledger)
    check(ledger[0][:2]==[33,68] and ledger[0][-2:]==[1,42] and ledger[9][-2]==0,
          "Wrong proposed first role")
    receipt = dict(build=98858,source=SOURCE,source_game=SOURCE_GAME_SHA256,controls=CONTROLS,choices=CHOICES,
                   source_reports=len(ledger),source_roles=len(roles),bound_occurrences=len(ledger)-bins["no_role"],
                   categories=bins,ledger_bytes=len(data),ledger_sha256=digest(data),
                   target_handle_values=0,complete_inputs_added=0,target_sync_values=0,
                   first_order_conditional=True,target_timing_verified=False,native_playback_verified=False)
    with TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp)/"reports"
        stage.mkdir()
        (stage/"source-sound-bindings.private.jsonl").write_bytes(data)
        (stage/"receipt.json").write_bytes((json.dumps(receipt,sort_keys=True,indent=2)+"\n").encode())
        stage.rename(output)
    return receipt


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("source","choices","report","output"):
        cli.add_argument(n,type=Path)
    print(project(**vars(cli.parse_args()))["categories"])
