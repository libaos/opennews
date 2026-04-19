from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Self


def _dedupe_str_list(values: list[str] | None) -> list[str]:
    if not values:
        return []
    seen: set[str] = set()
    cleaned: list[str] = []
    for value in values:
        if not isinstance(value, str):
            continue
        normalized = value.strip()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        cleaned.append(normalized)
    return cleaned


@dataclass(slots=True)
class StockEntityMatch:
    """Entity-to-security resolution result shared by the universe and ranking steps."""

    ticker: str
    name: str
    market: str
    confidence: float
    entity_text: str
    matched_alias: str | None = None
    reasons: list[str] = field(default_factory=list)
    risk_tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticker": self.ticker,
            "name": self.name,
            "market": self.market,
            "confidence": self.confidence,
            "entity_text": self.entity_text,
            "matched_alias": self.matched_alias,
            "reasons": _dedupe_str_list(self.reasons),
            "risk_tags": _dedupe_str_list(self.risk_tags),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Self | None:
        if not data:
            return None
        return cls(
            ticker=str(data.get("ticker", "")).strip(),
            name=str(data.get("name", "")).strip(),
            market=str(data.get("market", "")).strip(),
            confidence=float(data.get("confidence", 0.0) or 0.0),
            entity_text=str(data.get("entity_text", "")).strip(),
            matched_alias=(
                str(data.get("matched_alias")).strip()
                if data.get("matched_alias") is not None
                else None
            ),
            reasons=_dedupe_str_list(data.get("reasons")),
            risk_tags=_dedupe_str_list(data.get("risk_tags")),
        )


@dataclass(slots=True)
class RecommendationCandidate:
    """Serializable candidate used by ranking, persistence, API, and UI layers."""

    ticker: str
    name: str
    market: str
    direction: str
    score: float
    confidence: float
    reasons: list[str] = field(default_factory=list)
    risk_tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticker": self.ticker,
            "name": self.name,
            "market": self.market,
            "direction": self.direction,
            "score": self.score,
            "confidence": self.confidence,
            "reasons": _dedupe_str_list(self.reasons),
            "risk_tags": _dedupe_str_list(self.risk_tags),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Self | None:
        if not data:
            return None
        return cls(
            ticker=str(data.get("ticker", "")).strip(),
            name=str(data.get("name", "")).strip(),
            market=str(data.get("market", "")).strip(),
            direction=str(data.get("direction", "")).strip(),
            score=float(data.get("score", 0.0) or 0.0),
            confidence=float(data.get("confidence", 0.0) or 0.0),
            reasons=_dedupe_str_list(data.get("reasons")),
            risk_tags=_dedupe_str_list(data.get("risk_tags")),
        )


@dataclass(slots=True)
class RecommendationSummary:
    """Nested summary fields kept under recommendation.summary."""

    headline: str | None = None
    thesis: str | None = None
    confidence_note: str | None = None

    def to_dict(self) -> dict[str, str]:
        payload: dict[str, str] = {}
        if self.headline:
            payload["headline"] = self.headline
        if self.thesis:
            payload["thesis"] = self.thesis
        if self.confidence_note:
            payload["confidence_note"] = self.confidence_note
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Self:
        if not data:
            return cls()
        return cls(
            headline=str(data.get("headline")).strip() if data.get("headline") else None,
            thesis=str(data.get("thesis")).strip() if data.get("thesis") else None,
            confidence_note=(
                str(data.get("confidence_note")).strip()
                if data.get("confidence_note")
                else None
            ),
        )


@dataclass(slots=True)
class RecommendationPayload:
    """Top-level nested recommendation object persisted in record payloads."""

    stock_candidates: list[RecommendationCandidate] = field(default_factory=list)
    primary_ticker: str | None = None
    summary: RecommendationSummary = field(default_factory=RecommendationSummary)
    risk_tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "stock_candidates": [candidate.to_dict() for candidate in self.stock_candidates],
            "summary": self.summary.to_dict(),
            "risk_tags": _dedupe_str_list(self.risk_tags),
        }
        if self.primary_ticker:
            payload["primary_ticker"] = self.primary_ticker
        return payload

    @classmethod
    def empty(
        cls,
        *,
        risk_tags: list[str] | None = None,
        summary: RecommendationSummary | None = None,
    ) -> Self:
        return cls(
            stock_candidates=[],
            primary_ticker=None,
            summary=summary or RecommendationSummary(),
            risk_tags=_dedupe_str_list(risk_tags),
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Self:
        if not data:
            return cls.empty()
        candidates = [
            candidate
            for item in data.get("stock_candidates", [])
            if isinstance(item, dict)
            for candidate in [RecommendationCandidate.from_dict(item)]
            if candidate is not None
        ]
        primary_ticker = str(data.get("primary_ticker")).strip() if data.get("primary_ticker") else None
        return cls(
            stock_candidates=candidates,
            primary_ticker=primary_ticker,
            summary=RecommendationSummary.from_dict(data.get("summary")),
            risk_tags=_dedupe_str_list(data.get("risk_tags")),
        )
