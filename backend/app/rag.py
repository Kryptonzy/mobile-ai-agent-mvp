from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import Settings


TOKEN_PATTERN = re.compile(r"[\w\u4e00-\u9fff]+", re.UNICODE)


@dataclass
class RagChunk:
    title: str
    source: str
    chunk_id: str
    content: str
    score: float | None = None


class RagService:
    """Chroma-backed RAG with a keyword fallback for no-key local demos."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.mode = "keyword"
        self._chunks: list[RagChunk] = []
        self._collection: Any | None = None
        self._embedding: Any | None = None
        self._try_init_chroma()

    @property
    def collection_name(self) -> str:
        return self.settings.rag_collection_name

    def _try_init_chroma(self) -> None:
        if not self.settings.openai_api_key:
            return
        try:
            import chromadb
            from langchain_openai import OpenAIEmbeddings

            self.settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
            client = chromadb.PersistentClient(path=str(self.settings.chroma_persist_dir))
            self._embedding = OpenAIEmbeddings(
                model=self.settings.openai_embedding_model,
                api_key=self.settings.openai_api_key,
            )
            self._collection = client.get_or_create_collection(name=self.collection_name)
            self.mode = "chroma"
        except Exception:
            self.mode = "keyword"
            self._collection = None
            self._embedding = None

    def reindex(self) -> dict[str, Any]:
        docs = self._load_documents()
        chunks = self._split_documents(docs)
        self._chunks = chunks

        if self.mode == "chroma" and self._collection is not None and self._embedding is not None:
            ids = [chunk.chunk_id for chunk in chunks]
            documents = [chunk.content for chunk in chunks]
            metadatas = [{"title": chunk.title, "source": chunk.source} for chunk in chunks]
            embeddings = self._embedding.embed_documents(documents) if documents else []
            if ids:
                self._collection.upsert(
                    ids=ids,
                    documents=documents,
                    metadatas=metadatas,
                    embeddings=embeddings,
                )

        return {
            "document_count": len(docs),
            "chunk_count": len(chunks),
            "collection_name": self.collection_name,
            "mode": self.mode,
        }

    def search(self, query: str, top_k: int | None = None) -> list[RagChunk]:
        top_k = top_k or self.settings.rag_top_k
        if not self._chunks:
            self.reindex()

        if self.mode == "chroma" and self._collection is not None and self._embedding is not None:
            try:
                query_embedding = self._embedding.embed_query(query)
                results = self._collection.query(
                    query_embeddings=[query_embedding],
                    n_results=top_k,
                    include=["documents", "metadatas", "distances"],
                )
                return self._from_chroma_results(results)
            except Exception:
                return self._keyword_search(query, top_k)

        return self._keyword_search(query, top_k)

    def _load_documents(self) -> list[tuple[Path, str]]:
        directory = self.settings.knowledge_base_dir
        directory.mkdir(parents=True, exist_ok=True)
        return [(path, path.read_text(encoding="utf-8")) for path in sorted(directory.glob("*.md"))]

    def _split_documents(self, docs: list[tuple[Path, str]]) -> list[RagChunk]:
        chunks: list[RagChunk] = []
        for path, content in docs:
            title = self._extract_title(content, path.stem)
            paragraphs = [p.strip() for p in re.split(r"\n\s*\n", content) if p.strip()]
            buffer = ""
            chunk_index = 0
            for paragraph in paragraphs:
                if len(buffer) + len(paragraph) > 800 and buffer:
                    chunks.append(
                        RagChunk(
                            title=title,
                            source=path.name,
                            chunk_id=f"{path.stem}-{chunk_index}",
                            content=buffer.strip(),
                        )
                    )
                    chunk_index += 1
                    buffer = ""
                buffer += paragraph + "\n\n"
            if buffer.strip():
                chunks.append(
                    RagChunk(
                        title=title,
                        source=path.name,
                        chunk_id=f"{path.stem}-{chunk_index}",
                        content=buffer.strip(),
                    )
                )
        return chunks

    def _extract_title(self, content: str, fallback: str) -> str:
        for line in content.splitlines():
            if line.startswith("# "):
                return line.removeprefix("# ").strip()
        return fallback

    def _from_chroma_results(self, results: dict[str, Any]) -> list[RagChunk]:
        chunks: list[RagChunk] = []
        docs = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        ids = results.get("ids", [[]])[0]
        for idx, document in enumerate(docs):
            metadata = metadatas[idx] if idx < len(metadatas) else {}
            distance = distances[idx] if idx < len(distances) else None
            score = None if distance is None else max(0.0, 1.0 - float(distance))
            chunks.append(
                RagChunk(
                    title=metadata.get("title", "知识库片段"),
                    source=metadata.get("source", "unknown"),
                    chunk_id=ids[idx] if idx < len(ids) else f"chroma-{idx}",
                    content=document,
                    score=score,
                )
            )
        return chunks

    def _keyword_search(self, query: str, top_k: int) -> list[RagChunk]:
        query_tokens = set(self._tokenize(query))
        if not query_tokens:
            return []

        scored: list[RagChunk] = []
        for chunk in self._chunks:
            chunk_tokens = set(self._tokenize(chunk.content + " " + chunk.title))
            overlap = query_tokens.intersection(chunk_tokens)
            score = len(overlap) / math.sqrt(max(1, len(query_tokens) * len(chunk_tokens)))
            if score > 0:
                scored.append(
                    RagChunk(
                        title=chunk.title,
                        source=chunk.source,
                        chunk_id=chunk.chunk_id,
                        content=chunk.content,
                        score=round(score, 4),
                    )
                )
        return sorted(scored, key=lambda item: item.score or 0, reverse=True)[:top_k]

    def _tokenize(self, text: str) -> list[str]:
        raw = TOKEN_PATTERN.findall(text.lower())
        tokens: list[str] = []
        for item in raw:
            tokens.append(item)
            if re.search(r"[\u4e00-\u9fff]", item):
                tokens.extend([item[i : i + 2] for i in range(max(0, len(item) - 1))])
        return tokens

