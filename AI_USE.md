# AI use

| agent and model | what I used it for | which files / parts |
|---|---|---|
| Claude (configured model: `claude-opus-5-6`) | explaining the task, writing the code and tests, running them, drafting the documents | `decision.py`, everything in `tests/`, first drafts of all `.md` files |

**How I split the work before handing it to the agent:** I told the agent about the task and what needed to be done. It helped me with the task and explained the steps to me. There were some decisions to be made during this process, and I made them. The agent then continued the work according to my choices, which are in `DECISIONS.md`.

**One thing the agent got wrong, and how I caught it:** The s6 case, where two cups are visible. The robot first looked closer at the cups, following my original rule, but both were already fully visible, so that could not show which cup was meant. The agent pointed this out after building it. I first said either cup was fine unless a colour was given. After the agent raised the risk of photographing the wrong cup, I decided the robot should ask about the colour.

The agent also made a mistake in s3. North was locked, so the robot had to take a different path, but the first version went back towards the entrance instead of west. The agent's test, with the right answer written beforehand, caught this and the agent fixed it.

**One part I wrote or rewrote fully myself, and why:** None of the code. The AI agent wrote it. My part was deciding what the robot should do when it gets stuck on a decision, and answering the agent's design questions with my reasons.

**Mock or real model:** neither. The robot uses rules only.
