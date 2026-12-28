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


def decide(instruction, current_observation, prior_experiences, current_run_memory):
    """-> {"action": {...}, "reason": str, "confidence": float, "unknowns": [str, ...], "source": "llm"|"rules"|"fallback"}
    unknowns: what you still don't know that matters, e.g. "whether a saucer is next to d1"."""
    raise NotImplementedError("decide")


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
    """Your safety layer. Return a list of problems. Ideas: kitchen cues, repeated failures, low budget."""
    raise NotImplementedError("check_rules")


def parse_json(text):
    """Pull the first JSON object out of a model reply. Returns None if there isn't one."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
