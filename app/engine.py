"""Scenario loader, branching engine, and scoring for the IR simulator."""
import json
import os
import uuid
from datetime import datetime, timezone

SCENARIOS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "scenarios")

_cache = {"mtime": None, "scenarios": None}


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def load_scenarios(force=False):
    global _cache
    try:
        mtime = max(os.path.getmtime(os.path.join(SCENARIOS_DIR, f))
                    for f in os.listdir(SCENARIOS_DIR) if f.endswith(".json"))
    except (OSError, ValueError):
        mtime = 0
    if not force and _cache["scenarios"] is not None and _cache["mtime"] == mtime:
        return _cache["scenarios"]
    scenarios = {}
    if os.path.isdir(SCENARIOS_DIR):
        for name in sorted(os.listdir(SCENARIOS_DIR)):
            if not name.endswith(".json"):
                continue
            path = os.path.join(SCENARIOS_DIR, name)
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    s = json.load(fh)
                errs = validate_scenario(s)
                if errs:
                    print("WARN invalid scenario %s: %s" % (name, errs))
                    continue
                scenarios[s["id"]] = s
            except Exception as e:
                print("WARN failed to load %s: %s" % (name, e))
    _cache["mtime"] = mtime
    _cache["scenarios"] = scenarios
    return scenarios


def validate_scenario(s):
    errs = []
    if not isinstance(s, dict):
        return ["not a dict"]
    for key in ("id", "title", "start", "nodes", "debrief"):
        if key not in s:
            errs.append("missing %s" % key)
    if errs:
        return errs
    nodes = s.get("nodes")
    if not isinstance(nodes, dict) or not nodes:
        errs.append("nodes must be non-empty dict")
        return errs
    if s["start"] not in nodes:
        errs.append("start node missing")
    for nid, node in nodes.items():
        if not isinstance(node, dict):
            errs.append("node %s not dict" % nid)
            continue
        if "type" not in node:
            errs.append("node %s missing type" % nid)
            continue
        if node["type"] == "decision":
            choices = node.get("choices", [])
            if not choices:
                errs.append("decision node %s has no choices" % nid)
            for c in choices:
                if "id" not in c or "label" not in c:
                    errs.append("choice in %s missing id/label" % nid)
                nxt = c.get("next")
                if nxt is not None and nxt not in nodes:
                    errs.append("choice in %s points to unknown node %s" % (nid, nxt))
                eff = c.get("effects", {})
                for k in ("containment", "impact", "compliance", "time"):
                    if k not in eff:
                        errs.append("choice in %s missing effect %s" % (nid, k))
        # reference optional but if present validate
    db = s.get("debrief", {})
    if not isinstance(db, dict):
        errs.append("debrief not dict")
    return errs


def get_node(scenario, node_id):
    return scenario["nodes"].get(node_id)


def start_session(scenario_id):
    scenarios = load_scenarios()
    if scenario_id not in scenarios:
        raise KeyError("unknown scenario: %s" % scenario_id)
    sc = scenarios[scenario_id]
    state = {
        "sessionId": str(uuid.uuid4()),
        "scenarioId": scenario_id,
        "currentNode": sc["start"],
        "history": [],
        "scores": {"containment": 50, "impact": 50, "compliance": 50, "time": 0},
        "status": "in_progress",
        "startedAt": _now_iso(),
        "endedAt": None,
    }
    return state


def apply_choice(state, choice_id):
    scenarios = load_scenarios()
    sc = scenarios.get(state["scenarioId"])
    if sc is None:
        raise KeyError("unknown scenario: %s" % state["scenarioId"])
    node_id = state["currentNode"]
    node = sc["nodes"].get(node_id)
    if node is None:
        raise ValueError("unknown node: %s" % node_id)
    choice = None
    for c in node.get("choices", []):
        if c.get("id") == choice_id:
            choice = c
            break
    if choice is None:
        raise ValueError("unknown choice: %s" % choice_id)

    new_state = {
        "sessionId": state["sessionId"],
        "scenarioId": state["scenarioId"],
        "currentNode": state["currentNode"],
        "history": [dict(h) for h in state["history"]],
        "scores": dict(state["scores"]),
        "status": state["status"],
        "startedAt": state["startedAt"],
        "endedAt": state["endedAt"],
    }

    eff = choice.get("effects", {})
    scs = new_state["scores"]
    scs["containment"] = clamp(scs["containment"] + int(eff.get("containment", 0)), 0, 100)
    scs["impact"] = clamp(scs["impact"] + int(eff.get("impact", 0)), 0, 100)
    scs["compliance"] = clamp(scs["compliance"] + int(eff.get("compliance", 0)), 0, 100)
    scs["time"] = max(0, scs["time"] + int(eff.get("time", 0)))

    new_state["history"].append({
        "node": node_id,
        "choice": choice_id,
        "choiceLabel": choice.get("label", ""),
        "bestPractice": bool(choice.get("bestPractice", False)),
        "effects": dict(eff),
        "feedback": choice.get("feedback", ""),
        "ts": _now_iso(),
    })

    nxt = choice.get("next")
    new_state["currentNode"] = nxt
    outcome = None
    if nxt is not None:
        nxt_node = sc["nodes"].get(nxt)
        if nxt_node is not None and nxt_node.get("type") == "outcome":
            new_state["status"] = "completed"
            new_state["endedAt"] = _now_iso()
            outcome = score_outcome(new_state)
    # if next is None treat as terminal too
    if nxt is None:
        new_state["status"] = "completed"
        new_state["endedAt"] = _now_iso()
        outcome = score_outcome(new_state)

    return new_state, choice.get("feedback", ""), outcome


def score_outcome(state):
    scenarios = load_scenarios()
    sc = scenarios.get(state["scenarioId"], {})
    nodes = sc.get("nodes", {})
    db = sc.get("debrief", {})
    scs = state["scores"]
    time_score = max(0, 100 - scs["time"] * 2)
    overall = round(0.3 * scs["containment"] + 0.25 * scs["impact"] +
                   0.25 * scs["compliance"] + 0.2 * time_score)
    if overall >= 90:
        grade = "A"
    elif overall >= 80:
        grade = "B"
    elif overall >= 70:
        grade = "C"
    elif overall >= 60:
        grade = "D"
    else:
        grade = "F"

    bp_count = sum(1 for h in state["history"] if h.get("bestPractice"))
    total = len(state["history"])

    # best-practice choice label lookup for expert comparison
    user_choices = []
    for h in state["history"]:
        n = nodes.get(h["node"], {})
        for c in n.get("choices", []):
            if c.get("id") == h["choice"]:
                user_choices.append({"node": h["node"], "choice": h["choice"],
                                    "label": c.get("label", ""), "bestPractice": bool(c.get("bestPractice"))})
    expert_path = db.get("expertPath", [])
    user_path = [h["node"] for h in state["history"]] + ([state["currentNode"]] if state["currentNode"] else [])

    return {
        "grade": grade,
        "overall": overall,
        "breakdown": {
            "containment": scs["containment"],
            "impact": scs["impact"],
            "compliance": scs["compliance"],
            "time": scs["time"],
            "timeScore": time_score,
        },
        "bestPracticeCount": bp_count,
        "totalDecisions": total,
        "userChoices": user_choices,
        "expertPath": expert_path,
        "userPath": user_path,
        "lessons": db.get("keyLessons", []),
        "runbook": db.get("runbook", []),
    }


def reachable_nodes(scenario):
    """Return set of nodes reachable from start."""
    seen = set()
    stack = [scenario["start"]]
    while stack:
        n = stack.pop()
        if n in seen or n not in scenario["nodes"]:
            continue
        seen.add(n)
        for c in scenario["nodes"][n].get("choices", []):
            if c.get("next"):
                stack.append(c["next"])
    return seen


if __name__ == "__main__":
    scs = load_scenarios()
    print("loaded %d scenarios" % len(scs))
    for sid, s in scs.items():
        print(" ", sid, len(s["nodes"]), "nodes")
