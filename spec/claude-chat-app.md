# Claude Chat Web App

A web-based chat interface for conversing with Claude, built with Python and Flask.

## Overview

A single-page chat application where users send messages and receive streaming responses from Claude. The server acts as a proxy to the Anthropic API, keeping the API key secure on the server side.

## Architecture

```
Browser (HTML/CSS/JS)  <-->  Flask Server  <-->  Anthropic API
```

- **Frontend**: Single HTML page with embedded CSS and JS. No build step, no framework.
- **Backend**: Python Flask app with a single API endpoint that proxies requests to the Anthropic API.
- **API Key**: Stored server-side via environment variable `ANTHROPIC_API_KEY`. Never exposed to the client.

## Pages & UI

### Chat Page (`/`)

- Clean, centered chat layout (max-width ~700px)
- Message list showing user and assistant messages with distinct styling
- Text input area at the bottom with a send button
- Messages render Markdown (bold, italic, code blocks, lists)
- Auto-scrolls to the latest message
- Shows a typing/loading indicator while waiting for Claude's response
- Responsive design that works on mobile

### Sidebar — Conversation History

- A collapsible sidebar on the left listing saved conversations
- Each entry shows a title (auto-generated from the first user message, truncated to ~40 chars) and a timestamp
- Clicking a conversation loads its messages into the chat area
- A "New Chat" button at the top starts a fresh conversation
- A delete button (x or trash icon) on each entry to remove it
- Sidebar is open by default on desktop (>900px), collapsed on mobile
- A hamburger/menu button in the header toggles the sidebar

### Visual Style

- Minimal, modern look
- User messages: right-aligned, colored bubble
- Claude messages: left-aligned, neutral bubble
- Monospace font for code blocks with syntax highlighting (optional)

### Streaming Indicator

- While Claude is responding, show a real-time token counter below the input area (e.g., "Streaming... 142 tokens")
- The counter updates with each SSE chunk received
- When streaming completes, briefly show the final count (e.g., "Done — 847 tokens") for 3 seconds, then hide
- If an error occurs mid-stream, show "Error after N tokens"

### Model Selector

- A dropdown in the header (between the title and dark mode toggle) to choose the Claude model
- Available models are fetched from a new API endpoint `GET /api/models`
- The selected model is sent with each chat request and saved to localStorage (key: `claude-chat-model`)
- Default selection: the server's configured default model (from `CLAUDE_MODEL` env var)
- The dropdown shows short display names (e.g., "Sonnet 4.5", "Haiku 4.5", "Opus 4") mapped from model IDs

### System Prompt Settings

- A gear/cog icon button in the header (after the dark mode toggle) opens a settings modal
- The modal contains:
  - A label "System Prompt"
  - A `<textarea>` for entering the system prompt (placeholder: "Enter a system prompt to guide Claude's behavior...")
  - A "Save" button that saves and closes the modal
  - A "Cancel" button that discards changes and closes the modal
- The system prompt is stored in localStorage (key: `claude-chat-system-prompt`)
- The saved prompt is sent with each chat request via the `system_prompt` field in the POST body
- If the user sets a prompt in the UI, it overrides the server's `CLAUDE_SYSTEM_PROMPT` env var
- If the UI prompt is empty/blank, the server falls back to its env var (or no prompt)
- The gear icon has a subtle visual indicator (e.g., a small dot or accent color) when a system prompt is active
- Clicking outside the modal or pressing Escape closes it (discarding unsaved changes)
- The modal adapts to dark mode styling

### Dark Mode

- Toggle button in the header (sun/moon icon) switches between light and dark themes
- Preference saved to localStorage and restored on load
- Respects `prefers-color-scheme` on first visit if no saved preference
- Dark theme uses dark background (#1a1a1a), lighter text, and adjusted bubble/input colors
- All UI elements (sidebar, header, input, messages, code blocks) adapt to the theme

## API

### `POST /api/chat`

**Request body:**
```json
{
  "messages": [
    {"role": "user", "content": "Hello!"},
    {"role": "assistant", "content": "Hi there!"},
    {"role": "user", "content": "How are you?"}
  ],
  "model": "claude-sonnet-4-5-20250929",
  "system_prompt": "You are a helpful coding assistant."
}
```

The `model` field is optional; if omitted, the server uses its configured default.

The `system_prompt` field is optional. If provided and non-empty, it overrides the server's `CLAUDE_SYSTEM_PROMPT` env var for this request. If omitted or empty, the server falls back to its env var setting.

**Response:** Server-Sent Events (SSE) stream of Claude's response text, enabling real-time token-by-token display.

Each SSE event contains a JSON payload:
```
data: {"type": "content", "text": "Hello"}
data: {"type": "content", "text": "! How"}
data: {"type": "done", "tokens": 847}
```

The `done` event includes the total output token count from the API response (from `usage.output_tokens`).

### `GET /api/models`

**Response:**
```json
{
  "models": [
    {"id": "claude-sonnet-4-5-20250929", "name": "Sonnet 4.5"},
    {"id": "claude-haiku-4-5-20251001", "name": "Haiku 4.5"},
    {"id": "claude-opus-4-20250514", "name": "Opus 4"}
  ],
  "default": "claude-sonnet-4-5-20250929"
}
```

The model list is hardcoded on the server. The `default` field reflects the `CLAUDE_MODEL` env var.

**Errors** return standard HTTP status codes with JSON body:
```json
{"error": "Missing API key configuration"}
```

## Backend Details

- Use the `anthropic` Python SDK with streaming enabled
- Default model: `claude-sonnet-4-5-20250929` (configurable via env var `CLAUDE_MODEL`)
- Max tokens: 4096 (configurable via env var `CLAUDE_MAX_TOKENS`)
- System prompt: None by default (configurable via env var `CLAUDE_SYSTEM_PROMPT`; client can override via `system_prompt` request field)
- Conversation state is managed entirely on the client side (full message history sent with each request)
- No database, no sessions, no server-side authentication

## Frontend Details

- Vanilla JavaScript, no dependencies
- Messages stored in a JS array, sent in full with each request
- Uses `fetch()` with `ReadableStream` to consume SSE responses
- Markdown rendering via a lightweight inline parser (no library required for basic formatting)
- Input supports multi-line with Shift+Enter, Enter to send

## Conversation Persistence

- All conversations stored in **localStorage** under key `claude-chat-conversations`
- Data format: JSON array of conversation objects:
  ```json
  [
    {
      "id": "uuid-string",
      "title": "First user message truncated...",
      "messages": [...],
      "createdAt": "ISO timestamp",
      "updatedAt": "ISO timestamp"
    }
  ]
  ```
- A new conversation is created automatically when the user sends their first message
- Conversation is saved/updated after each assistant response completes
- Title is auto-generated from the first user message (first ~40 characters)
- No server-side storage — everything lives in the browser

## File Structure

```
├── app.py              # Flask application
├── requirements.txt    # Python dependencies (flask, anthropic)
├── static/
│   ├── style.css       # Styles
│   └── app.js          # Frontend JavaScript
├── templates/
│   └── index.html      # Chat page template
└── .env.example        # Example environment variables
```

## Dependencies

- Python 3.9+
- Flask
- anthropic (Python SDK)
- python-dotenv (for loading .env files)

## Out of Scope (v2)

- User authentication / accounts
- Server-side conversation storage
- File uploads or image support
- Rate limiting
