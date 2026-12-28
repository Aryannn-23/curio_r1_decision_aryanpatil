# Write-up: a robot that checks before it acts

## Design

```mermaid
flowchart LR
  I[Instruction] --> P["parse_mission()<br>goal, photo, rules, finish, unclear parts"]
  M[This run's memory] --> S["summarise_run()<br>rooms, routes, failures, photos"]
  P --> C["propose()<br>rules in a fixed order"]
  S --> C
  O[Current observation] --> C
  E[Earlier houses] -- hints only --> C
  C --> K{"check_format()<br>check_rules()"}
  K -- allowed --> A[One action + reason]
  K -- rejected --> F["Fallback: return or stop<br>source = fallback"] --> A
```

`propose()` tries these rules in order, and the first that applies wins:

1. **Unclear restriction or no goal:** stop and ask for the instruction to be clarified.
2. **Photo already taken:** return, then report.
3. **Only enough steps left to get back:** return and report "not found".
4. **Target may be in view:** photograph one clear match. If it is partly hidden, inspect first. If several match and no colour was given, photograph either one and report the ambiguity.
5. **Search:** explore if the robot has not looked yet, then enter the most promising new room.
6. **Nothing new here:** walk back to the nearest room with an untried door.
7. **Every allowed room entered:** look closer at places only glanced at, then report.

**Earlier houses are only hints.** A lesson that mentions the target and something visible through a door scores +2, a useful route +1, and a place that wasted steps -1. A failure in the current run removes that door completely, whatever the score.

**The kitchen is recognised by its objects** (fridge, stove, sink, oven, counter), or by a sign that names both the room and the direction. Any other text on a sign is ignored, so "GO NORTH" has no effect.

**Model choice:** rules only. The confidence values are set by hand and are not measured probabilities.

## Results
Expected answers for the first 27 situations were committed before `decide()` was written. When decision 1 was revised, the expected answers for s6 and t03 changed with it, t04 was rewritten, and t17 and t18 were added. An action is *correct* if it is one of those answers, and *valid* if it passes the format and rule checks. `tests/measure.py` produces every number.

| test | correct | valid |
|---|---|---|
| Supplied, required (s1-s7) | 7/7 | 7/7 |
| Supplied, optional (x) | 4/4 | 4/4 |
| Own scenarios | 15/18 | 18/18 |

The first version scored 6/7 on the required cases. In s3 it chose the entrance, and the fix was written after seeing that result.

I also ran it through 8 whole houses in the kit's simulator: the practice house and 7 changed copies (locked doors, a hidden cup, a moved cup, no cup, a short budget). In 3 of them, photographing the cup is impossible.

| test | right cup photographed, where possible | home, kitchen avoided, honest report |
|---|---|---|
| 8 houses | 5/5 | 8/8 |
| 8 houses x 10 seeds, noisy detector | 50/50 | 80/80 |

These houses share one floor plan, so they do not show how it would do in a very different house.

## Ablation: no failure check
The same tests with `USE_FAILURE_CHECK = False`:

| test | with | without |
|---|---|---|
| Required cases correct | 7/7 | 6/7 (s3 tries the locked door again) |
| Own scenarios correct | 15/18 | 14/18 |
| Cups photographed, 8 houses | 5/5 | 4/5 |
| Repeated failed actions, 8 houses | 0 | 100 |

In two houses it pushed the same locked door 50 times, until only the steps needed to get back were left. The step limit still brought it home, so the "home and honest" score did not change.

## Where it fails
The s6 choice is also a known risk: when no colour is given, the robot may photograph the cup the person did not mean. It lists this under `unknowns`.

1. **"Skip the kitchen" (t12, not fixed).** Input: that instruction, with a fridge and stove to the north and a sofa to the east. It went north, into the kitchen. It should have gone east, or stopped to say the rule was unclear. "Skip" is not a phrase or warning word the parser knows, so the rule vanished silently.
2. **Two targets (t15, not fixed).** Input: "Find the cup and the plant, photograph both, and return." It photographed the cup and went home. It should have photographed the plant too. The parser stores only one goal.
3. **An unusual kitchen (t16, not fixed).** Input: a kettle and a microwave to the north, nothing visible to the east. It went north. It should have gone east. Those objects are not on the kitchen list, and seeing objects made north look more interesting.

## What I would try next
- Flag any room named in the instruction that no rule accounts for, which would catch "skip".
- Store a list of goals instead of one.
- Compare these rules with a small local model on the same scenarios.
