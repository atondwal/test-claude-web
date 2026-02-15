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

AVAILABLE_MODELS = [
    {"id": "claude-sonnet-4-5-20250929", "name": "Sonnet 4.5"},
    {"id": "claude-haiku-4-5-20251001", "name": "Haiku 4.5"},
    {"id": "claude-opus-4-20250514", "name": "Opus 4"},
]


def get_anthropic_client():
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    return anthropic.Anthropic(api_key=api_key)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/models")
def models():
    return jsonify({"models": AVAILABLE_MODELS, "default": MODEL})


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

    model = data.get("model", MODEL)

    client_system_prompt = data.get("system_prompt", "")
    effective_system = client_system_prompt if client_system_prompt else SYSTEM_PROMPT

    def generate():
        try:
            kwargs = {
                "model": model,
                "max_tokens": MAX_TOKENS,
                "messages": messages,
            }
            if effective_system:
                kwargs["system"] = effective_system

            with client.messages.stream(**kwargs) as stream:
                for text in stream.text_stream:
                    event = json.dumps({"type": "content", "text": text})
                    yield f"data: {event}\n\n"

                final = stream.get_final_message()
                tokens = final.usage.output_tokens

            yield f"data: {json.dumps({'type': 'done', 'tokens': tokens})}\n\n"
        except anthropic.APIError as e:
            error = json.dumps({"type": "error", "text": str(e)})
            yield f"data: {error}\n\n"

    return Response(generate(), mimetype="text/event-stream")


if __name__ == "__main__":
    app.run(debug=True, port=5000)
