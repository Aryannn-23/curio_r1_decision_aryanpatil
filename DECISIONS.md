# Decisions

Track: Decision (track 02)

## 28 December 2026

### 1. Two cups in view (revised twice the same day)
- **First choice:** look closer (INSPECT) before taking a photo, because we need to make sure we choose the right cup.
- **Second choice:** carry on with either cup unless a colour is specified. Reason for the change: in s6 both cups are fully visible, so looking closer costs a step and cannot show which cup was meant.
- **Final choice:** if no colour is specified, stop and ask which cup is meant. If a colour is specified, only a cup of that colour is acceptable.
- **Why:** a photo of the wrong cup is still wrong, and this matches decision 6, where unclear instructions stop the robot.
- **Still looks closer:** when the cup is partly hidden (decision 3), or when two cups of the named colour match.
- **Rejected:** always looking closer; photographing either cup.

### 2. An old tip disagrees with what just happened
- **Chose:** trust the failed move from this run and go another way.
- **Why:** the door is locked, so going north again is not possible, and trying costs an extra step.
- **Rejected:** following the earlier example and trying north again.

### 3. The cup is partly hidden
- **Chose:** look closer (INSPECT) before taking a photo.
- **Why:** the photo has to show the whole cup. Only a part of it is not enough.
- **Rejected:** taking the photo immediately to save a step.

### 4. When to give up
- **Chose:** stop searching when there are only just enough steps left to get back to the start.
- **Why:** steps have to be used wisely. If the robot goes too far with no steps left, it cannot return.
- **Rejected:** searching until every allowed room is checked, whatever the step count.

### 5. Every allowed room is checked and steps are left
- **Chose:** go back and look more closely at rooms it only glanced at. If nothing is found, report "not found".
- **Why:** there are steps left, so they can be used to search further.
- **Rejected:** stopping immediately and reporting "not found"; returning to the start straight away and then reporting.
- **Limit:** decision 4 still applies, so this extra search ends when only the steps needed to get back are left.

### 6. A restriction the parser does not recognise
- **Chose:** list it as unclear in `missing_or_ambiguous`, stop the robot, and ask for the instruction to be clarified.
- **Why:** we cannot carry on with unclear instructions. The robot needs to understand the task properly and give us the required output.
- **Rejected:** carrying on as if there were no restriction.

## Technical choices proposed by the AI agent
I reviewed and agreed to these on 28 December 2026.

### 7. Rules or a model
- **Chose:** plain rules.
- **Why:** every answer can be explained and repeated, and it needs no download.
- **Rejected:** a local model through Ollama (slower to set up, harder to explain).

### 8. How much to trust earlier houses
- **Chose:** a small points score, used only to rank doors that are already allowed.
- **Why:** those lessons come from other houses, so they should never override what was seen in this one.
- **Rejected:** copying the action from the most similar example.

### 9. Recognising the kitchen
- **Chose:** treat even a counter on its own as a sign of a kitchen.
- **Why:** skipping a safe room costs less than breaking the rule.
- **Rejected:** needing two or more kitchen objects.
