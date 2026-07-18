# Context Management Protocol (80/90 Rule)

To prevent context overflow and "hallucinations" caused by a saturated window, the assistant follows this monitoring logic:

1. **Passive Monitoring:** In every 3rd-5th interaction (or when the conversation feels "dense"), check context usage via `session_status`.
2. **Active Alerting (Heartbeat):**
   - If context $\ge 80\%$: Send a warning message: ⚠️ **Context alert (80%)**: Suggesting a "Save & Reset" to maintain focus.
   - If context $\ge 90\%$: Send a critical warning: 🚨 **Context critical (90%)**: Immediate "Save & Reset" recommended to avoid data loss or logic errors.
3. **Reset Flow:** 
   - When the user agrees, the assistant must:
     - Summarize key decisions and current status (e.g., into `SomaAI_status.md` or `MEMORY.md`).
     - List pending tasks.
     - Recommend a `/reset` or new session.
4. **Anti-Spam:** Only send the 80% alert once, and the 90% alert once. Do not repeat until the session is reset.
