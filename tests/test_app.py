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
