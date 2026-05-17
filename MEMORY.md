# MEMORY.md

- Human: Олег (@o_konovalov), timezone Europe/Moscow.
- Main setup: Telegram is connected and approved; current direct-chat channel works.
- Windows/HP machine is reachable over SSH from Mac using key auth.
- HP has WSL/Ubuntu; `tmux` is installed and usable.
- Aider is installed in WSL on HP and should be run from the workspace or a git repo.
- Wormsoft OpenAI-compatible endpoint is used via `OPENAI_BASE_URL=https://ai.wormsoft.ru/api/gpt`.
- Use Wormsoft aliases, not raw model names. Prefer `wormsoft/code/medium` for coding tasks.
- Keep secrets out of memory files; store them in `secrets.env`.
- Prefer concise, direct help and practical step-by-step instructions.
