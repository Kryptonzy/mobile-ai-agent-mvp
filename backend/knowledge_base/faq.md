# 常见问题

## 这个助手支持哪些手机能力？

当前 MVP 支持闹钟、提醒、日程查询、设备状态查询、应用打开和手机设置搜索，全部为本地模拟能力。

## 为什么要用 LangGraph？

LangGraph 适合表达有状态、多节点、可循环的 Agent 工作流。这个项目用它来管理意图路由、工具 Agent、RAG Agent、自我纠错节点和最终回答合成。

## 为什么要用 Chroma？

Chroma 用于持久化本地知识库向量，支持把业务规则、权限说明、FAQ 等文档切分后检索。没有 OpenAI API Key 时，项目会回退到本地关键词检索，保证演示流程可运行。

## LangSmith 在这里做什么？

LangSmith 用于追踪 LLM 应用的节点流转、工具调用、检索和输出。当配置 `LANGSMITH_API_KEY` 并启用 tracing 后，可以在 LangSmith 项目中查看链路。

