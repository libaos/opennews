"""OpenNews LLM Client — 通用 OpenAI-compatible REST 客户端。"""
from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
import yaml

logger = logging.getLogger(__name__)

_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "llm.yaml"
_RETRYABLE_HTTP_STATUS = {429, 500, 502, 503, 504}


@dataclass(slots=True)
class LLMConfig:
    """LLM 连接与行为配置。"""

    provider: str = "openai"
    base_url: str | None = None
    api_key: str | None = None
    model: str = "gpt-4o-mini"
    temperature: float = 0.1
    max_tokens: int = 4096
    timeout: int = 60
    topic_refine_enabled: bool = True
    topic_refine_max_retries: int = 2
    topic_refine_system_prompt: str = ""
    topic_refine_user_prompt_template: str = ""

    @classmethod
    def load(cls, path: str | Path | None = None) -> "LLMConfig":
        """从 YAML 文件加载配置，环境变量可覆盖关键字段。"""
        cfg_path = Path(path) if path else _DEFAULT_CONFIG_PATH
        raw: dict = {}
        if cfg_path.exists():
            with open(cfg_path, "r", encoding="utf-8") as f:
                raw = yaml.safe_load(f) or {}
            logger.info("loaded LLM config from %s", cfg_path)
        else:
            logger.warning("LLM config not found at %s, using defaults", cfg_path)

        # 环境变量覆盖
        api_key = os.getenv("LLM_API_KEY") or raw.get("api_key")
        base_url = os.getenv("LLM_BASE_URL") or raw.get("base_url")
        model = os.getenv("LLM_MODEL") or raw.get("model", "gpt-4o-mini")

        topic_refine = raw.get("topic_refine", {})

        return cls(
            provider=raw.get("provider", "openai"),
            base_url=base_url if base_url else None,
            api_key=api_key if api_key else None,
            model=model,
            temperature=float(raw.get("temperature", 0.1)),
            max_tokens=int(raw.get("max_tokens", 4096)),
            timeout=int(raw.get("timeout", 60)),
            topic_refine_enabled=raw.get("topic_refine_enabled", True),
            topic_refine_max_retries=int(raw.get("topic_refine_max_retries", 2)),
            topic_refine_system_prompt=topic_refine.get("system_prompt", ""),
            topic_refine_user_prompt_template=topic_refine.get("user_prompt_template", ""),
        )


class LLMClient:
    """OpenAI-compatible 的 LLM 客户端（基于 httpx）。"""

    def __init__(self, config: LLMConfig | None = None):
        self.config = config or LLMConfig.load()
        self._client: httpx.Client | None = None

    @staticmethod
    def _coerce_text(value: Any) -> str:
        if isinstance(value, str):
            return value.strip()
        return ""

    @classmethod
    def _extract_content_text(cls, content: Any) -> str:
        """从 content 字段中提取可读文本。"""
        if isinstance(content, str):
            return content.strip()

        if isinstance(content, list):
            parts: list[str] = []
            for item in content:
                text = ""
                if isinstance(item, str):
                    text = item.strip()
                elif isinstance(item, dict):
                    text = (
                        cls._coerce_text(item.get("text"))
                        or cls._coerce_text(item.get("content"))
                        or cls._coerce_text(item.get("value"))
                    )
                if text:
                    parts.append(text)
            return "\n".join(parts).strip()

        return ""

    @staticmethod
    def _uses_max_completion_tokens(model: str) -> bool:
        """推理模型（GPT-5/o*）优先使用 max_completion_tokens。"""
        m = (model or "").lower()
        return m.startswith("gpt-5") or m.startswith(("o1", "o3", "o4"))

    def _resolve_chat_url(self) -> str:
        base = (self.config.base_url or "https://api.openai.com/v1").rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        return f"{base}/chat/completions"

    def _get_client(self) -> httpx.Client:
        if self._client is None:
            if not self.config.api_key:
                raise RuntimeError("LLM api_key is not configured")

            headers = {
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
                # 对齐常见桌面客户端 UA，降低网关策略误判概率
                "User-Agent": "Cherry Studio/1.0",
            }
            self._client = httpx.Client(headers=headers, timeout=self.config.timeout)
            logger.info(
                "initialized LLM REST client: model=%s, chat_url=%s",
                self.config.model,
                self._resolve_chat_url(),
            )
        return self._client

    @classmethod
    def _extract_text_from_response(cls, data: dict[str, Any]) -> str:
        choices = data.get("choices")
        if isinstance(choices, list) and choices:
            first = choices[0] if isinstance(choices[0], dict) else {}
            message = first.get("message") if isinstance(first, dict) else None

            if isinstance(message, dict):
                text = cls._extract_content_text(message.get("content"))
                if text:
                    return text

                refusal = cls._coerce_text(message.get("refusal"))
                if refusal:
                    raise RuntimeError(f"LLM returned refusal: {refusal[:200]}")

                if message.get("tool_calls"):
                    raise RuntimeError("LLM returned tool_calls without text content")

                reasoning = (
                    cls._extract_content_text(message.get("reasoning_content"))
                    or cls._coerce_text(message.get("reasoning"))
                )
                if reasoning:
                    raise RuntimeError("LLM returned reasoning content without final text")

            # 兼容部分网关旧格式
            choice_text = cls._coerce_text(first.get("text")) if isinstance(first, dict) else ""
            if choice_text:
                return choice_text

        # 兼容部分 OpenAI-compatible 网关的非标准字段
        for key in ("output_text", "text", "response", "content"):
            text = cls._extract_content_text(data.get(key))
            if text:
                return text

        preview = json.dumps(data, ensure_ascii=False)[:400]
        raise RuntimeError(f"LLM returned empty assistant content: {preview}")

    @classmethod
    def _extract_delta_text(cls, delta: Any) -> str:
        """从流式 chunk 的 delta 中提取增量文本（保留空格，不做 strip）。"""
        if isinstance(delta, str):
            return delta

        if isinstance(delta, list):
            parts: list[str] = []
            for item in delta:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    text = item.get("text") or item.get("content") or item.get("value")
                    if isinstance(text, str):
                        parts.append(text)
            return "".join(parts)

        if isinstance(delta, dict):
            text = delta.get("text") or delta.get("content") or delta.get("value")
            if isinstance(text, str):
                return text

        return ""

    def _build_payload(self, system: str, user: str, *, stream: bool, **kwargs) -> dict[str, Any]:
        model = kwargs.get("model", self.config.model)
        max_out_tokens = int(kwargs.get("max_tokens", self.config.max_tokens))
        payload: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": kwargs.get("temperature", self.config.temperature),
            "stream": stream,
        }
        if self._uses_max_completion_tokens(model):
            payload["max_completion_tokens"] = max_out_tokens
        else:
            payload["max_tokens"] = max_out_tokens
        return payload

    def _chat_stream_once(self, client: httpx.Client, chat_url: str, payload: dict[str, Any]) -> str:
        text_parts: list[str] = []
        with client.stream("POST", chat_url, json=payload) as resp:
            if resp.status_code >= 400:
                body_preview = (resp.read().decode("utf-8", errors="ignore") or "")[:300]
                raise RuntimeError(f"LLM HTTP {resp.status_code}: {body_preview}")

            for raw_line in resp.iter_lines():
                if raw_line is None:
                    continue
                line = raw_line.decode() if isinstance(raw_line, bytes) else str(raw_line)
                line = line.strip()
                if not line or not line.startswith("data:"):
                    continue

                data_str = line[5:].strip()
                if data_str == "[DONE]":
                    break

                try:
                    chunk = json.loads(data_str)
                except json.JSONDecodeError:
                    continue

                choices = chunk.get("choices")
                if not isinstance(choices, list) or not choices:
                    continue

                first = choices[0] if isinstance(choices[0], dict) else {}
                delta = first.get("delta") if isinstance(first, dict) else None
                if isinstance(delta, dict):
                    piece = self._extract_delta_text(delta.get("content"))
                    if piece:
                        text_parts.append(piece)

        final_text = "".join(text_parts).strip()
        if final_text:
            return final_text
        raise RuntimeError("LLM stream returned no text content")

    def _chat_non_stream_once(self, client: httpx.Client, chat_url: str, payload: dict[str, Any]) -> str:
        resp = client.post(chat_url, json=payload)
        if resp.status_code >= 400:
            body_preview = (resp.text or "")[:300]
            raise RuntimeError(f"LLM HTTP {resp.status_code}: {body_preview}")
        data = resp.json()
        return self._extract_text_from_response(data)

    def chat(self, system: str, user: str, **kwargs) -> str:
        """发送一次 chat completions 请求，返回 assistant 回复文本。

        优先使用流式模式（兼容 sub2api 在非流式下 content 为空的问题），
        失败后回退到非流式解析；可重试错误会自动指数退避重试。
        """
        client = self._get_client()
        chat_url = self._resolve_chat_url()

        stream_payload = self._build_payload(system, user, stream=True, **kwargs)
        non_stream_payload = self._build_payload(system, user, stream=False, **kwargs)

        max_retries = 3
        for attempt in range(max_retries):
            try:
                try:
                    return self._chat_stream_once(client, chat_url, stream_payload)
                except Exception as stream_err:
                    logger.warning("LLM stream mode failed, fallback to non-stream: %s", str(stream_err)[:160])
                    return self._chat_non_stream_once(client, chat_url, non_stream_payload)

            except Exception as e:
                err_str = str(e)
                retryable = (
                    isinstance(e, (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError))
                    or any(code in err_str for code in ("429", "500", "502", "503", "504"))
                    or "empty assistant content" in err_str
                    or "contains no choices" in err_str
                    or "stream returned no text content" in err_str
                )

                if retryable and attempt < max_retries - 1:
                    wait = 3 * (2 ** attempt)  # 3s, 6s, 12s
                    logger.warning(
                        "LLM request failed (attempt %d/%d), retrying in %ds: %s",
                        attempt + 1,
                        max_retries,
                        wait,
                        err_str[:120],
                    )
                    time.sleep(wait)
                    continue
                raise
