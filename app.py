import json
import os

from dotenv import load_dotenv
from flask import Flask, Response, render_template, request, jsonify
import anthropic

load_dotenv()

app = Flask(__name__)

MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5-20250929")
MAX_TOKENS = int(os.getenv("CLAUDE_MAX_TOKENS", "4096"))
SYSTEM_PROMPT = os.getenv("CLAUDE_SYSTEM_PROMPT", "") or None


def get_anthropic_client():
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    return anthropic.Anthropic(api_key=api_key)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Invalid JSON"}), 400

    messages = data.get("messages")
    if not messages:
        return jsonify({"error": "messages field is required and must not be empty"}), 400

    client = get_anthropic_client()
    if client is None:
        return jsonify({"error": "Missing API key configuration"}), 500

    def generate():
        try:
            kwargs = {
                "model": MODEL,
                "max_tokens": MAX_TOKENS,
                "messages": messages,
            }
            if SYSTEM_PROMPT:
                kwargs["system"] = SYSTEM_PROMPT

            with client.messages.stream(**kwargs) as stream:
                for text in stream.text_stream:
                    event = json.dumps({"type": "content", "text": text})
                    yield f"data: {event}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except anthropic.APIError as e:
            error = json.dumps({"type": "error", "text": str(e)})
            yield f"data: {error}\n\n"

    return Response(generate(), mimetype="text/event-stream")


if __name__ == "__main__":
    app.run(debug=True, port=5000)
