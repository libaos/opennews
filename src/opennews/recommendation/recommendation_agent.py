from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import TYPE_CHECKING, Any

from opennews.recommendation.models import (
    RecommendationCandidate,
    RecommendationPayload,
    RecommendationSummary,
    StockEntityMatch,
)

if TYPE_CHECKING:
    from opennews.agents.memory_agent import TopicTrend


CATEGORY_WEIGHTS = {
    "company_event": 20.0,
    "financial_market": 8.0,
    "industry_trend": 6.0,
    "policy_regulation": 4.0,
    "macro_economy": 2.0,
}


def _clamp(value: float, lower: float = 0.0, upper: float = 100.0) -> float:
    return max(lower, min(upper, value))


@dataclass(slots=True)
class RecommendationInputs:
    entity_matches: list[StockEntityMatch] = field(default_factory=list)
    classification: dict[str, Any] = field(default_factory=dict)
    features: dict[str, float] = field(default_factory=dict)
    report: dict[str, Any] = field(default_factory=dict)
    topic_trend: "TopicTrend | dict[str, Any] | None" = None
    title: str = ""
    document_text: str = ""


class RecommendationAgent:
    """Heuristic candidate ranking that reuses existing pipeline signals."""

    def __init__(
        self,
        *,
        entity_weight: float = 42.0,
        classification_weight: float = 20.0,
        price_signal_weight: float = 16.0,
        market_impact_weight: float = 10.0,
        report_weight: float = 8.0,
        trend_weight: float = 4.0,
        primary_score_threshold: float = 75.0,
        primary_confidence_threshold: float = 0.85,
    ) -> None:
        self.entity_weight = entity_weight
        self.classification_weight = classification_weight
        self.price_signal_weight = price_signal_weight
        self.market_impact_weight = market_impact_weight
        self.report_weight = report_weight
        self.trend_weight = trend_weight
        self.primary_score_threshold = primary_score_threshold
        self.primary_confidence_threshold = primary_confidence_threshold

    def recommend(self, inputs: RecommendationInputs) -> RecommendationPayload:
        if not inputs.entity_matches:
            return RecommendationPayload.empty(
                risk_tags=["no-listed-security-match"],
                summary=RecommendationSummary(
                    headline="No stock candidates",
                    thesis="No listed security mapping cleared the ranking stage.",
                ),
            )

        trend = self._coerce_trend(inputs.topic_trend)
        candidates = [
            self._score_match(
                match=match,
                classification=inputs.classification,
                features=inputs.features,
                report=inputs.report,
                trend=trend,
            )
            for match in inputs.entity_matches
        ]
        candidates.sort(key=lambda candidate: (-candidate.score, -candidate.confidence, candidate.ticker))
        degradation_tags = self._collect_degradation_tags(inputs, candidates)
        if self._should_return_empty(degradation_tags):
            return RecommendationPayload.empty(
                risk_tags=degradation_tags,
                summary=RecommendationSummary(
                    headline="Recommendation suppressed",
                    thesis="Signals were too weak or too ambiguous for even exploratory candidates.",
                    confidence_note=", ".join(degradation_tags),
                ),
            )

        if degradation_tags:
            candidates = self._mark_exploratory_candidates(candidates, degradation_tags)
        primary_ticker = self._pick_primary_ticker(candidates, degradation_tags)

        top_candidate = candidates[0]
        top_reasons = ", ".join(top_candidate.reasons[:3]) or "ranking signals available"
        summary = RecommendationSummary(
            headline=f"Top candidate: {top_candidate.ticker}",
            thesis=f"{top_candidate.name} ranked first because {top_reasons}.",
            confidence_note=self._build_confidence_note(top_candidate, degradation_tags),
        )
        top_level_risk_tags = sorted(
            {tag for candidate in candidates for tag in candidate.risk_tags}.union(degradation_tags)
        )

        return RecommendationPayload(
            stock_candidates=candidates,
            primary_ticker=primary_ticker,
            summary=summary,
            risk_tags=top_level_risk_tags,
        )

    def _score_match(
        self,
        *,
        match: StockEntityMatch,
        classification: dict[str, Any],
        features: dict[str, float],
        report: dict[str, Any],
        trend: dict[str, Any],
    ) -> RecommendationCandidate:
        category = str(classification.get("category", "unknown"))
        category_bonus = CATEGORY_WEIGHTS.get(category, 0.0)
        classification_confidence = float(classification.get("confidence", 0.0) or 0.0)
        classification_bonus = category_bonus * classification_confidence

        price_signal = self._feature_score(features.get("price_signal"))
        market_impact = self._feature_score(features.get("market_impact"))
        report_score = _clamp(float(report.get("final_score", 0.0) or 0.0))
        trend_bonus = self._trend_bonus(trend.get("trend_direction", "stable"))
        ambiguity_penalty = 4.0 if "entity-ambiguous" in match.risk_tags else 0.0

        score = (
            match.confidence * self.entity_weight
            + classification_bonus
            + price_signal * self.price_signal_weight
            + market_impact * self.market_impact_weight
            + (report_score / 100.0) * self.report_weight
            + trend_bonus * self.trend_weight
            - ambiguity_penalty
        )
        score = round(_clamp(score), 2)

        reasons = list(match.reasons)
        if category == "company_event":
            reasons.append("classified as company_event")
        elif category != "unknown":
            reasons.append(f"classified as {category}")
        if price_signal >= 0.75:
            reasons.append("strong price_signal")
        if market_impact >= 0.7:
            reasons.append("elevated market_impact")
        if report_score >= 65.0:
            reasons.append("high report final_score")
        if trend.get("trend_direction") == "rising":
            reasons.append("topic trend is rising")
        elif trend.get("trend_direction") == "falling":
            reasons.append("topic trend is falling")

        return RecommendationCandidate(
            ticker=match.ticker,
            name=match.name,
            market=match.market,
            direction=self._derive_direction(
                price_signal=price_signal,
                market_impact=market_impact,
                report_score=report_score,
                trend_direction=trend.get("trend_direction", "stable"),
            ),
            score=score,
            confidence=round(match.confidence, 4),
            reasons=reasons,
            risk_tags=list(match.risk_tags),
        )

    def _pick_primary_ticker(
        self,
        candidates: list[RecommendationCandidate],
        degradation_tags: list[str],
    ) -> str | None:
        if not candidates:
            return None
        if degradation_tags:
            return None
        top_candidate = candidates[0]
        if "entity-ambiguous" in top_candidate.risk_tags:
            return None
        if top_candidate.score < self.primary_score_threshold:
            return None
        if top_candidate.confidence < self.primary_confidence_threshold:
            return None
        return top_candidate.ticker

    def _feature_score(self, raw_value: Any) -> float:
        value = float(raw_value or 0.0)
        if value <= 0.0:
            return 0.0
        if value <= 1.0:
            return _clamp(value, 0.0, 1.0)
        return _clamp((value - 1.0) / 4.0, 0.0, 1.0)

    def _trend_bonus(self, direction: str) -> float:
        if direction == "rising":
            return 1.0
        if direction == "falling":
            return -0.5
        return 0.0

    def _derive_direction(
        self,
        *,
        price_signal: float,
        market_impact: float,
        report_score: float,
        trend_direction: str,
    ) -> str:
        bias = (price_signal - 0.5) * 2.0 + (market_impact - 0.5)
        if report_score >= 70.0:
            bias += 0.3
        elif report_score <= 35.0:
            bias -= 0.3
        if trend_direction == "rising":
            bias += 0.4
        elif trend_direction == "falling":
            bias -= 0.4

        if bias >= 0.75:
            return "bullish"
        if bias <= -0.75:
            return "bearish"
        return "neutral"

    def _coerce_trend(
        self, trend: "TopicTrend | dict[str, Any] | None"
    ) -> dict[str, Any]:
        if trend is None:
            return {}
        if isinstance(trend, dict):
            return trend
        return {
            "trend_direction": trend.trend_direction,
            "avg_impact": trend.avg_impact,
            "latest_impact": trend.latest_impact,
            "total_news_count": trend.total_news_count,
        }

    def _collect_degradation_tags(
        self,
        inputs: RecommendationInputs,
        candidates: list[RecommendationCandidate],
    ) -> list[str]:
        if not candidates:
            return ["no-listed-security-match"]

        tags: list[str] = []
        text = inputs.document_text or inputs.title
        text_length = len(re.sub(r"\s+", "", text))
        if 0 < text_length < 20:
            tags.append("short-text")

        classification_confidence = float(inputs.classification.get("confidence", 0.0) or 0.0)
        category = str(inputs.classification.get("category", "unknown"))
        if classification_confidence < 0.55:
            tags.append("low-classification-confidence")
        if category != "company_event":
            tags.append("non-company-event")

        top_candidate = candidates[0]
        if top_candidate.confidence < self.primary_confidence_threshold:
            tags.append("weak-entity-confidence")
        if top_candidate.score < self.primary_score_threshold:
            tags.append("weak-support")
        if any("entity-ambiguous" in candidate.risk_tags for candidate in candidates):
            tags.append("entity-ambiguous")

        deduped: list[str] = []
        for tag in tags:
            if tag not in deduped:
                deduped.append(tag)
        return deduped

    def _should_return_empty(self, degradation_tags: list[str]) -> bool:
        return (
            "short-text" in degradation_tags
            and "low-classification-confidence" in degradation_tags
        )

    def _mark_exploratory_candidates(
        self,
        candidates: list[RecommendationCandidate],
        degradation_tags: list[str],
    ) -> list[RecommendationCandidate]:
        exploratory_tags = [*degradation_tags, "exploratory-only"]
        limited_candidates = candidates[:3]
        return [
            RecommendationCandidate(
                ticker=candidate.ticker,
                name=candidate.name,
                market=candidate.market,
                direction=candidate.direction,
                score=candidate.score,
                confidence=candidate.confidence,
                reasons=candidate.reasons,
                risk_tags=sorted(set(candidate.risk_tags).union(exploratory_tags)),
            )
            for candidate in limited_candidates
        ]

    def _build_confidence_note(
        self,
        candidate: RecommendationCandidate,
        degradation_tags: list[str],
    ) -> str:
        note = (
            f"Top score {candidate.score:.1f} with entity confidence {candidate.confidence:.2f}."
        )
        if degradation_tags:
            note += f" Degraded due to {', '.join(degradation_tags)}."
        return note
