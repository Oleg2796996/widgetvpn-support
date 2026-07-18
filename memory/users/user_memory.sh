#!/bin/bash
# User memory management helper
# Usage: ./user_memory.sh <action> <sender_id> [content]
# Actions: get, append, search

ACTION="$1"
SENDER_ID="$2"
CONTENT="$3"

# Sanitize sender_id (only allow alphanumeric and underscore)
SENDER_ID=$(echo "$SENDER_ID" | tr -cd 'a-zA-Z0-9_')
MEMORY_FILE="/home/oleg/.openclaw/workspace/memory/users/${SENDER_ID}.md"

case "$ACTION" in
    get)
        if [ -f "$MEMORY_FILE" ]; then
            cat "$MEMORY_FILE"
        else
            echo "# User Memory — $SENDER_ID\n\n(No memory yet)"
        fi
        ;;
    append)
        if [ -f "$MEMORY_FILE" ]; then
            echo "" >> "$MEMORY_FILE"
        else
            echo "# User Memory — $SENDER_ID\n" > "$MEMORY_FILE"
        fi
        echo "$CONTENT" >> "$MEMORY_FILE"
        ;;
    search)
        if [ -f "$MEMORY_FILE" ]; then
            grep -i "$CONTENT" "$MEMORY_FILE" 2>/dev/null || echo "No matches"
        else
            echo "No memory file for $SENDER_ID"
        fi
        ;;
    *)
        echo "Unknown action: $ACTION"
        ;;
esac