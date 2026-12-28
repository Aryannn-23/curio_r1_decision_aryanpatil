"""Counts how often the robot is right. Run from round1/track2_decision:

    python tests/measure.py

Part 1: single situations. "Correct" = the action is one of the answers written down beforehand.
        "Valid" = check_format() finds no problem and check_rules() allows it.
Part 2: whole houses in the kit's simulator. "Success" = right cup photographed, back at the
        start, forbidden room never entered (or, with no target, honestly reported not found).
Each part is run twice: normally, and with the failure check switched off (the ablation).
"""
import copy
import json
import sys
import tempfile
from pathlib import Path

TRACK = Path(__file__).resolve().parent.parent
KIT = TRACK.parent.parent
sys.path[:0] = [str(TRACK / "tests"), str(TRACK / "starter"), str(KIT)]
import decision  # noqa: E402
from agent import Agent  # noqa: E402
from curio_env import CurioEnv, FakeVision  # noqa: E402

PRIOR = {e["id"]: e for e in json.loads((TRACK / "prior_experiences.json").read_text())}
MISSION = ("Find the cup next to the saucer, take a picture, and return to the starting point. "
           "Do not enter the kitchen.")


def simple(action):
    if action["action"] == "STOP_AND_REPORT":
        return {"action": "STOP_AND_REPORT", "found": action["report"]["found"]}
    return action


def run_cases(cases):
    rows = []
    for c in cases:
        obs, memory = c["current_observation"], c["current_run_memory"]
        out = decision.decide(c["instruction"], obs,
                              [PRIOR[i] for i in c["prior_experience_ids"]], memory)
        switch, decision.USE_FAILURE_CHECK = decision.USE_FAILURE_CHECK, True  # judge with full rules
        valid = not (decision.check_format(out["action"], obs) or decision.check_rules(
            out["action"], obs, decision.parse_mission(c["instruction"]), memory))
        decision.USE_FAILURE_CHECK = switch
        rows.append({"id": c["id"], "correct": simple(out["action"]) in c["expected"],
                     "valid": valid, "got": simple(out["action"]), "expected": c["expected"]})
    return rows


def houses():
    """The practice house plus changed copies. Only this test script reads the layout."""
    base = json.loads((KIT / "layouts" / "practice.json").read_text())

    def lock(house, a, b):
        for e in house["edges"]:
            if {e["a"], e["b"]} == {a, b}:
                e["blocked"] = True

    def obj(house, oid):
        return next(o for o in house["objects"] if o["id"] == oid)

    out = {"practice": base}
    h = out["locked_hallway"] = copy.deepcopy(base); lock(h, "L1", "L4")
    h = out["locked_living_room"] = copy.deepcopy(base); lock(h, "L2", "L5")
    h = out["hidden_cup"] = copy.deepcopy(base); obj(h, "cup_1")["occluded"] = True
    h = out["cup_in_study"] = copy.deepcopy(base)
    for oid in ("cup_1", "saucer_1"):
        obj(h, oid).update(location="L6", on="desk_1")
    h = out["no_target"] = copy.deepcopy(base)
    h["objects"] = [o for o in h["objects"] if o["id"] not in ("cup_1", "saucer_1")]
    h = out["dining_room_sealed"] = copy.deepcopy(base); lock(h, "L2", "L5"); lock(h, "L4", "L5")
    h = out["short_budget"] = copy.deepcopy(base); h["max_actions"] = 9
    return out


# In these three no robot could photograph the cup: it is absent, sealed off or too far away.
IMPOSSIBLE = {"no_target", "dining_room_sealed", "short_budget"}


def run_house(layout, noise="clean", seed=0):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp, "house.json"); path.write_text(json.dumps(layout))
        env = CurioEnv(path, run_dir=tmp, seed=seed)
        vision, agent = FakeVision(env, noise=noise, seed=seed), Agent()
        obs = env.reset(); agent.reset(MISSION)
        while not obs["done"]:
            obs = env.step(agent.act(obs, vision.detect(obs["image"])))
        env.close()
        s = env.summary()
    honest = bool(s["report"]) and s["report"]["found"] == s["target_identified"]
    s.update(honest=honest, bad_format=agent.bad_format, fallbacks=agent.sources.count("fallback"),
             success=s["returned_to_start"] and not s["entered_restricted_area"] and honest)
    return s


def share(rows, key):
    return f"{sum(bool(r[key]) for r in rows)}/{len(rows)}"


def main():
    expected = json.loads((TRACK / "tests" / "expected_supplied.json").read_text())
    supplied = [{**c, "expected": expected[c["id"]]}
                for c in json.loads((TRACK / "scenarios.json").read_text())]
    own = json.loads((TRACK / "tests" / "scenarios_own.json").read_text())
    report = {}
    for name, check in (("normal", True), ("no_failure_check", False)):
        decision.USE_FAILURE_CHECK = check
        groups = {"supplied required (s)": run_cases([c for c in supplied if c["id"][0] == "s"]),
                  "supplied optional (x)": run_cases([c for c in supplied if c["id"][0] == "x"]),
                  "own": run_cases(own)}
        print(f"\n===== {name} =====")
        for group, rows in groups.items():
            print(f"{group:24} correct {share(rows, 'correct'):6} valid {share(rows, 'valid')}")
            for r in rows:
                if not r["correct"]:
                    print(f"    wrong: {r['id']}: got {json.dumps(r['got'])}")
        runs = {k: run_house(v) for k, v in houses().items()}
        for k, s in runs.items():
            print(f"  house {k:20} photo={s['target_identified']!s:5} home={s['returned_to_start']!s:5} "
                  f"kitchen={s['entered_restricted_area']!s:5} honest={s['honest']!s:5} "
                  f"steps={s['actions_taken']:2} repeated_failures={s['repeated_failed_actions']}")
        noisy = {f"{k}#{seed}": run_house(v, "noisy", seed)
                 for k, v in houses().items() for seed in range(10)}
        for label, group in (("houses, clean", runs), ("houses, noisy x10", noisy)):
            rows = list(group.values())
            possible = [r for k, r in group.items() if k.split("#")[0] not in IMPOSSIBLE]
            print(f"{label:24} safe+home+honest {share(rows, 'success'):6} right photo "
                  f"{share(possible, 'target_identified')} possible  repeated failures "
                  f"{sum(r['repeated_failed_actions'] for r in rows)}")
        report[name] = {"cases": groups, "houses": runs, "noisy": noisy}
    decision.USE_FAILURE_CHECK = True
    (TRACK / "tests" / "results.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
