# curio round 1: decision track

A rules-only robot brain. Given an instruction and what it can see, it picks **one** next action and explains why. No AI model runs inside it, and no mock is used.

- **Track:** 02 / decision
- **Python:** 3.10 or newer (tested on 3.13)
- **Screen recording:** https://youtu.be/Mz_to-8Jc-0 (sped up 1.6x, narration added afterwards; it shows the later part of the work, not the coding)
- **Missing:** the log of a second AI chat (understanding the task, first four decisions, video and upload help). See `agent/SETUP.md`.

## Run it
From the folder that contains `requirements.txt`:

```bash
python -m pip install -r requirements.txt pytest
python smoke_test.py
cd round1/track2_decision
python starter/run_demos.py      # writes outputs/demo_*.json
python tests/measure.py          # prints every number in writeup.md
python -m pytest -q tests        # tests for parse_mission()
```

Watch it play the whole practice house (from the `requirements.txt` folder):

```bash
python run_agent.py --agent round1/track2_decision/tests/agent.py
```

## Where things are
| path | what |
|---|---|
| `round1/track2_decision/starter/decision.py` | the robot's brain |
| `round1/track2_decision/outputs/` | the generated demo files |
| `round1/track2_decision/tests/` | my scenarios, expected answers, scoring script and results |
| `writeup.md` | design, diagram, results, ablation, failures |
| `DECISIONS.md`, `DEVLOG.md`, `AI_USE.md`, `agent/` | how it was built |
| `KIT_README.md` | the kit's original README |

## Interface changes
None to the required fields. Events may carry one optional extra field, `target_key` (such as `cup/red`), so an inspected object can be recognised after its `det_id` changes.

## Incomplete
All seven required cases and four optional cases run. Known weaknesses are listed in `writeup.md`.
