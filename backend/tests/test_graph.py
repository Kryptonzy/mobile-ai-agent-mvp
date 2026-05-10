from app.config import get_settings
from app.graph import AssistantGraph, SESSION_STORE, classify_intent


def setup_function():
    SESSION_STORE.clear()


def test_classify_phone_intent():
    assert classify_intent("帮我明早 8 点设个闹钟，并提醒我带电脑") == "phone"


def test_classify_rag_intent():
    assert classify_intent("这个助手支持哪些手机权限？") == "rag"


def test_phone_agent_calls_tools():
    graph = AssistantGraph(settings=get_settings())
    state = graph.invoke("test-phone", "帮我明早 8 点设个闹钟，并提醒我带电脑")

    assert state["intent"] == "phone"
    tool_names = [record["name"] for record in state["tool_results"]]
    assert "set_alarm" in tool_names
    assert "create_reminder" in tool_names
    assert "response_compose" in state["route_trace"]


def test_rag_agent_returns_sources():
    graph = AssistantGraph(settings=get_settings())
    graph.rag.reindex()
    state = graph.invoke("test-rag", "这个助手支持哪些手机权限？")

    assert state["intent"] == "rag"
    assert state["retrieved_docs"]
    assert "来源" in state["final_answer"]
    assert state["self_check_result"]["passed"] is True


def test_session_state_is_preserved():
    graph = AssistantGraph(settings=get_settings())
    graph.invoke("same-session", "帮我设置提醒")
    state = graph.invoke("same-session", "刚才那个提醒改到 9 点")

    assert len(state["messages"]) >= 4
    assert state["session_id"] == "same-session"

