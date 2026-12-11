"""Compare predicted party frame positions with dialog traffic on identified maps."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path


def combine(layout, dialog, soundtrack):
    maps = soundtrack["current_recordings"]
    cases = dialog["target_controls"]
    cohort = sha256(("\n".join(sorted(cases))+"\n").encode()).hexdigest()
    if not (set(cases) == set(maps) and cohort == "10501fec572550788bc8c89cd3d5c97de0b327331ea7c295cb2d42ba96f47d13"
            and layout["root"] == dialog["root"] == soundtrack["root"] == "38e51a5494abb1b49d61d36343cf9ec3"):
        raise ValueError("Different maps, dialog cohort or root")
    recordings = {}
    for key, stats in sorted(cases.items()):
        traffic = Counter(dict(stats["enter"])) + Counter(dict(stats["exit"]))
        matches = []
        for panel, predicted in layout["conditional_layouts_by_panel_id"].items():
            groups = predicted["party_alert_buttons"]
            ids = set(groups[0]+groups[1])
            hits = ids.intersection(traffic)
            if hits:
                matches.append((panel, len(hits), sum(traffic[c] for c in ids),
                                traffic[predicted["xp_hit_test"]]))
        if len(matches) != 1:
            raise ValueError("Multiple or absent candidate layouts")
        panel, count, hovers, xp = matches[0]
        if count < 9 or xp <= 0:
            raise ValueError("Insufficient independent landmarks")
        recordings[key] = dict(map=maps[key]["map"], assumed_panel=int(panel), observed_positions=count,
                               hover_events=hovers, xp_button_events=xp)
    return dict(root=layout["root"], recordings=recordings,
                hover_events=sum(r["hover_events"] for r in recordings.values()),
                source_control_ids_translated=0)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("layout","dialog","soundtrack","output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    report = combine(*(json.loads(path.read_bytes()) for path in (args.layout,args.dialog,args.soundtrack)))
    args.output.write_bytes((json.dumps(report,indent=2)+"\n").encode())
