"""Count physical adjacent target updates and replay the snapshot checks on possible TEN continuations."""
import argparse
from collections import Counter
import json
from pathlib import Path
from anchored_closes_98858 import read_parent
from command_chain_98858 import GAME,INDEX
from literal_inputs_98785 import check,pinned
from opening_birth_wire import target_protocol
from predict_camp_captures import SOURCE
from repeated_unit_controls_98858 import BLIND,scan_units
from unit_updates_98858 import geometry,reconstruct,json_report
from unit_update_refs_98858 import cohorts,HISTORICAL
from command_chain_controls_98858 import RECENT


def summarize(source,baseline,issue_report,fort_report,witness_report,gate,wells,curve,catalogs,cohort,scores):
    groups=cohorts(cohort)
    refs=json.loads(pinned(scores,15779,"3050e25c7c49beedc2b567e0b0f6758af0ab49702b9952c29b7ece03477a03e6"))
    all_hashes=set.union(*groups,RECENT,BLIND,set(HISTORICAL))
    check(len(refs)==len(all_hashes) and {r["sha256"] for r in refs}==all_hashes,"Wrong recording roster")
    src,rows=scan_units((source,SOURCE,41810),True)
    result={}
    for name,cases in [("TEN",[src])]+[(str(b),[r for r in refs if r["build"]==b]) for b in (41810,98785,98858)]:
        adjacency=Counter();repeats=Counter()
        for r in cases:adjacency.update(r["adjacent"]);repeats.update(r["scores"].get("repeat",{}))
        result[name]=dict(recordings=len(cases),adjacency=adjacency,ordinary_issued_identical=repeats)
    links={n:spec["type_link"] for n,spec in json_report(issue_report,10382,
           "171396339df7890662bf3292140911dd2129b742baf80f877f96cdfe99b2aa54")["confirmed_source_snapshot_types"].items()}
    fort=json_report(fort_report,4365,"4078f1048a5a383568bf53f1a2c7272e15e4e7a1e59c1fe232dc4a81671ce831")
    links["TownTownHallL2"]=fort["label"]
    witness_rows=json_report(witness_report,61258,"eb1662dabb48972fcd88b508f50ede1791e697310a931428234089861ea1f078")
    target=[r for r in witness_rows if r["build"]==98858]
    witnesses={}
    for name,link in links.items():
        key=[name,link,111,0]
        witnesses[name]=dict(current_labelled_updates=sum(n for r in target for k,n in r["snapshots"] if k==key),
                             stock_grounded_updates=sum(n for r in target for k,n in r["geometries"] if k==key))
    p=target_protocol();parent=read_parent(baseline,GAME,INDEX,p)
    _,geo=geometry(source,gate,wells,curve,catalogs)
    shapes=Counter();withheld=Counter()
    for i,(r,issuer,anchor,seq,labels,h) in rows.items():
        if i in parent or issuer not in parent or anchor not in parent:continue
        parent_row,initial=parent[anchor],parent[issuer]
        if parent_row["m_sequence"]!=seq or initial["m_sequence"]!=seq:continue
        check(r["_userid"]==parent_row["_userid"]==initial["_userid"] and parent_row["_eventid"]==105 and initial["_eventid"]==27,
              "Wrong previous source or target anchor")
        name,snap=reconstruct(r,geo,links,witnesses)
        if snap:
            check(snap==parent_row["m_target"],"An independent target snapshot differs")
            shapes[name]+=1
        else:withheld[name]+=1
    return dict(build=98858,source=SOURCE,source_groups=result,full_snapshot_recovered=shapes,withheld=withheld,
                new_105_rows=0,sync_added=0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for n in ("source","baseline","issue_report","fort_report","witness_report","gate","wells","curve","catalogs","cohort","scores","output"):
        cli.add_argument(n,type=Path)
    a=vars(cli.parse_args());file=a.pop("output");result=summarize(**a)
    with file.open("xb") as f:f.write((json.dumps(result,indent=2)+"\n").encode())
    print(result["full_snapshot_recovered"],result["withheld"])
