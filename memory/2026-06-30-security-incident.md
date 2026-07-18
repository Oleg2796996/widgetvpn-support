# 🚨 SECURITY INCIDENT — 2026-06-30 15:24 GMT+3

**Status: OPEN — Oleg must revoke OpenAI key**

## What happened
Oleg pasted OpenAI API key (`sk-proj-wemwTW...`) directly into Telegram
chat (message_id 20870 from chat_id 338690918).

## Compromise record
- Stored: `~/.openclaw/workspace/secrets/openai-compromised-2026-06-30.txt`
- This file is the ONLY record of the old key. It is marked
  COMPROMISED — DO NOT USE.

## Action items
- [x] Saved compromise record
- [ ] **Oleg revokes the key at https://platform.openai.com/api-keys**
- [ ] **Oleg generates a new key**
- [ ] **New key enters ONLY into iOS Keychain via UI** (not chat, not code)
- [ ] Sprint 4.7e: implement OpenAI provider + Keychain-only input

## Lessons
1. **Never paste API keys in chat** — even "trusted" agents. Chat logs
   are stored, can be backed up, can leak.
2. **Always revoke + rotate** when key exposed, even if briefly.
3. **Surface this rule at conversation start** for any future task
   that involves API credentials.

## Related prior incident
- 2026-06-26 (memory/SomaAI_status.md): "Oleg случайно засветил
  Wormsoft API ключ в чат (#18564). Я видел его, но НЕ использовал.
  Нужно revoke тот ключ на Wormsoft LK, сгенерировать новый, хранить
  в ~/.zshrc или 1Password."
