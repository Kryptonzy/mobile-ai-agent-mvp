from fastapi.testclient import TestClient

from app.graph import SESSION_STORE
from app.main import app


client = TestClient(app)


def setup_function():
    SESSION_STORE.clear()


def test_reindex_api():
    response = client.post("/api/rag/reindex")
    assert response.status_code == 200
    data = response.json()
    assert data["document_count"] >= 1
    assert data["chunk_count"] >= 1
    assert data["collection_name"]


def test_chat_api_phone_flow():
    response = client.post(
        "/api/chat",
        json={"session_id": "api-phone", "message": "帮我明早 8 点设个闹钟，并提醒我带电脑"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "phone"
    assert data["tool_calls"]
    assert "response_compose" in data["route_trace"]


def test_chat_api_rag_flow_and_state_api():
    response = client.post(
        "/api/chat",
        json={"session_id": "api-rag", "message": "这个助手支持哪些手机权限？"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["rag_sources"]
    assert data["self_check"]["passed"] is True

    state_response = client.get("/api/sessions/api-rag/state")
    assert state_response.status_code == 200
    assert state_response.json()["session_id"] == "api-rag"


def test_graph_mermaid_api():
    response = client.get("/api/graph/mermaid")
    assert response.status_code == 200
    assert "intent_router" in response.json()["mermaid"]

