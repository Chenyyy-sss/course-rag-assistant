from __future__ import annotations

from typing import Protocol, Sequence

import httpx

from app.core.vector_store import SearchHit


class AnswerGenerationError(RuntimeError):
    pass


class AnswerGenerator(Protocol):
    name: str

    def generate(self, question: str, hits: Sequence[SearchHit]) -> str: ...


def build_grounded_prompt(question: str, hits: Sequence[SearchHit]) -> str:
    evidence = "\n\n".join(
        f"[{index}] 文件：{hit.metadata.get('filename', '未知')}，"
        f"第 {hit.metadata.get('page', 1)} 页\n{hit.text}"
        for index, hit in enumerate(hits, start=1)
    )
    return f"""你是课程资料问答助手。只能依据下方检索证据回答。
如果证据不足，明确说“资料中没有足够信息”，不要使用外部常识补全。
回答中的事实后必须标注对应引用编号，例如 [1]；最后不需要重复列参考文献。

问题：{question}

检索证据：
{evidence}
"""


class ExtractiveAnswerGenerator:
    """No-key fallback: expose retrieved evidence as a grounded answer."""

    name = "extractive"

    def generate(self, question: str, hits: Sequence[SearchHit]) -> str:
        if not hits:
            return "当前知识库中没有可用于回答该问题的资料。"
        lines = ["根据知识库中检索到的内容："]
        for index, hit in enumerate(hits[:3], start=1):
            excerpt = " ".join(hit.text.split())
            if len(excerpt) > 260:
                excerpt = excerpt[:260].rstrip() + "…"
            lines.append(f"- {excerpt} [{index}]")
        lines.append("如需更自然的综合回答，可在 .env 中配置 OpenAI 兼容大模型。")
        return "\n".join(lines)


class OpenAICompatibleAnswerGenerator:
    name = "openai_compatible"

    def __init__(self, base_url: str, api_key: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model

    def generate(self, question: str, hits: Sequence[SearchHit]) -> str:
        if not hits:
            return "当前知识库中没有可用于回答该问题的资料。"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json={
                    "model": self.model,
                    "temperature": 0.1,
                    "messages": [
                        {"role": "system", "content": "严格基于检索证据回答并保留引用。"},
                        {"role": "user", "content": build_grounded_prompt(question, hits)},
                    ],
                },
                timeout=60.0,
            )
            response.raise_for_status()
            return str(response.json()["choices"][0]["message"]["content"]).strip()
        except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            raise AnswerGenerationError(f"大模型调用失败：{exc}") from exc


def create_answer_generator(
    provider: str, *, base_url: str, api_key: str, model: str
) -> AnswerGenerator:
    normalized = provider.strip().lower()
    if normalized == "extractive":
        return ExtractiveAnswerGenerator()
    if normalized == "openai_compatible":
        return OpenAICompatibleAnswerGenerator(base_url, api_key, model)
    raise ValueError(f"未知 LLM provider：{provider}")

