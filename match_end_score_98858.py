"""Locate the end-of-match score dispatch using the core death and the authored statistics batch."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from click_controls_98858 import LIBS
from literal_inputs_98785 import SOURCE, check, digest
from match_objectives_98858 import HELD_OUT, inspect_recording, number, scripts
from native_controls_98858 import EXPECTED, ROOT
from verify_signed_tracker import frames


GROUPS = "0fab83bad981c37e60d0b7964500f46245a231fc9227d14071d32e7754defd23"
DECLARATIONS = "37119f45f6aa3ceefb3e435ee415ec2b2397cd4875c649467f0774bda6a63a22"
XP = b"EndOfGameXPBreakdown"
DEAD = b"EndOfGameTimeSpentDead"
TALENTS = b"EndOfGameTalentChoices"


def verify_scripts(library):
    libs = scripts(library)
    main = libs["gamelib.galaxy"]
    support = libs["supportlib.galaxy"]
    path = LIBS + "/gamelib_h.galaxy"
    declaration = (library / "members.private" / path).read_bytes()
    manifest = json.loads((library / "members.json").read_bytes())
    entry, = (r for r in manifest["members"] if r["casc_path"] == path)
    check(entry["bytes"] == len(declaration) and digest(declaration) == entry["sha256"] == DECLARATIONS,
          "Different current delay declarations")
    check(b"const fixed libGame_gv_gameOver_CoreAnimationWaitTime_C = 5.0;" in declaration
          and "libGame_gv_gameOver_CameraPanTime_C = 2.0;" in main, "Delay constants changed")
    core = main.split("bool libGame_gt_CoreDiesGameOver_Func (bool testConds, bool runActions) {",1)[1].split("\n}",1)[0]
    determine = main.split("bool libGame_gt_DetermineWinningTeam_Func (bool testConds, bool runActions) {",1)[1].split("\n}",1)[0]
    check("TriggerExecute(libGame_gt_DetermineWinningTeam, true, false)" in core and
          main.count("TriggerAddEventUnitDied(libGame_gt_CoreDiesGameOver, UnitRefFromVariable") == 2,
          "Unexpected core-death trigger")
    required = ("Wait(libGame_gv_gameOver_CameraPanTime_C, c_timeGame);",
                "Wait(libGame_gv_gameOver_CoreAnimationWaitTime_C, c_timeGame);","libGame_gf_GameOver(lv_winningTeam);")
    positions = [determine.index(fragment) for fragment in required]
    check(positions == sorted(positions) and "libSprt_gf_DataMiningSendEndOfGameDigests(lp_winningTeam);" in main,
          "Different end-of-match chain")
    positions = [support.index('StatEventCreate("'+name.decode()+'");') for name in (XP, DEAD, TALENTS)]
    check(positions == sorted(positions), "Different digest order")


def sample_clock(row):
    times = Counter(v["m_time"] for col in row["m_instanceList"] for slot in col["m_values"] for v in slot)
    check(len(times) == 1, "The scoreboard has more than one sample time")
    t, cells = next(iter(times.items()))
    return dict(loop=row["_gameloop"], time=t, cells=cells)


def inspect(path, build, expected):
    protocol, _, raw = inspect_recording(path,build,expected)
    rows = [r for r,*_ in frames(raw,protocol)]
    names = (XP,DEAD,TALENTS) if build == 98858 else (XP,DEAD)
    digests = [(i,r) for i,r in enumerate(rows) if r.get("m_eventName") in names]
    check([(number(r,"m_intData",b"PlayerID"),r["m_eventName"]) for _,r in digests] ==
          [(player,n) for player in range(1,11) for n in names], "Unexpected terminal player digest sequence")
    loops = {r["_gameloop"] for _,r in digests}
    check(len(loops)==1,"Split terminal digest")
    batch = next(iter(loops))
    before = {}
    core_deaths = []
    for r in rows:
        kind = r["_eventid"]
        if kind == 1:
            before[r["m_unitTagIndex"],r["m_unitTagRecycle"]] = r["m_unitTypeName"]
        elif kind == 2 and before.get((r["m_unitTagIndex"],r["m_unitTagRecycle"])) == b"KingsCore":
            core_deaths.append(r["_gameloop"])
    score = [(i,sample_clock(r)) for i,r in enumerate(rows) if r["_eventid"]==11]
    after = [s for i,s in score if i>digests[-1][0]]
    check(after, "No score following the player digests")
    return dict(hash=expected,build=build,core_deaths=core_deaths,digest_loop=batch,
                first_score_after_digest=after[0]["loop"],immediately_follows=rows[digests[-1][0]+1]["_eventid"]==11,
                scores=[s for _,s in score],final_tracker_loop=rows[-1]["_gameloop"])


def generate(original, library, cohort, output, controls):
    verify_scripts(library)
    check(digest(cohort.read_bytes())==GROUPS, "Unexpected cohort manifest")
    groups=json.loads(cohort.read_bytes())["rule_groups"][1:]
    expected=set().union(*groups)
    paths={digest(path.read_bytes()):path for path in controls}
    check(len(expected)==len(paths)==len(controls)==24 and set(paths)==expected, "Different controls")
    current=[inspect(paths[h],98858,h) for h in sorted(paths)]
    source=inspect(original,41810,SOURCE)
    same_map=set(EXPECTED) | HELD_OUT
    dragons=[r for r in current if r["hash"] in same_map]
    for r in [source,*dragons]:
        check(r["core_deaths"]==[r["digest_loop"]-113], "Unexpected Dragon Shire end sequence")
    for r in current:
        check(r["digest_loop"]==r["first_score_after_digest"] and r["immediately_follows"],
              "A physical score does not follow the final digest at that loop")
    frames_checked=[s for r in current for s in r["scores"]]
    exceptions=[dict(hash=r["hash"],loop=s["loop"],time=s["time"]) for r in current for s in r["scores"]
                if s["time"] != s["loop"]//16]
    check(len(dragons)==7 and exceptions and source["first_score_after_digest"]==source["digest_loop"]+16,
          "Missing controls discriminating dispatch from sample time")
    report=dict(build=98858,root=ROOT,original=SOURCE,source=source,controls=current,
                controls_with_core_digest_delta_113=sum(r["core_deaths"]==[r["digest_loop"]-113] for r in current),
                same_map_controls=len(dragons),score_frames_checked=len(frames_checked),
                physical_cells_checked=sum(s["cells"] for s in frames_checked),sample_time_exceptions=exceptions,
                conditional_terminal_dispatch_loop=source["core_deaths"][0]+113,
                qualified_target_sample_time=None,additional_score_dispatches=None,complete_target_score_frames=0)
    with output.open("xb") as file:
        file.write((json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
    return {k:v for k,v in report.items() if k not in ("controls","source","sample_time_exceptions")}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("original","library","cohort","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("controls",nargs="+",type=Path)
    print(generate(**vars(cli.parse_args())))
