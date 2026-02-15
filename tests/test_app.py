import json
import pytest
from unittest.mock import patch, MagicMock
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_index_returns_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"<!DOCTYPE html>" in response.data


def test_index_has_sidebar(client):
    response = client.get("/")
    assert b'id="sidebar"' in response.data
    assert b'id="conversation-list"' in response.data
    assert b'id="new-chat-btn"' in response.data


def test_index_has_sidebar_toggle(client):
    response = client.get("/")
    assert b'id="sidebar-toggle"' in response.data


def test_index_has_dark_mode_toggle(client):
    response = client.get("/")
    assert b'id="dark-mode-toggle"' in response.data


def test_index_has_sidebar_overlay(client):
    response = client.get("/")
    assert b'id="sidebar-overlay"' in response.data


def test_index_loads_app_js(client):
    response = client.get("/")
    assert b'src="/static/app.js"' in response.data


def test_index_loads_style_css(client):
    response = client.get("/")
    assert b'href="/static/style.css"' in response.data


def test_chat_missing_messages_field(client):
    response = client.post("/api/chat", json={})
    assert response.status_code == 400
    data = json.loads(response.data)
    assert "error" in data


def test_chat_empty_messages(client):
    response = client.post("/api/chat", json={"messages": []})
    assert response.status_code == 400
    data = json.loads(response.data)
    assert "error" in data


def test_chat_invalid_json(client):
    response = client.post(
        "/api/chat", data="not json", content_type="application/json"
    )
    assert response.status_code == 400


@patch("app.get_anthropic_client")
def test_chat_missing_api_key(mock_get_client, client):
    mock_get_client.return_value = None
    response = client.post(
        "/api/chat", json={"messages": [{"role": "user", "content": "Hi"}]}
    )
    assert response.status_code == 500
    data = json.loads(response.data)
    assert "API key" in data["error"]


@patch("app.get_anthropic_client")
def test_chat_streams_response(mock_get_client, client):
    # Mock the streaming response
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    # Create mock stream context manager
    mock_stream = MagicMock()
    mock_stream.__enter__ = MagicMock(return_value=mock_stream)
    mock_stream.__exit__ = MagicMock(return_value=False)
    mock_stream.text_stream = iter(["Hello", " world", "!"])
    mock_stream.get_final_message.return_value = MagicMock(
        usage=MagicMock(output_tokens=10)
    )

    mock_client.messages.stream.return_value = mock_stream

    response = client.post(
        "/api/chat", json={"messages": [{"role": "user", "content": "Hi"}]}
    )
    assert response.status_code == 200
    assert response.content_type.startswith("text/event-stream")

    # Parse SSE events from response
    data = response.data.decode("utf-8")
    lines = [l for l in data.strip().split("\n") if l.startswith("data: ")]
    events = [json.loads(l[6:]) for l in lines]

    # Should have content events + done event
    content_events = [e for e in events if e["type"] == "content"]
    done_events = [e for e in events if e["type"] == "done"]

    assert len(content_events) == 3
    assert content_events[0]["text"] == "Hello"
    assert content_events[1]["text"] == " world"
    assert content_events[2]["text"] == "!"
    assert len(done_events) == 1


# --- /api/models tests ---


def test_models_endpoint_returns_model_list(client):
    response = client.get("/api/models")
    assert response.status_code == 200
    data = json.loads(response.data)
    assert "models" in data
    assert "default" in data
    assert isinstance(data["models"], list)
    assert len(data["models"]) > 0
    for model in data["models"]:
        assert "id" in model
        assert "name" in model


@patch("app.MODEL", "claude-sonnet-4-5-20250929")
def test_models_endpoint_default_matches_env(client):
    response = client.get("/api/models")
    data = json.loads(response.data)
    assert data["default"] == "claude-sonnet-4-5-20250929"


def test_models_endpoint_includes_known_models(client):
    response = client.get("/api/models")
    data = json.loads(response.data)
    model_ids = [m["id"] for m in data["models"]]
    assert "claude-sonnet-4-5-20250929" in model_ids
    assert "claude-haiku-4-5-20251001" in model_ids
    assert "claude-opus-4-20250514" in model_ids


# --- model field in /api/chat ---


@patch("app.get_anthropic_client")
def test_chat_uses_custom_model(mock_get_client, client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_stream = MagicMock()
    mock_stream.__enter__ = MagicMock(return_value=mock_stream)
    mock_stream.__exit__ = MagicMock(return_value=False)
    mock_stream.text_stream = iter(["Hi"])
    mock_stream.get_final_message.return_value = MagicMock(
        usage=MagicMock(output_tokens=1)
    )

    mock_client.messages.stream.return_value = mock_stream

    response = client.post(
        "/api/chat",
        json={
            "messages": [{"role": "user", "content": "Hi"}],
            "model": "claude-haiku-4-5-20251001",
        },
    )
    assert response.status_code == 200

    call_kwargs = mock_client.messages.stream.call_args[1]
    assert call_kwargs["model"] == "claude-haiku-4-5-20251001"


@patch("app.get_anthropic_client")
def test_chat_uses_default_model_when_omitted(mock_get_client, client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_stream = MagicMock()
    mock_stream.__enter__ = MagicMock(return_value=mock_stream)
    mock_stream.__exit__ = MagicMock(return_value=False)
    mock_stream.text_stream = iter(["Hi"])
    mock_stream.get_final_message.return_value = MagicMock(
        usage=MagicMock(output_tokens=1)
    )

    mock_client.messages.stream.return_value = mock_stream

    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Hi"}]},
    )
    assert response.status_code == 200

    call_kwargs = mock_client.messages.stream.call_args[1]
    assert call_kwargs["model"] == "claude-sonnet-4-5-20250929"


# --- token count in done event ---


@patch("app.get_anthropic_client")
def test_chat_done_event_includes_token_count(mock_get_client, client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_stream = MagicMock()
    mock_stream.__enter__ = MagicMock(return_value=mock_stream)
    mock_stream.__exit__ = MagicMock(return_value=False)
    mock_stream.text_stream = iter(["Hello", " world"])
    mock_stream.get_final_message.return_value = MagicMock(
        usage=MagicMock(output_tokens=42)
    )

    mock_client.messages.stream.return_value = mock_stream

    response = client.post(
        "/api/chat", json={"messages": [{"role": "user", "content": "Hi"}]}
    )

    data = response.data.decode("utf-8")
    lines = [l for l in data.strip().split("\n") if l.startswith("data: ")]
    events = [json.loads(l[6:]) for l in lines]

    done_events = [e for e in events if e["type"] == "done"]
    assert len(done_events) == 1
    assert done_events[0]["tokens"] == 42


# --- model selector in HTML ---


def test_index_has_model_selector(client):
    response = client.get("/")
    assert b'id="model-selector"' in response.data


# --- streaming indicator in HTML ---


def test_index_has_streaming_indicator(client):
    response = client.get("/")
    assert b'id="streaming-indicator"' in response.data


# --- system_prompt in /api/chat ---


@patch("app.get_anthropic_client")
def test_chat_uses_client_system_prompt(mock_get_client, client):
    """When system_prompt is provided in request, it should be used."""
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_stream = MagicMock()
    mock_stream.__enter__ = MagicMock(return_value=mock_stream)
    mock_stream.__exit__ = MagicMock(return_value=False)
    mock_stream.text_stream = iter(["Hi"])
    mock_stream.get_final_message.return_value = MagicMock(
        usage=MagicMock(output_tokens=1)
    )

    mock_client.messages.stream.return_value = mock_stream

    response = client.post(
        "/api/chat",
        json={
            "messages": [{"role": "user", "content": "Hi"}],
            "system_prompt": "You are a pirate.",
        },
    )
    assert response.status_code == 200

    call_kwargs = mock_client.messages.stream.call_args[1]
    assert call_kwargs["system"] == "You are a pirate."


@patch("app.get_anthropic_client")
def test_chat_falls_back_to_env_system_prompt_when_empty(mock_get_client, client):
    """When system_prompt is empty, fall back to server env var."""
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_stream = MagicMock()
    mock_stream.__enter__ = MagicMock(return_value=mock_stream)
    mock_stream.__exit__ = MagicMock(return_value=False)
    mock_stream.text_stream = iter(["Hi"])
    mock_stream.get_final_message.return_value = MagicMock(
        usage=MagicMock(output_tokens=1)
    )

    mock_client.messages.stream.return_value = mock_stream

    with patch("app.SYSTEM_PROMPT", "Server default prompt"):
        response = client.post(
            "/api/chat",
            json={
                "messages": [{"role": "user", "content": "Hi"}],
                "system_prompt": "",
            },
        )
        assert response.status_code == 200

        call_kwargs = mock_client.messages.stream.call_args[1]
        assert call_kwargs["system"] == "Server default prompt"


@patch("app.get_anthropic_client")
def test_chat_falls_back_to_env_system_prompt_when_omitted(mock_get_client, client):
    """When system_prompt is not in request, fall back to server env var."""
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_stream = MagicMock()
    mock_stream.__enter__ = MagicMock(return_value=mock_stream)
    mock_stream.__exit__ = MagicMock(return_value=False)
    mock_stream.text_stream = iter(["Hi"])
    mock_stream.get_final_message.return_value = MagicMock(
        usage=MagicMock(output_tokens=1)
    )

    mock_client.messages.stream.return_value = mock_stream

    with patch("app.SYSTEM_PROMPT", "Server default prompt"):
        response = client.post(
            "/api/chat",
            json={"messages": [{"role": "user", "content": "Hi"}]},
        )
        assert response.status_code == 200

        call_kwargs = mock_client.messages.stream.call_args[1]
        assert call_kwargs["system"] == "Server default prompt"


@patch("app.get_anthropic_client")
def test_chat_no_system_when_both_empty(mock_get_client, client):
    """When no client prompt and no env var, system should not be in kwargs."""
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_stream = MagicMock()
    mock_stream.__enter__ = MagicMock(return_value=mock_stream)
    mock_stream.__exit__ = MagicMock(return_value=False)
    mock_stream.text_stream = iter(["Hi"])
    mock_stream.get_final_message.return_value = MagicMock(
        usage=MagicMock(output_tokens=1)
    )

    mock_client.messages.stream.return_value = mock_stream

    with patch("app.SYSTEM_PROMPT", None):
        response = client.post(
            "/api/chat",
            json={
                "messages": [{"role": "user", "content": "Hi"}],
                "system_prompt": "",
            },
        )
        assert response.status_code == 200

        call_kwargs = mock_client.messages.stream.call_args[1]
        assert "system" not in call_kwargs


@patch("app.get_anthropic_client")
def test_chat_client_prompt_overrides_env(mock_get_client, client):
    """Client system_prompt should override server CLAUDE_SYSTEM_PROMPT."""
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_stream = MagicMock()
    mock_stream.__enter__ = MagicMock(return_value=mock_stream)
    mock_stream.__exit__ = MagicMock(return_value=False)
    mock_stream.text_stream = iter(["Hi"])
    mock_stream.get_final_message.return_value = MagicMock(
        usage=MagicMock(output_tokens=1)
    )

    mock_client.messages.stream.return_value = mock_stream

    with patch("app.SYSTEM_PROMPT", "Server prompt"):
        response = client.post(
            "/api/chat",
            json={
                "messages": [{"role": "user", "content": "Hi"}],
                "system_prompt": "Client prompt",
            },
        )
        assert response.status_code == 200

        call_kwargs = mock_client.messages.stream.call_args[1]
        assert call_kwargs["system"] == "Client prompt"


# --- system prompt UI elements ---


def test_index_has_settings_button(client):
    response = client.get("/")
    assert b'id="settings-btn"' in response.data


def test_index_has_settings_modal(client):
    response = client.get("/")
    assert b'id="settings-modal"' in response.data
    assert b'id="system-prompt-input"' in response.data
    assert b'id="settings-save"' in response.data
    assert b'id="settings-cancel"' in response.data
