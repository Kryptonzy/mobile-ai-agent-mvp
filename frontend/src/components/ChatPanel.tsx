import { FormEvent, useState } from "react";
import { Bot, Loader2, Send, UserRound } from "lucide-react";

import type { ChatMessage } from "../types/assistant";

type ChatPanelProps = {
  messages: ChatMessage[];
  isLoading: boolean;
  onSend: (message: string) => Promise<void>;
};

const examples = [
  "帮我明早 8 点设个闹钟，并提醒我带电脑",
  "这个助手支持哪些手机权限？",
  "先查一下我今天安排，再帮我规划晚上学习 LangGraph",
  "知识库里有没有真实读取短信的说明？"
];

export function ChatPanel({ messages, isLoading, onSend }: ChatPanelProps) {
  const [draft, setDraft] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = draft.trim();
    if (!value || isLoading) return;
    setDraft("");
    await onSend(value);
  }

  return (
    <section className="chat-panel" aria-label="聊天主界面">
      <div className="chat-header">
        <div>
          <h1>手机 AI 助理调度台</h1>
          <p>LangGraph 多智能体意图协同、Tool Calling 与 RAG 自检演示</p>
        </div>
        <div className="live-indicator">
          <span />
          Local Demo
        </div>
      </div>

      <div className="message-list">
        {messages.map((message) => (
          <article className={`message-row ${message.role}`} key={message.id}>
            <div className="avatar" aria-hidden="true">
              {message.role === "assistant" ? <Bot size={18} /> : <UserRound size={18} />}
            </div>
            <div className="message-bubble">
              {message.content.split("\n").map((line, index) => (
                <p key={`${message.id}-${index}`}>{line || "\u00a0"}</p>
              ))}
            </div>
          </article>
        ))}
        {isLoading && (
          <article className="message-row assistant">
            <div className="avatar" aria-hidden="true">
              <Loader2 size={18} className="spin" />
            </div>
            <div className="message-bubble muted">正在调度状态图...</div>
          </article>
        )}
      </div>

      <div className="example-strip" aria-label="演示问题">
        {examples.map((example) => (
          <button type="button" key={example} onClick={() => setDraft(example)} disabled={isLoading}>
            {example}
          </button>
        ))}
      </div>

      <form className="composer" onSubmit={handleSubmit}>
        <textarea
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="输入一个手机助理任务或知识库问题..."
          rows={2}
        />
        <button type="submit" disabled={isLoading || !draft.trim()} aria-label="发送消息">
          {isLoading ? <Loader2 size={18} className="spin" /> : <Send size={18} />}
          发送
        </button>
      </form>
    </section>
  );
}

