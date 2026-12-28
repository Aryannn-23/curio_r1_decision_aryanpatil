"""Lets decide() play a whole house in the kit's simulator. It sees only what the simulator returns.

    python run_agent.py --agent round1/track2_decision/tests/agent.py      (from the kit folder)
"""
import json
import sys
from pathlib import Path

TRACK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TRACK / "starter"))
import decision  # noqa: E402

PRIOR = json.loads((TRACK / "prior_experiences.json").read_text())


class Agent:
    def reset(self, mission):
        self.mission, self.events, self.pending = mission, [], None
        self.sources, self.bad_format = [], 0

    def act(self, obs, detections):
        if self.pending:  # finish recording the previous action now that its result is known
            self.pending.update(outcome=obs["last_outcome"], arrived_at=obs["location_id"])
            self.events.append(self.pending)
        view = {**obs, "detections": detections}
        out = decision.decide(self.mission, view, PRIOR, self.events)
        action = out["action"]
        self.sources.append(out["source"])
        self.bad_format += bool(decision.check_format(action, view))
        self.pending = {"step": len(self.events) + 1, "location_id": obs["location_id"],
                        "action": action, "observed": [{"label": d["label"]} for d in detections]}
        for d in detections:
            if d["det_id"] == action.get("target"):
                self.pending["target_key"] = decision.key_of(d)
        return action
