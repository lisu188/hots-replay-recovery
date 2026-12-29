"""Trace compressed commands to their recorded operands and account for every omitted input once."""
from collections import Counter
import json

from fire_records_98858 import commands, source_descriptor, FAMILY
from literal_inputs_98785 import check

FORM = ("m_cmdFlags", "m_abil", "m_vector", "m_otherUnit", "m_unitGroup")
COLUMNS = ["issue", "last_full_source", "accepted_form_source", "paired_target", "last_selection",
           "source_sequence", "later_updates_and_release", "omission"]
REPRESENTED = {"parent", "order", "merged", "follower"}


def compact(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"))+"\n").encode()


def source_key(row):
    return row["_userid"]["m_userId"], source_descriptor(row)


def provenance(case):
    source, parent = case["source"], case["parent"]
    rows, mapping = case["rows"], case["mapping"]
    fates = [case["names"][i] for i in case["fate"]]
    check(len(mapping) == len(source) == len(fates), "Trace length differs from source")
    forms = {}
    for i in sorted(parent):
        if parent[i]["_eventid"] == 27:
            first = forms.setdefault(source_key(source[i]), i)
            check(all(parent[i][k] == parent[first][k] for k in FORM), "Multiple destination forms")
    latest = {}
    selections = {}
    for i, event in enumerate(source):
        user, kind = event["_userid"]["m_userId"], event["_eventid"]
        if kind == 28:
            check(event["m_controlGroupId"] == 10, "Other selection bank")
            latest[user] = i
        if kind in (25, 29, 101, 102):
            latest.pop(user, None)
        if kind in (27, 103):
            selections[i] = latest.get(user)

    trace, covered, excluded = [], set(), {}
    claims = Counter()
    for c in commands(source):
        issue = c.issue
        chosen, matched = selections[issue], forms.get(source_key(source[c.template]))
        assigned = mapping[issue] is not None
        ordinary = issue == c.template
        missing = None if assigned else "original_order" if ordinary else fates[issue]
        row_ids = ([c.target] if c.target is not None else []) + [issue] + c.followers
        check(len(row_ids) == len(set(row_ids)) and covered.isdisjoint(row_ids), "Duplicate command member")
        covered.update(row_ids)
        if c.target is not None:
            check(mapping[c.target] == mapping[issue], "Split a paired target from its fire event")
        if assigned and not ordinary:
            check(matched is not None and chosen is not None and chosen in parent, "Missing form or selection")
            converted = rows[mapping[issue]]
            check(converted["_eventid"] == 27 and converted["m_sequence"] == c.key and
                  all(converted[k] == parent[matched][k] for k in FORM), "Different descriptor witness")
            claims["translated_fire_issues"] += 1
        for i in row_ids:
            if mapping[i] is not None:
                check(assigned, "Update without a represented command")
                continue
            if fates[i] == "no_target_object":
                check(assigned and i in c.followers, "Invalid release")
                continue
            if assigned:
                check(i in c.followers and fates[i] == "unit_target", "Unexpected missing update")
                excluded[i] = "follower_target"
            else:
                excluded[i] = missing
        trace.append([issue, c.template, matched, c.target, chosen, c.key, c.followers, missing])
    check(covered == {i for i, e in enumerate(source) if e["_eventid"] in FAMILY}, "Missing command member")
    for i, row in enumerate(source):
        check((mapping[i] is not None) == (fates[i] in REPRESENTED), "Trace disagrees with fate")
        if i not in covered and mapping[i] is None:
            check(fates[i] == "not_a_command", "Unexpected outside event")
            excluded[i] = "event_%d" % row["_eventid"]
        check((i in excluded) == (mapping[i] is None and fates[i] != "no_target_object"),
              "Unexplained omission")
    claims["issued_commands"] = len(trace)
    claims["covered_command_records"] = len(covered)
    claims["unresolved"] = len(excluded)
    claims["represented"] = len(mapping)-mapping.count(None)
    claims["no_target_object"] = fates.count("no_target_object")
    report = dict(counts=dict(claims), unresolved_by_cause=dict(Counter(excluded.values())))
    data = dict(columns=COLUMNS, commands=trace, unresolved=[[i, excluded[i]] for i in sorted(excluded)])
    return compact(data), report
