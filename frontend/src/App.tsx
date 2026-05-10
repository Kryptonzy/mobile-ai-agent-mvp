import { useEffect, useMemo, useState } from "react";

import { ChatPanel } from "./components/ChatPanel";
import { PhoneSimulator } from "./components/PhoneSimulator";
import { TracePanel } from "./components/TracePanel";
import { fetchGraphMermaid, reindexKnowledge, sendChat } from "./lib/api";
import type { ChatMessage, ChatResponse, ReindexResponse } from "./types/assistant";

function createSessionId() {
  const existing = window.localStorage.getItem("mobile-ai-session-id");
  if (existing) return existing;
  const next = window.crypto?.randomUUID?.() ?? `session-${Date.now()}`;
  window.localStorage.setItem("mobile-ai-session-id", next);
  return next;
}

const welcome: ChatMessage = {
  id: "welcome",
  role: "assistant",
  content:
    "你好，我是手机 AI 助理调度台。你可以让我设置闹钟、创建提醒、查询日程，也可以问我本地知识库里的权限和业务规则。"
};

export default function App() {
  const sessionId = useMemo(createSessionId, []);
  const [messages, setMessages] = useState<ChatMessage[]>([welcome]);
  const [latest, setLatest] = useState<ChatResponse | null>(null);
  const [mermaid, setMermaid] = useState("");
  const [reindexResult, setReindexResult] = useState<ReindexResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isReindexing, setIsReindexing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchGraphMermaid()
      .then(setMermaid)
      .catch(() => setMermaid("flowchart TD\n  client[Frontend] --> api[FastAPI]\n  api --> graph[LangGraph]"));
  }, []);

  async function handleSend(content: string) {
    const userMessage: ChatMessage = { id: `user-${Date.now()}`, role: "user", content };
    setMessages((current) => [...current, userMessage]);
    setIsLoading(true);
    setError(null);

    try {
      const response = await sendChat(sessionId, content);
      setLatest(response);
      setMessages((current) => [
        ...current,
        { id: `assistant-${Date.now()}`, role: "assistant", content: response.answer }
      ]);
    } catch (requestError) {
      const message = requestError instanceof Error ? requestError.message : "请求失败";
      setError(message);
      setMessages((current) => [
        ...current,
        {
          id: `assistant-error-${Date.now()}`,
          role: "assistant",
          content: `后端暂时不可用：${message}。请确认 FastAPI 服务已在 8000 端口启动。`
        }
      ]);
    } finally {
      setIsLoading(false);
    }
  }

  async function handleReindex() {
    setIsReindexing(true);
    setError(null);
    try {
      const result = await reindexKnowledge();
      setReindexResult(result);
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "重建知识库失败");
    } finally {
      setIsReindexing(false);
    }
  }

  return (
    <main className="app-shell">
      <PhoneSimulator latest={latest} />
      <ChatPanel messages={messages} isLoading={isLoading} onSend={handleSend} />
      <TracePanel
        latest={latest}
        mermaid={mermaid}
        reindexResult={reindexResult}
        isReindexing={isReindexing}
        onReindex={handleReindex}
      />
      {error && <div className="toast" role="status">{error}</div>}
    </main>
  );
}

