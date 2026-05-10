export type Intent = "phone" | "task" | "rag" | "mixed" | "unknown";

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
};

export type ToolCallRecord = {
  name: string;
  args: Record<string, unknown>;
  result: Record<string, unknown>;
};

export type RagSource = {
  title: string;
  source: string;
  chunk_id: string;
  content: string;
  score: number | null;
};

export type SelfCheckResult = {
  passed: boolean;
  reason: string;
  retry_query: string | null;
  attempts: number;
};

export type ChatResponse = {
  answer: string;
  intent: Intent;
  route_trace: string[];
  tool_calls: ToolCallRecord[];
  rag_sources: RagSource[];
  self_check: SelfCheckResult | null;
  state_snapshot: {
    session_id: string;
    message_count: number;
    rag_attempts: number;
    errors: string[];
  };
};

export type ReindexResponse = {
  document_count: number;
  chunk_count: number;
  collection_name: string;
  mode: "chroma" | "keyword";
};

