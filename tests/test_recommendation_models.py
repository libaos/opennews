import unittest

from opennews.recommendation import (
    RecommendationCandidate,
    RecommendationPayload,
    RecommendationSummary,
    StockEntityMatch,
)


class RecommendationModelsTest(unittest.TestCase):
    def test_entity_match_round_trip(self) -> None:
        match = StockEntityMatch(
            ticker="NVDA",
            name="NVIDIA",
            market="US",
            confidence=0.88,
            entity_text="英伟达",
            matched_alias="NVIDIA",
            reasons=["alias-normalized", "entity-linked", "alias-normalized"],
            risk_tags=["single-source", "single-source"],
        )

        restored = StockEntityMatch.from_dict(match.to_dict())

        self.assertIsNotNone(restored)
        assert restored is not None
        self.assertEqual(restored.ticker, "NVDA")
        self.assertEqual(restored.reasons, ["alias-normalized", "entity-linked"])
        self.assertEqual(restored.risk_tags, ["single-source"])

    def test_recommendation_payload_round_trip_preserves_nested_shape(self) -> None:
        payload = RecommendationPayload(
            stock_candidates=[
                RecommendationCandidate(
                    ticker="NVDA",
                    name="NVIDIA",
                    market="US",
                    direction="bullish",
                    score=86.0,
                    confidence=0.82,
                    reasons=["company_event", "strong price_signal"],
                    risk_tags=["single-source"],
                )
            ],
            primary_ticker="NVDA",
            summary=RecommendationSummary(
                headline="英伟达相关公司事件",
                thesis="实体映射清晰且趋势向上",
                confidence_note="仍需人工确认价格验证",
            ),
            risk_tags=["no-price-confirmation"],
        )

        restored = RecommendationPayload.from_dict(payload.to_dict())
        serialized = restored.to_dict()

        self.assertEqual(serialized["primary_ticker"], "NVDA")
        self.assertEqual(serialized["stock_candidates"][0]["ticker"], "NVDA")
        self.assertEqual(serialized["summary"]["headline"], "英伟达相关公司事件")
        self.assertEqual(serialized["risk_tags"], ["no-price-confirmation"])

    def test_missing_recommendation_payload_remains_compatible(self) -> None:
        restored = RecommendationPayload.from_dict(None)

        self.assertEqual(restored.stock_candidates, [])
        self.assertIsNone(restored.primary_ticker)
        self.assertEqual(restored.summary.to_dict(), {})
        self.assertEqual(restored.to_dict(), {"stock_candidates": [], "summary": {}, "risk_tags": []})


if __name__ == "__main__":
    unittest.main()
