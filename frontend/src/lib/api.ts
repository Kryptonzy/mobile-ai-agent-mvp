import type { ChatResponse, ReindexResponse } from "../types/assistant";

export async function sendChat(sessionId: string, message: string): Promise<ChatResponse> {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message })
  });

  if (!response.ok) {
    throw new Error(`聊天请求失败：${response.status}`);
  }
  return response.json();
}

export async function reindexKnowledge(): Promise<ReindexResponse> {
  const response = await fetch("/api/rag/reindex", { method: "POST" });
  if (!response.ok) {
    throw new Error(`重建知识库失败：${response.status}`);
  }
  return response.json();
}

export async function fetchGraphMermaid(): Promise<string> {
  const response = await fetch("/api/graph/mermaid");
  if (!response.ok) {
    throw new Error(`获取状态图失败：${response.status}`);
  }
  const data = (await response.json()) as { mermaid: string };
  return data.mermaid;
}

