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

### Visual Style

- Minimal, modern look with light background
- User messages: right-aligned, colored bubble
- Claude messages: left-aligned, neutral bubble
- Monospace font for code blocks with syntax highlighting (optional)
- Dark mode not required for v1

## API

### `POST /api/chat`

**Request body:**
```json
{
  "messages": [
    {"role": "user", "content": "Hello!"},
    {"role": "assistant", "content": "Hi there!"},
    {"role": "user", "content": "How are you?"}
  ]
}
```

**Response:** Server-Sent Events (SSE) stream of Claude's response text, enabling real-time token-by-token display.

Each SSE event contains a JSON payload:
```
data: {"type": "content", "text": "Hello"}
data: {"type": "content", "text": "! How"}
data: {"type": "done"}
```

**Errors** return standard HTTP status codes with JSON body:
```json
{"error": "Missing API key configuration"}
```

## Backend Details

- Use the `anthropic` Python SDK with streaming enabled
- Default model: `claude-sonnet-4-5-20250929` (configurable via env var `CLAUDE_MODEL`)
- Max tokens: 4096 (configurable via env var `CLAUDE_MAX_TOKENS`)
- System prompt: None by default (configurable via env var `CLAUDE_SYSTEM_PROMPT`)
- Conversation state is managed entirely on the client side (full message history sent with each request)
- No database, no sessions, no authentication

## Frontend Details

- Vanilla JavaScript, no dependencies
- Messages stored in a JS array, sent in full with each request
- Uses `fetch()` with `ReadableStream` to consume SSE responses
- Markdown rendering via a lightweight inline parser (no library required for basic formatting)
- Input supports multi-line with Shift+Enter, Enter to send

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

## Out of Scope (v1)

- User authentication / accounts
- Conversation persistence / history
- File uploads or image support
- Multiple simultaneous conversations
- Dark mode
- Rate limiting
