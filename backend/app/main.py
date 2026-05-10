from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .graph import AssistantGraph, SESSION_STORE, configure_langsmith
from .schemas import ChatRequest, ChatResponse, ReindexResponse


settings = get_settings()
configure_langsmith(settings)
assistant = AssistantGraph(settings=settings)


@asynccontextmanager
async def lifespan(app: FastAPI):
    assistant.rag.reindex()
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "app": settings.app_name,
        "rag_mode": assistant.rag.mode,
        "llm_enabled": settings.llm_enabled,
        "langsmith_tracing": settings.langsmith_tracing,
    }


@app.post("/api/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> dict[str, Any]:
    state = assistant.invoke(payload.session_id, payload.message)
    return to_chat_response(state)


@app.get("/api/sessions/{session_id}/state")
def session_state(session_id: str) -> dict[str, Any]:
    state = assistant.get_state(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="session not found")
    return dict(state)


@app.post("/api/rag/reindex", response_model=ReindexResponse)
def reindex() -> dict[str, Any]:
    return assistant.rag.reindex()


@app.get("/api/graph/mermaid")
def graph_mermaid() -> dict[str, str]:
    return {"mermaid": assistant.mermaid()}


def to_chat_response(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "answer": state.get("final_answer", ""),
        "intent": state.get("intent", "unknown"),
        "route_trace": state.get("route_trace", []),
        "tool_calls": state.get("tool_results", []),
        "rag_sources": state.get("retrieved_docs", []),
        "self_check": state.get("self_check_result"),
        "state_snapshot": {
            "session_id": state.get("session_id"),
            "message_count": len(state.get("messages", [])),
            "rag_attempts": state.get("rag_attempts", 0),
            "errors": state.get("errors", []),
        },
    }

