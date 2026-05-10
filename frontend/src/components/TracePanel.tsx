import { Database, GitBranch, RefreshCw, ShieldCheck, Wrench } from "lucide-react";

import type { ChatResponse, ReindexResponse } from "../types/assistant";

type TracePanelProps = {
  latest: ChatResponse | null;
  mermaid: string;
  reindexResult: ReindexResponse | null;
  isReindexing: boolean;
  onReindex: () => Promise<void>;
};

export function TracePanel({ latest, mermaid, reindexResult, isReindexing, onReindex }: TracePanelProps) {
  return (
    <aside className="trace-panel" aria-label="状态追踪面板">
      <div className="panel-section">
        <div className="panel-title">
          <GitBranch size={18} />
          <span>节点流转</span>
        </div>
        <ol className="trace-list">
          {(latest?.route_trace ?? ["intent_router", "等待输入"]).map((node, index) => (
            <li key={`${node}-${index}`}>
              <span>{index + 1}</span>
              <strong>{node}</strong>
            </li>
          ))}
        </ol>
      </div>

      <div className="panel-section">
        <div className="panel-title">
          <Wrench size={18} />
          <span>工具调用</span>
        </div>
        <div className="tool-list">
          {(latest?.tool_calls ?? []).length === 0 ? (
            <p className="empty-text">暂无工具调用</p>
          ) : (
            latest?.tool_calls.map((tool, index) => (
              <details key={`${tool.name}-${index}`} open>
                <summary>{tool.name}</summary>
                <pre>{JSON.stringify({ args: tool.args, result: tool.result }, null, 2)}</pre>
              </details>
            ))
          )}
        </div>
      </div>

      <div className="panel-section">
        <div className="panel-title">
          <Database size={18} />
          <span>RAG 来源</span>
          <button className="icon-button" type="button" onClick={onReindex} disabled={isReindexing} aria-label="重建知识库">
            <RefreshCw size={16} className={isReindexing ? "spin" : ""} />
          </button>
        </div>
        {reindexResult && (
          <p className="index-note">
            {reindexResult.mode} · {reindexResult.document_count} docs · {reindexResult.chunk_count} chunks
          </p>
        )}
        <div className="source-list">
          {(latest?.rag_sources ?? []).length === 0 ? (
            <p className="empty-text">暂无检索来源</p>
          ) : (
            latest?.rag_sources.map((source) => (
              <article key={source.chunk_id}>
                <strong>{source.title}</strong>
                <span>{source.source}</span>
                <p>{source.content.slice(0, 150)}...</p>
              </article>
            ))
          )}
        </div>
      </div>

      <div className="panel-section">
        <div className="panel-title">
          <ShieldCheck size={18} />
          <span>自我纠错</span>
        </div>
        <div className={`self-check ${latest?.self_check?.passed ? "pass" : "idle"}`}>
          <strong>{latest?.self_check ? (latest.self_check.passed ? "通过" : "需降级") : "等待 RAG"}</strong>
          <p>{latest?.self_check?.reason ?? "RAG 节点运行后会检查来源与回答可信度。"}</p>
        </div>
      </div>

      <details className="graph-code">
        <summary>Mermaid 状态图</summary>
        <pre>{mermaid || "加载中..."}</pre>
      </details>
    </aside>
  );
}

