from __future__ import annotations

import os
from typing import Any, Literal

from typing_extensions import TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from .config import Settings, get_settings
from .rag import RagChunk, RagService
from .tools import run_phone_tools


class AgentState(TypedDict, total=False):
    messages: list[dict[str, str]]
    session_id: str
    intent: str
    route_trace: list[str]
    tool_results: list[dict[str, Any]]
    retrieved_docs: list[dict[str, Any]]
    rag_attempts: int
    self_check_result: dict[str, Any] | None
    final_answer: str
    errors: list[str]
    rewritten_query: str | None


SESSION_STORE: dict[str, AgentState] = {}


class AssistantGraph:
    def __init__(self, settings: Settings | None = None, rag_service: RagService | None = None):
        self.settings = settings or get_settings()
        self.rag = rag_service or RagService(self.settings)
        self.graph = self._build_graph()

    def invoke(self, session_id: str, message: str) -> AgentState:
        previous = SESSION_STORE.get(session_id, {})
        messages = list(previous.get("messages", []))
        messages.append({"role": "user", "content": message})
        initial: AgentState = {
            "messages": messages,
            "session_id": session_id,
            "intent": "unknown",
            "route_trace": [],
            "tool_results": [],
            "retrieved_docs": [],
            "rag_attempts": 0,
            "self_check_result": None,
            "final_answer": "",
            "errors": [],
            "rewritten_query": None,
        }
        result = self.graph.invoke(initial, config={"configurable": {"thread_id": session_id}})
        answer = result.get("final_answer", "")
        result["messages"] = messages + [{"role": "assistant", "content": answer}]
        SESSION_STORE[session_id] = result
        return result

    def get_state(self, session_id: str) -> AgentState | None:
        return SESSION_STORE.get(session_id)

    def mermaid(self) -> str:
        return """flowchart TD
    START([START]) --> intent_router[intent_router]
    intent_router -->|phone| phone_agent[phone_agent]
    intent_router -->|task/mixed| task_agent[task_agent]
    intent_router -->|rag/unknown| rag_agent[rag_agent]
    phone_agent --> response_compose[response_compose]
    task_agent --> response_compose
    rag_agent --> self_check[self_check]
    self_check -->|retry| rag_agent
    self_check -->|pass or max attempts| response_compose
    response_compose --> END([END])"""

    def _build_graph(self):
        builder = StateGraph(AgentState)
        builder.add_node("intent_router", self._intent_router)
        builder.add_node("phone_agent", self._phone_agent)
        builder.add_node("task_agent", self._task_agent)
        builder.add_node("rag_agent", self._rag_agent)
        builder.add_node("self_check", self._self_check)
        builder.add_node("response_compose", self._response_compose)
        builder.add_edge(START, "intent_router")
        builder.add_conditional_edges(
            "intent_router",
            self._route_by_intent,
            {
                "phone_agent": "phone_agent",
                "task_agent": "task_agent",
                "rag_agent": "rag_agent",
            },
        )
        builder.add_edge("phone_agent", "response_compose")
        builder.add_edge("task_agent", "response_compose")
        builder.add_edge("rag_agent", "self_check")
        builder.add_conditional_edges(
            "self_check",
            self._route_after_self_check,
            {"rag_agent": "rag_agent", "response_compose": "response_compose"},
        )
        builder.add_edge("response_compose", END)
        return builder.compile(checkpointer=MemorySaver())

    def _trace(self, state: AgentState, node: str) -> list[str]:
        return [*state.get("route_trace", []), node]

    def _last_user_message(self, state: AgentState) -> str:
        for message in reversed(state.get("messages", [])):
            if message.get("role") == "user":
                return message.get("content", "")
        return ""

    def _intent_router(self, state: AgentState) -> AgentState:
        message = self._last_user_message(state)
        intent = classify_intent(message)
        return {"intent": intent, "route_trace": self._trace(state, "intent_router")}

    def _route_by_intent(self, state: AgentState) -> Literal["phone_agent", "task_agent", "rag_agent"]:
        intent = state.get("intent", "unknown")
        if intent == "phone":
            return "phone_agent"
        if intent in {"task", "mixed"}:
            return "task_agent"
        return "rag_agent"

    def _phone_agent(self, state: AgentState) -> AgentState:
        message = self._last_user_message(state)
        tool_results = run_phone_tools(
            message,
            use_llm=self.settings.llm_enabled,
            model_name=self.settings.openai_model,
            api_key=self.settings.openai_api_key,
        )
        summary = "；".join(record["result"].get("message", record["name"]) for record in tool_results)
        return {
            "tool_results": tool_results,
            "final_answer": f"我已完成手机端模拟操作：{summary}",
            "route_trace": self._trace(state, "phone_agent"),
        }

    def _task_agent(self, state: AgentState) -> AgentState:
        message = self._last_user_message(state)
        tool_results = run_phone_tools(
            message,
            use_llm=self.settings.llm_enabled,
            model_name=self.settings.openai_model,
            api_key=self.settings.openai_api_key,
        )
        steps = [
            "读取当前上下文和用户目标",
            "调用必要的手机端模拟工具",
            "把工具结果整理成可执行计划",
        ]
        if "学习" in message or "LangGraph" in message:
            steps.append("安排 45 分钟 LangGraph 状态图练习和 15 分钟复盘")
        tool_text = "；".join(record["result"].get("message", record["name"]) for record in tool_results)
        answer = "我把这个复杂任务拆成了 3 个阶段：\n"
        answer += "\n".join(f"{idx}. {step}" for idx, step in enumerate(steps, start=1))
        answer += f"\n\n已执行的模拟工具：{tool_text}"
        return {
            "tool_results": tool_results,
            "final_answer": answer,
            "route_trace": self._trace(state, "task_agent"),
        }

    def _rag_agent(self, state: AgentState) -> AgentState:
        question = state.get("rewritten_query") or self._last_user_message(state)
        attempts = state.get("rag_attempts", 0) + 1
        docs = self.rag.search(question, self.settings.rag_top_k)
        answer = self._compose_rag_answer(question, docs)
        return {
            "retrieved_docs": [chunk_to_dict(doc) for doc in docs],
            "rag_attempts": attempts,
            "final_answer": answer,
            "route_trace": self._trace(state, "rag_agent"),
        }

    def _self_check(self, state: AgentState) -> AgentState:
        docs = state.get("retrieved_docs", [])
        attempts = state.get("rag_attempts", 0)
        answer = state.get("final_answer", "")
        question = self._last_user_message(state)
        if docs and "来源" in answer:
            result = {"passed": True, "reason": "回答包含本地知识库来源。", "retry_query": None, "attempts": attempts}
        elif attempts < self.settings.rag_max_attempts:
            result = {
                "passed": False,
                "reason": "未找到足够可靠的来源，准备改写 query 后重试。",
                "retry_query": f"{question} 手机助手 权限 业务规则 常见问题",
                "attempts": attempts,
            }
        else:
            result = {
                "passed": False,
                "reason": "已达到最大检索次数，不能从本地知识库确认答案。",
                "retry_query": None,
                "attempts": attempts,
            }
        return {
            "self_check_result": result,
            "rewritten_query": result.get("retry_query"),
            "route_trace": self._trace(state, "self_check"),
        }

    def _route_after_self_check(self, state: AgentState) -> Literal["rag_agent", "response_compose"]:
        result = state.get("self_check_result") or {}
        if not result.get("passed") and result.get("retry_query"):
            return "rag_agent"
        return "response_compose"

    def _response_compose(self, state: AgentState) -> AgentState:
        answer = state.get("final_answer", "")
        check = state.get("self_check_result")
        if check and not check.get("passed") and not state.get("retrieved_docs"):
            answer = "我无法从本地知识库确认这个问题的答案，因此不会编造来源。你可以补充相关文档后点击“重建知识库”。"
        return {"final_answer": answer, "route_trace": self._trace(state, "response_compose")}

    def _compose_rag_answer(self, question: str, docs: list[RagChunk]) -> str:
        if not docs:
            return "本地知识库暂未检索到可靠资料。"
        bullets = []
        for doc in docs[:2]:
            snippet = clean_markdown(doc.content)
            bullets.append(f"- {snippet[:180]}...")
        sources = "、".join(f"{doc.title}({doc.source})" for doc in docs[:3])
        return f"根据本地知识库，关于“{question}”可以这样理解：\n" + "\n".join(bullets) + f"\n\n来源：{sources}"


def classify_intent(message: str) -> str:
    text = message.lower()
    phone_keywords = ["闹钟", "提醒", "打开", "设置", "电量", "网络", "权限", "通知", "app", "alarm", "reminder"]
    rag_keywords = ["支持", "规则", "知识库", "权限说明", "常见问题", "faq", "文档", "依据"]
    task_keywords = ["规划", "计划", "安排", "先", "然后", "再", "复杂", "多步", "学习"]

    has_phone = any(key in text or key in message for key in phone_keywords)
    has_rag = any(key in text or key in message for key in rag_keywords)
    has_task = any(key in text or key in message for key in task_keywords)

    if has_task and (has_phone or "查" in message):
        return "mixed"
    if has_rag:
        return "rag"
    if has_task:
        return "task"
    if has_phone:
        return "phone"
    return "rag"


def chunk_to_dict(chunk: RagChunk) -> dict[str, Any]:
    return {
        "title": chunk.title,
        "source": chunk.source,
        "chunk_id": chunk.chunk_id,
        "content": clean_markdown(chunk.content),
        "score": chunk.score,
    }


def clean_markdown(content: str) -> str:
    text = content.replace("#", " ")
    text = text.replace("*", " ")
    text = text.replace("`", "")
    text = " ".join(text.split())
    return text


def configure_langsmith(settings: Settings) -> None:
    if settings.langsmith_tracing:
        os.environ.setdefault("LANGSMITH_TRACING", "true")
        os.environ.setdefault("LANGSMITH_PROJECT", settings.langsmith_project)
