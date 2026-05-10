from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Runtime configuration loaded from environment or .env."""

    app_name: str = "多智能体意图协同调度系统"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4.1-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    ai_assistant_use_llm: bool = False
    langsmith_tracing: bool = False
    langsmith_project: str = "mobile-ai-agent-mvp"
    chroma_persist_dir: Path = BASE_DIR / "data" / "chroma"
    knowledge_base_dir: Path = BASE_DIR / "knowledge_base"
    rag_collection_name: str = "mobile_assistant_knowledge"
    rag_top_k: int = 4
    rag_max_attempts: int = 2

    model_config = SettingsConfigDict(
        env_file=BASE_DIR.parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def llm_enabled(self) -> bool:
        return bool(self.openai_api_key and self.ai_assistant_use_llm)


@lru_cache
def get_settings() -> Settings:
    return Settings()

