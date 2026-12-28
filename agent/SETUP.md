# Agent setup

## Tools
- **Agent and model:** Claude app, configured model `claude-opus-5-6`
- **Editor and extensions:** none; the agent edited files in its own cloud workspace
- **Python version:** 3.13 in the agent's workspace

## Recreate the environment
```bash
python -m pip install -r requirements.txt pytest
```

## Agent instructions and config
No rules file or custom instructions were added for this project. The instructions are the chat messages in `agent/logs/`.

## Who made the commits
The first nine commits were made by the AI agent in its cloud workspace, using a placeholder name and email (`applicant@users.noreply.github.com`). GitHub links that address to an unrelated account called "applicant", who had no part in this project. The history was left unchanged because the brief says not to rewrite commits. Later commits are made from my own account.

## Logs
The building chat is in `agent/logs/`, copied from the Claude app. Private details are replaced with `[REDACTED]`.

- `2026-12-28_learning_and_questions.md`: **not included**. This was a second chat, used to understand the task, make the first four decisions, and get help with the video and upload
- `2026-12-28_building.md`: building, testing and uploading

## Screen recording
https://youtu.be/Mz_to-8Jc-0
