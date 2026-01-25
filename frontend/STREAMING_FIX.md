# Streaming Response Format Fix

## Issue Identified

The backend is sending SSE events in Python dict format with single quotes instead of proper JSON format:

**Backend sends:**
```
data: {'token': 'Hello'}
data: {'token': "! I'm your"}
data: {'token': ' CreatorVault Assistant,'}
```

**Expected JSON format:**
```
data: {"token": "Hello"}
data: {"token": "! I'm your"}
data: {"token": " CreatorVault Assistant,"}
```

Additionally, the first event sent is the complete user message object without an explicit event type:
```
data: {content: 'hello', id: '...', session_id: '...', role: 'user', ...}
```

## Root Cause

1. **JSON Parsing Failure**: JavaScript's `JSON.parse()` requires double quotes for property names and string values. Python dict format uses single quotes.

2. **Missing Event Types**: Some events don't have an explicit `event` or `type` field, requiring inference from the data structure.

## Solution Implemented

### 1. Multi-Stage Parsing Strategy

```typescript
try {
  // First try parsing as proper JSON
  const event = JSON.parse(data);
  handleStreamEvent(event);
} catch (e) {
  // Try to convert Python dict format to JavaScript object
  try {
    const sanitized = data
      .replace(/None/g, 'null')
      .replace(/True/g, 'true')
      .replace(/False/g, 'false');
    
    // Use Function constructor (safer than eval)
    const event = new Function('return ' + sanitized)();
    handleStreamEvent(event);
  } catch (pythonError) {
    // Last resort: regex extraction for token
    if (data.includes("token")) {
      const tokenMatch = data.match(/token['":\s]+([^'",}]+)/);
      if (tokenMatch && tokenMatch[1]) {
        handleStreamEvent({ event: "token", data: { token: tokenMatch[1] } });
      }
    }
  }
}
```

### 2. Event Type Inference

Enhanced the event handler to infer event types when not explicitly provided:

```typescript
let eventType = event.event || event.type;

// If no explicit event type, infer from data structure
if (!eventType) {
  if (event.token !== undefined) {
    eventType = "token";
  } else if (event.role === "user") {
    eventType = "message_created";
  } else if (event.role === "assistant") {
    eventType = "message";
  } else if (event.tool_name) {
    eventType = "tool_call";
  } else if (event.finish_reason) {
    eventType = "completion";
  }
}
```

### 3. Flexible Token Extraction

Token values can now be found in multiple locations:

```typescript
const token =
  event.data?.token ||
  event.data?.text ||
  event.data?.delta ||
  event.token ||
  event.text ||
  event.delta ||
  "";
```

## Testing

After this fix, the streaming should work correctly:

1. **User message appears immediately** (optimistic UI update)
2. **Streaming indicator shows** ("Generating...")
3. **Tokens appear one by one** as they're received
4. **Final message is saved** when stream completes
5. **Button returns to normal state**

## Backend Recommendation

For better compatibility and standards compliance, the backend should send proper JSON format:

```python
# Current (Python dict format)
yield f"data: {{'token': '{token}'}}\n\n"

# Recommended (JSON format)
import json
yield f"data: {json.dumps({'token': token})}\n\n"
```

This would eliminate the need for client-side format conversion.

## Files Modified

- `/frontend/src/hooks/use-chat-streaming.ts`
  - Added multi-stage parsing strategy
  - Enhanced event type inference
  - Improved token extraction flexibility
  - Added comprehensive logging

## Compatibility

The fix maintains backward compatibility:
- Works with proper JSON format
- Works with Python dict format
- Works with events that have explicit types
- Works with events that need type inference
- Handles various token field names (token, text, delta)
