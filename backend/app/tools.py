from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str


TOOL_SPECS = [
    ToolSpec("open_app", "打开一个手机应用。"),
    ToolSpec("create_reminder", "创建提醒事项。"),
    ToolSpec("set_alarm", "设置闹钟。"),
    ToolSpec("check_calendar", "查询日程。"),
    ToolSpec("get_device_status", "查询设备状态。"),
    ToolSpec("search_phone_settings", "搜索手机设置项。"),
]


def open_app(app_name: str) -> dict[str, Any]:
    return {
        "ok": True,
        "action": "open_app",
        "app_name": app_name,
        "message": f"已模拟打开 {app_name}。",
    }


def create_reminder(title: str, due_time: str | None = None) -> dict[str, Any]:
    return {
        "ok": True,
        "action": "create_reminder",
        "title": title,
        "due_time": due_time or "未指定",
        "message": f"已创建模拟提醒：{title}。",
    }


def set_alarm(time: str, label: str | None = None) -> dict[str, Any]:
    return {
        "ok": True,
        "action": "set_alarm",
        "time": time,
        "label": label or "AI 助理闹钟",
        "message": f"已设置模拟闹钟：{time}。",
    }


def check_calendar(date: str | None = None) -> dict[str, Any]:
    target = date or "今天"
    return {
        "ok": True,
        "action": "check_calendar",
        "date": target,
        "events": [
            {"time": "09:30", "title": "产品需求复盘"},
            {"time": "14:00", "title": "算法学习时段"},
            {"time": "20:00", "title": "LangGraph 项目练习"},
        ],
        "message": f"已读取 {target} 的模拟日程。",
    }


def get_device_status() -> dict[str, Any]:
    return {
        "ok": True,
        "action": "get_device_status",
        "battery": "82%",
        "network": "Wi-Fi",
        "focus_mode": "学习",
        "permission_state": "仅本地模拟，无真实系统权限",
        "checked_at": datetime.now().isoformat(timespec="seconds"),
    }


def search_phone_settings(query: str) -> dict[str, Any]:
    matched = "通知权限" if any(key in query for key in ["权限", "通知", "提醒"]) else "通用设置"
    return {
        "ok": True,
        "action": "search_phone_settings",
        "query": query,
        "matched_setting": matched,
        "message": f"已在模拟设置中找到：{matched}。",
    }


def infer_tool_calls(message: str) -> list[tuple[str, dict[str, Any]]]:
    """Simple deterministic tool planner for offline demos and tests."""

    text = message.lower()
    calls: list[tuple[str, dict[str, Any]]] = []

    if any(word in text for word in ["日程", "安排", "calendar", "会议"]):
        calls.append(("check_calendar", {"date": "今天"}))
    if any(word in text for word in ["闹钟", "alarm", "叫醒"]):
        time = "明早 8 点" if "8" in text or "八" in message else "明早"
        calls.append(("set_alarm", {"time": time, "label": "AI 助理闹钟"}))
    if any(word in text for word in ["提醒", "reminder", "记得", "带"]):
        title = "带电脑" if "电脑" in message else "用户提醒事项"
        due_time = "明早 8 点" if "8" in text or "八" in message else None
        calls.append(("create_reminder", {"title": title, "due_time": due_time}))
    if any(word in text for word in ["打开", "open app"]):
        app_name = "设置" if "设置" in message else "目标应用"
        calls.append(("open_app", {"app_name": app_name}))
    if any(word in text for word in ["电量", "网络", "状态", "device"]):
        calls.append(("get_device_status", {}))
    if any(word in text for word in ["权限", "设置", "通知"]):
        calls.append(("search_phone_settings", {"query": message}))

    return calls or [("get_device_status", {})]


def run_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    registry = {
        "open_app": open_app,
        "create_reminder": create_reminder,
        "set_alarm": set_alarm,
        "check_calendar": check_calendar,
        "get_device_status": get_device_status,
        "search_phone_settings": search_phone_settings,
    }
    if name not in registry:
        return {"ok": False, "action": name, "message": "未知工具"}
    return registry[name](**args)


def run_phone_tools(
    message: str,
    *,
    use_llm: bool = False,
    model_name: str | None = None,
    api_key: str | None = None,
) -> list[dict[str, Any]]:
    if use_llm and model_name and api_key:
        llm_records = run_llm_phone_tools(message, model_name=model_name, api_key=api_key)
        if llm_records:
            return llm_records

    records = []
    for name, args in infer_tool_calls(message):
        records.append({"name": name, "args": args, "result": run_tool(name, args)})
    return records


def run_llm_phone_tools(message: str, *, model_name: str, api_key: str) -> list[dict[str, Any]]:
    """Use ChatOpenAI Tool Calling when credentials are configured.

    Any network/model/schema failure falls back to deterministic local planning
    in run_phone_tools, keeping the demo reliable without secrets.
    """

    try:
        from langchain_core.tools import StructuredTool
        from langchain_openai import ChatOpenAI

        lc_tools = [
            StructuredTool.from_function(func=open_app, name="open_app", description="打开一个手机应用。"),
            StructuredTool.from_function(func=create_reminder, name="create_reminder", description="创建提醒事项。"),
            StructuredTool.from_function(func=set_alarm, name="set_alarm", description="设置闹钟。"),
            StructuredTool.from_function(func=check_calendar, name="check_calendar", description="查询日程。"),
            StructuredTool.from_function(func=get_device_status, name="get_device_status", description="查询设备状态。"),
            StructuredTool.from_function(func=search_phone_settings, name="search_phone_settings", description="搜索手机设置项。"),
        ]
        model = ChatOpenAI(model=model_name, api_key=api_key, temperature=0).bind_tools(lc_tools)
        response = model.invoke(
            [
                {
                    "role": "system",
                    "content": (
                        "你是手机端 AI 助理的工具规划器。只选择必要工具；"
                        "当前环境只能模拟手机操作，不能真实控制设备。"
                    ),
                },
                {"role": "user", "content": message},
            ]
        )
        records: list[dict[str, Any]] = []
        for call in getattr(response, "tool_calls", []) or []:
            name = call.get("name")
            args = call.get("args") or {}
            if isinstance(name, str) and isinstance(args, dict):
                records.append({"name": name, "args": args, "result": run_tool(name, args)})
        return records
    except Exception:
        return []
