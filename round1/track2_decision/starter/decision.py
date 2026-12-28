"""Track 2 starter. Output checking and the LLM plumbing are done. The decisions are yours.

You may use rules only, a model only, or both. Keep decide()'s inputs and outputs for Round 2.
"""
import json
import re

ACTIONS = {
    "EXPLORE": [],
    "MOVE_TO_ADJACENT_LOCATION": ["direction"],
    "INSPECT": ["target"],
    "TAKE_PICTURE": ["target"],
    "RETURN": [],
    "STOP_AND_REPORT": ["report"],
}


# Words that begin a rule such as "without entering the kitchen".
RULE = re.compile(
    r"(?:without\s+(?:entering|going\s+into|going\s+in)"
    r"|(?:do\s+not|don't|never)\s+(?:enter|go\s+into|go\s+in)"
    r"|avoid(?:ing)?|stay\s+out\s+of)\s+"
    r"((?:the\s+)?\w+(?:\s+room)?(?:\s*(?:,|and|or)\s*(?:the\s+)?\w+(?:\s+room)?)*)"
)
PLACES = ["living room", "dining room", "kitchen", "bedroom", "bathroom",
          "hallway", "study", "office", "garage", "pantry", "laundry"]

COLOURS = r"\b(?:red|green|blue|white|black|yellow|grey|brown|orange|pink)\b"

# Words that suggest a restriction, even if the exact phrase is unfamiliar.
WARNING = re.compile(r"\b(?:not|don't|never|no|without|avoid|avoiding|except"
                     r"|away from|clear of|stay out|off limits|off-limits|forbidden)\b")
NO_RETURN = r"\b(?:do not|don't|no need to)\s+(?:return|come back|go back)\b"


def parse_mission(instruction):
    """Turn an English instruction into a small dictionary of facts."""
    text = " ".join(instruction.lower().replace("\u2019", "'").split())
    missing = []

    # 1. Constraints: find each rule phrase, then the places it names.
    constraints = []
    leftover = re.sub(NO_RETURN, " ", text)  # text not yet understood
    for match in RULE.finditer(text):
        if any(place in match.group(1) for place in PLACES):
            leftover = leftover.replace(match.group(0), " ")
        for place in PLACES:
            rule = f"do not enter {place}"
            if place in match.group(1) and rule not in constraints:
                constraints.append(rule)

    # Anything left that still sounds like a rule is listed, never ignored.
    for part in re.split(r"[,.;!?]|\band\b|\bthen\b|\bbut\b", leftover):
        if WARNING.search(part):
            missing.append("unclear restriction: " + " ".join(part.split()))

    # 2. Goal: the words after "find", up to the next instruction.
    goal = None
    found = re.search(
        r"\b(?:find|locate|look for|search for)\s+(.+?)"
        r"(?=\s*(?:[,.;!?]|$|\band\b|\bthen\b|\bbut\b|\bwithout\b"
        r"|\bdo not\b|\bdon't\b|\bavoid))", text)
    if not found:  # e.g. "Photograph the cup next to the saucer."
        found = re.search(
            r"\b(?:photograph|(?:take|get) a (?:photo|picture) of)\s+(?!it\b)(.+?)"
            r"(?=\s*(?:[,.;!?]|$|\band\b|\bthen\b|\bbut\b|\bwithout\b"
            r"|\bdo not\b|\bdon't\b|\bavoid))", text)
    if found:
        goal = "find " + re.sub(r"\b(?:the|a|an)\s+", "", found.group(1))
        if not re.search(r"next to|beside|near| on | in |" + COLOURS, goal):
            missing.append(f"which {goal[5:]}, if there is more than one")
    else:
        missing.append("what to find")

    # 3. Evidence: is a photo asked for?
    evidence = None
    if re.search(r"\b(?:photo|photograph|picture)\b", text):
        evidence = "photo"
    else:
        missing.append("whether a photo is needed")

    # 4. Finish: what to do at the end.
    finish = None
    if re.search(NO_RETURN, text):
        finish = "stop where it is"
    elif re.search(r"\b(?:return|come back|go back)\b", text):
        finish = "return to start"
    else:
        missing.append("whether to return to start")

    return {"goal": goal, "required_evidence": evidence,
            "constraints": constraints, "finish": finish,
            "missing_or_ambiguous": missing}


# ---------------------------------------------------------------- settings
# Objects that give a room away when seen through a doorway (exp_022 for the kitchen).
ROOM_CUES = {
    "kitchen": {"fridge", "stove", "sink", "oven", "counter"},
    "bedroom": {"bed", "wardrobe"},
    "bathroom": {"toilet", "bathtub", "shower"},
    "living room": {"sofa", "tv"},
    "dining room": {"dining_table"},
}
ENTRANCE_CUES = {"shoe_rack"}  # exp_015: a run starts at the entrance, so it is already seen
HIDING_SPOTS = {"desk", "lamp", "shelf", "bookshelf", "box", "sofa"}  # exp_008: a lamp hid a cup
LOOKALIKES = {"cup": {"mug"}}  # exp_019: the detector called a cup a mug
UNKNOWN_ROUTE_RESERVE = 5  # steps kept for getting home when the route is not in memory
USE_FAILURE_CHECK = True  # the ablation test turns this off
OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}


# ---------------------------------------------------------------- reading this run's memory
def summarise_run(memory, here):
    """Turn the event list into facts: rooms entered, routes walked, failures, photos."""
    run = {"visited": {here}, "links": {}, "failed": set(), "glimpses": {}, "seen": {},
           "inspected": set(), "photo": False, "all_explored": False, "start": None,
           "notes": [e["note"] for e in memory if "note" in e]}
    events = [e for e in memory if "action" in e]

    for note in run["notes"]:  # some cases use plain sentences
        listed = re.search(r"visited ([^.]*)", note, re.I)
        if listed:
            rooms = re.findall(r"\b[A-Z]\d+\b", listed.group(1))
            run["visited"].update(rooms)
            run["start"] = run["start"] or (rooms[0] if rooms else None)
        if re.search(r"every doorway explored", note, re.I):
            run["all_explored"] = True
        if re.search(r"(?<!not )photographed", note, re.I):
            run["photo"] = True

    for i, event in enumerate(events):
        room, action, outcome = event["location_id"], event["action"], event["outcome"]
        if isinstance(outcome, str):
            outcome = {"status": outcome, "reason": event.get("reason")}
        worked, name = outcome["status"] == "success", action["action"]
        run["visited"].add(room)
        if event.get("observed"):
            run["seen"][room] = [o["label"] for o in event["observed"]]
        if not worked:
            run["failed"].add((room, name, action.get("direction") or action.get("target")))
        elif name == "MOVE_TO_ADJACENT_LOCATION":
            arrived = event.get("arrived_at") or (
                events[i + 1]["location_id"] if i + 1 < len(events) else here)
            way = action["direction"]
            run["links"].setdefault(room, {})[way] = arrived
            run["links"].setdefault(arrived, {})[OPPOSITE[way]] = room
            run["failed"].discard((room, name, way))  # the door opened later
        elif name == "EXPLORE":
            run["glimpses"][room] = outcome.get("glimpses", {})
        elif name == "INSPECT":
            run["inspected"].add((room, event.get("target_key") or action["target"]))
        elif name == "TAKE_PICTURE":
            run["photo"] = True
    if events and events[0].get("step") == 1:
        run["start"] = events[0]["location_id"]
    return run


def route(run, origin, goal):
    """Shortest list of directions using only doors already walked through (None if unknown)."""
    queue, seen = [(origin, [])], {origin}
    while queue:
        room, path = queue.pop(0)
        if room == goal:
            return path
        for way, neighbour in run["links"].get(room, {}).items():
            if neighbour not in seen:
                seen.add(neighbour)
                queue.append((neighbour, path + [way]))
    return None


def steps_home(run, here):
    path = route(run, here, run["start"]) if run["start"] else None
    return UNKNOWN_ROUTE_RESERVE if path is None else len(path)


# ---------------------------------------------------------------- reading the observation
def exits_of(observation):
    return [e if isinstance(e, str) else e["direction"] for e in observation.get("exits", [])]


def glimpses_of(observation, run):
    """What was seen through each doorway. {} means the robot has not looked yet."""
    last = observation.get("last_outcome") or {}
    return (observation.get("glimpses") or last.get("glimpses")
            or run["glimpses"].get(observation["location_id"]) or {})


def forbidden_reason(direction, glimpses, detections, mission):
    """Why the room in this direction looks forbidden, or None."""
    for rule in mission["constraints"]:
        room = rule.replace("do not enter ", "")
        clues = ROOM_CUES.get(room, set()) & set(glimpses.get(direction, []))
        if clues:
            return f"{direction} looks like the {room} ({', '.join(sorted(clues))})"
        for det in detections:  # a sign counts only if it names the room AND a direction (exp_012)
            text = det.get("attributes", {}).get("text", "")
            if re.fullmatch(rf"\s*{room}\s*\({direction}\)\s*", text, re.I):
                return f"a sign says the {room} is {direction}"
    return None


def key_of(det):
    """A name for an object that lasts longer than a det_id, e.g. 'cup/red'."""
    colour = det.get("attributes", {}).get("color")
    return f"{det['label']}/{colour}" if colour else det["label"]


def was_inspected(det, run, here):
    return (here, key_of(det)) in run["inspected"] or (here, det["det_id"]) in run["inspected"]


def match_target(detections, goal):
    """Split what is visible into (clear matches, things worth a closer look)."""
    parts = re.match(r"find (.+?)(?: (next to|beside|near|on|in) (.+))?$", goal)
    words, relation, other = parts.group(1).split(), parts.group(2), parts.group(3)
    label, colours = words[-1], [w for w in words[:-1] if re.fullmatch(COLOURS, w)]
    labels = {d["det_id"]: d["label"] for d in detections}
    wanted = "on" if relation == "on" else "next_to"
    clear, unsure = [], []
    for det in detections:
        lookalike = det["label"] in LOOKALIKES.get(label, set())
        if det["label"] != label and not lookalike:
            continue
        if det.get("partially_visible"):
            unsure.append(det)
            continue
        if colours and det.get("attributes", {}).get("color") not in colours:
            continue
        if relation and relation != "in" and not any(
                r["type"] == wanted and labels.get(r["target"]) == other.split()[-1]
                for r in det.get("relations", [])):
            continue
        (unsure if lookalike else clear).append(det)
    return clear, unsure


# ---------------------------------------------------------------- using earlier houses
def score_direction(direction, glimpses, prior, label):
    """Earlier houses only give hints: points for an exit, plus the reasons."""
    seen = set(glimpses.get(direction, []))
    score, why = (0.5 if seen else 0.0), []
    if seen & ENTRANCE_CUES:
        score, why = -1.0, ["looks like the entrance (-1)"]
    for exp in prior:
        lesson = exp["lesson"].lower().replace(" ", "_")
        objects = set(exp["situation"]["visible"])
        shared = {o for o in seen if o in objects or o in lesson}
        worked = exp["outcome"] == "success"
        moved = exp["action"]["action"] == "MOVE_TO_ADJACENT_LOCATION"
        points = 0
        if worked and shared and label in lesson:
            points = 2  # the target was found near something visible that way
        elif worked and moved and (shared or exp["action"]["direction"] == direction):
            points = 1  # a useful route, from a similar room or in the same direction
        elif not worked and shared and not moved:
            points = -1  # that kind of place was a waste of steps
        if points:
            score += points
            why.append(f"{exp['id']} ({points:+d})")
    return score, why


# ---------------------------------------------------------------- choosing
def answer(action, reason, confidence, unknowns=(), source="rules"):
    return {"action": action, "reason": reason, "confidence": confidence,
            "unknowns": list(unknowns), "source": source}


def move(direction):
    return {"action": "MOVE_TO_ADJACENT_LOCATION", "direction": direction}


def stop(found, summary):
    return {"action": "STOP_AND_REPORT", "report": {"found": found, "summary": summary}}


def finish(mission, run, here, found, summary, unknowns=()):
    """Go back to the start first if the mission asks for it, then report."""
    away = here != run["start"]
    can_return = (here, "RETURN", None) not in run["failed"]
    known_or_photo = route(run, here, run["start"]) is not None if run["start"] else found
    if mission["finish"] == "return to start" and away and can_return and known_or_photo:
        return answer({"action": "RETURN"}, summary + " Returning to the start.", 0.9, unknowns)
    return answer(stop(found, summary), summary, 0.9 if found else 0.7, unknowns)


def propose(mission, observation, prior, run):
    """The rules, in order. The first one that applies wins."""
    here, detections = observation["location_id"], observation.get("detections", [])
    left, home = observation["actions_remaining"], steps_home(run, here)
    goal, open_questions = mission["goal"], list(mission["missing_or_ambiguous"])

    # 1. Never act on an instruction that was not understood (decision 6).
    unclear = [m for m in open_questions if m.startswith("unclear restriction")]
    if goal is None or unclear:
        problem = "; ".join(unclear) or "the instruction does not say what to find"
        return answer(stop(False, f"Stopped to ask for clarification: {problem}. "
                                  "Please reword the instruction and send it again."),
                      f"Not carrying on, because {problem}.", 0.8, open_questions)
    label = re.sub(r" (?:next to|beside|near|on|in) .*", "", goal).split()[-1]

    # 2. The photo is taken: finish.
    if run["photo"]:
        return finish(mission, run, here, True, f"The {goal[5:]} was photographed.", open_questions)

    # 3. Only the steps needed to get back are left (decision 4). One is for the report.
    if mission["finish"] != "stop where it is" and left <= home + 1:
        return finish(mission, run, here, False,
                      f"Not found: {left} steps left and about {home} needed to get back.",
                      open_questions + [f"where the {goal[5:]} is"])

    # 4. The target may be in view.
    clear, unsure = match_target(detections, goal)
    unsure = [d for d in unsure if not was_inspected(d, run, here)]
    if len(clear) > 1 and not re.search(COLOURS, goal):  # decision 1: ask, do not guess
        names = " or ".join(map(key_of, clear))
        return answer(stop(False, f"Stopped to ask for clarification: which {label} is meant, "
                                  f"{names}? No photo was taken."),
                      f"{len(clear)} objects match '{goal[5:]}' ({names}) and no colour was given. "
                      "A photo of the wrong one would not complete the mission.", 0.8,
                      open_questions + [f"which {label} is meant: {names}"])
    if len(clear) > 1 or (unsure and not clear):  # decision 3, or two cups of the named colour
        fresh = unsure or [d for d in clear if not was_inspected(d, run, here)]
        if fresh:
            det = fresh[0]
            if len(clear) > 1:
                why = (f"{len(clear)} objects match '{goal[5:]}' ({', '.join(map(key_of, clear))}). "
                       "Looking closer costs one step; a photo of the wrong one fails the mission.")
                ask = [f"which {label} is meant: " + " or ".join(map(key_of, clear))]
            else:
                hints = [e["id"] for e in prior if e["action"]["action"] == "INSPECT"
                         and e["outcome"] == "success"]
                why = (f"{det['det_id']} ({det['label']}) might be the target but is not clear yet. "
                       "Inspecting costs one step; moving on costs at least one step and "
                       "would leave this unanswered."
                       + (f" Looking closer worked before ({', '.join(hints)})." if hints else ""))
                ask = [f"whether {det['det_id']} is the {goal[5:]}"]
            return answer({"action": "INSPECT", "target": det["det_id"]}, why, 0.7,
                          open_questions + ask)
        names = " or ".join(map(key_of, clear))
        return finish(mission, run, here, False,
                      f"Unclear: {len(clear)} objects still match after inspecting ({names}).",
                      open_questions + [f"which {label} is meant: {names}"])
    if clear:
        return answer({"action": "TAKE_PICTURE", "target": clear[0]["det_id"]},
                      f"{clear[0]['det_id']} is clearly the {goal[5:]}.", 0.9, open_questions)

    # 5. Search. First look through the doors, then choose the most promising new room.
    ask = open_questions + [f"where the {goal[5:]} is"]
    if observation.get("note"):
        ask.append(f"what to make of this note: {observation['note']}")
    glimpses, links = glimpses_of(observation, run), run["links"].get(here, {})
    locked = [d for d in exits_of(observation)
              if USE_FAILURE_CHECK and (here, "MOVE_TO_ADJACENT_LOCATION", d) in run["failed"]]
    untried = [] if run["all_explored"] else [
        d for d in exits_of(observation) if d not in links and d not in locked]
    if untried and not glimpses:
        hints = [e["id"] for e in prior if e["action"]["action"] == "EXPLORE"
                 and e["outcome"] == "success"]
        return answer({"action": "EXPLORE"},
                      "Looking through the doors costs one step and shows which rooms are safe and useful."
                      + (f" It worked before ({', '.join(hints)})." if hints else ""), 0.8, ask)
    avoided = []
    for d in locked:  # decision 2: this run's failure beats an earlier success
        old = [e["id"] for e in prior if e["outcome"] == "success" and e["action"] == move(d)]
        avoided.append(f"{d} failed earlier in this run" + (
            f", which outweighs {', '.join(old)} from earlier houses" if old else ""))
    options = []
    for d in untried:
        bad = forbidden_reason(d, glimpses, detections, mission)
        if bad:
            avoided.append(bad)
        else:
            options.append((score_direction(d, glimpses, prior, label), d))
    if options:
        (score, why), best = max(options, key=lambda o: o[0][0])
        reason = f"{best} is the most promising new room"
        reason += f" (sees {', '.join(glimpses[best])})" if glimpses.get(best) else ""
        reason += f". Hints from earlier houses: {', '.join(why)}" if why else ""
        reason += f". Avoided: {'; '.join(avoided)}" if avoided else ""
        return answer(move(best), reason + ".", min(0.8, 0.4 + 0.1 * max(score, 0)), ask)

    # 6. Nothing new here: walk back to the nearest room with an untried door.
    trips = []
    for room, views in run["glimpses"].items():
        for d in views:
            if (room != here and d not in run["links"].get(room, {})
                    and (room, "MOVE_TO_ADJACENT_LOCATION", d) not in run["failed"]
                    and not forbidden_reason(d, views, [], mission)):
                trips.append((route(run, here, room), f"{room} still has an untried door ({d})"))
    # 7. Every allowed room is entered: look closer at places only glanced at (decision 5).
    if not any(path for path, _ in trips):
        for det in detections:
            if det["label"] in HIDING_SPOTS and not was_inspected(det, run, here):
                return answer({"action": "INSPECT", "target": det["det_id"]},
                              f"Every allowed room was entered and {left} steps are left, so look "
                              f"closer at the {det['label']}, which could hide something.", 0.4, ask)
        for room, labels in run["seen"].items():
            for item in labels:
                if (room != here and item in HIDING_SPOTS and not any(
                        r == room and k.split("/")[0] == item for r, k in run["inspected"])):
                    trips.append((route(run, here, room), f"the {item} in {room} was only glanced at"))
    trips = [t for t in trips if t[0]]
    if trips:
        path, why = min(trips, key=lambda t: len(t[0]))
        return answer(move(path[0]), f"Nothing new here, but {why}. Walking back.", 0.5, ask)

    summary = f"Not found: every room the robot could enter was checked and no {goal[5:]} was seen."
    skipped = avoided + [f"{rule[13:]} (not allowed)" for rule in mission["constraints"]]
    if skipped:
        summary += f" Not checked: {'; '.join(skipped)}."
    if run["notes"]:
        summary += " Known from this run: " + " ".join(run["notes"])
    return finish(mission, run, here, False, summary, ask)


def decide(instruction, current_observation, prior_experiences, current_run_memory):
    """Read the mission, propose one action, check it, and fall back if the check fails."""
    mission = parse_mission(instruction)
    run = summarise_run(current_run_memory, current_observation["location_id"])
    choice = propose(mission, current_observation, prior_experiences, run)
    problems = (check_format(choice["action"], current_observation)
                + check_rules(choice["action"], current_observation, mission, current_run_memory))
    if problems:
        backup = finish(mission, run, current_observation["location_id"], run["photo"],
                        f"Rejected {choice['action']['action']}: {'; '.join(problems)}.",
                        choice["unknowns"])
        return {**backup, "source": "fallback", "confidence": 0.3}
    return choice


def check_format(action, observation):
    """Plumbing check: is this a real action with valid arguments? Returns a list of problems (empty = ok).
    Constraint and safety checks (kitchen, repeated failures, budget) are yours to add in check_rules()."""
    problems = []
    if not isinstance(action, dict) or action.get("action") not in ACTIONS:
        return [f"unknown action: {action!r}"]
    for arg in ACTIONS[action["action"]]:
        if arg not in action:
            problems.append(f"missing argument '{arg}'")
    if action["action"] == "MOVE_TO_ADJACENT_LOCATION":
        exits = [e if isinstance(e, str) else e["direction"] for e in observation.get("exits", [])]
        if action.get("direction") not in exits:
            problems.append(f"no doorway to the {action.get('direction')}")
    if action["action"] in ("INSPECT", "TAKE_PICTURE"):
        ids = {d["det_id"] for d in observation.get("detections", [])}
        if action.get("target") not in ids:
            problems.append(f"target {action.get('target')} is not in the current detections")
    return problems


def check_rules(action, observation, mission, current_run_memory):
    """Safety layer: a separate check on whatever was proposed. Empty list = allowed."""
    here, name = observation["location_id"], action["action"]
    run = summarise_run(current_run_memory, here)
    if name in ("RETURN", "STOP_AND_REPORT"):
        return []  # the safe ways to end
    problems, cost_home = [], steps_home(run, here)
    what = action.get("direction") or action.get("target")

    if USE_FAILURE_CHECK and (here, name, what) in run["failed"]:
        problems.append(f"{name} {what} already failed here in this run")

    if name == "MOVE_TO_ADJACENT_LOCATION":
        glimpses = glimpses_of(observation, run)
        bad = forbidden_reason(what, glimpses, observation.get("detections", []), mission)
        if bad:
            problems.append(bad)
        known = run["links"].get(here, {}).get(what)
        if mission["constraints"] and what not in glimpses and not known:
            problems.append(f"have not looked {what} yet, so it could be a forbidden room")
        if run["start"]:
            path = route(run, known, run["start"]) if known else None
            cost_home = len(path) if path is not None else cost_home + 1

    if name == "TAKE_PICTURE" and mission["goal"]:
        clear, _ = match_target(observation.get("detections", []), mission["goal"])
        if what not in [d["det_id"] for d in clear]:
            problems.append(f"{what} is not confirmed as the {mission['goal'][5:]}")

    if mission["finish"] != "stop where it is":
        if observation["actions_remaining"] - 1 < cost_home + 1:  # +1 for the report
            problems.append("not enough steps would be left to get back")
    return problems


def parse_json(text):
    """Pull the first JSON object out of a model reply. Returns None if there isn't one."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
