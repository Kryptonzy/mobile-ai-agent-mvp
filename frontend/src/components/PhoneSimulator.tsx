import { BatteryCharging, Bell, CalendarDays, Smartphone, Wifi } from "lucide-react";

import type { ChatResponse, ToolCallRecord } from "../types/assistant";

type PhoneSimulatorProps = {
  latest: ChatResponse | null;
};

export function PhoneSimulator({ latest }: PhoneSimulatorProps) {
  const toolCalls = latest?.tool_calls ?? [];
  const alarm = findTool(toolCalls, "set_alarm")?.result.time ?? "08:00";
  const reminder = findTool(toolCalls, "create_reminder")?.result.title ?? "带电脑";

  return (
    <aside className="phone-panel" aria-label="手机状态模拟器">
      <div className="panel-title">
        <Smartphone size={18} />
        <span>手机状态</span>
      </div>

      <div className="phone-frame">
        <div className="phone-status">
          <span>09:41</span>
          <div>
            <Wifi size={14} />
            <BatteryCharging size={15} />
          </div>
        </div>
        <div className="assistant-orb">
          <Smartphone size={30} />
        </div>
        <h2>AI 助理</h2>
        <p>本地模拟设备，无真实系统权限调用</p>
        <div className="phone-actions">
          <div>
            <Bell size={16} />
            <span>闹钟</span>
            <strong>{String(alarm)}</strong>
          </div>
          <div>
            <CalendarDays size={16} />
            <span>提醒</span>
            <strong>{String(reminder)}</strong>
          </div>
        </div>
      </div>

      <div className="status-grid">
        <div>
          <span>意图</span>
          <strong>{latest?.intent ?? "待识别"}</strong>
        </div>
        <div>
          <span>RAG 次数</span>
          <strong>{latest?.state_snapshot.rag_attempts ?? 0}</strong>
        </div>
        <div>
          <span>消息数</span>
          <strong>{latest?.state_snapshot.message_count ?? 1}</strong>
        </div>
        <div>
          <span>工具数</span>
          <strong>{toolCalls.length}</strong>
        </div>
      </div>
    </aside>
  );
}

function findTool(tools: ToolCallRecord[], name: string): ToolCallRecord | undefined {
  return tools.find((tool) => tool.name === name);
}

