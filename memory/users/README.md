# Per-User Memory System

## How it works
- Each user has their own memory file: `memory/users/<sender_id>.md`
- When a message comes in, we extract `sender_id` from the trusted metadata
- All memory operations are scoped to the current user's file
- Users see their own memory context, not other users' data

## File naming
- Format: `memory/users/{sender_id}.md`
- Example: `memory/users/338690918.md` for Олег
- Safe: only alphanumerics and underscores in filename

## Memory operations
- `memory_search_user(query, senderId)` — search current user's memory
- `memory_get_user(senderId, from, lines)` — get lines from user's memory
- `memory_write_user(senderId, content)` — append to user's memory
- `memory_update_user(senderId, updates)` — update specific sections

## User context in messages
- The inbound metadata provides `sender_id` (trusted)
- Format: `{chat_id}` or `{provider}:{sender_id}`
- We use just the numeric sender_id for file naming