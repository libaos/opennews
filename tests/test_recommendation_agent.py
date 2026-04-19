import unittest

from opennews.recommendation import RecommendationAgent, RecommendationInputs, StockEntityMatch


class RecommendationAgentTest(unittest.TestCase):
    def setUp(self) -> None:
        self.agent = RecommendationAgent()

    def test_company_event_with_stronger_entity_match_ranks_first(self) -> None:
        payload = self.agent.recommend(
            RecommendationInputs(
                entity_matches=[
                    StockEntityMatch(
                        ticker="NVDA",
                        name="NVIDIA Corporation",
                        market="US",
                        confidence=0.93,
                        entity_text="英伟达",
                        reasons=["entity linked to listed company"],
                        risk_tags=[],
                    ),
                    StockEntityMatch(
                        ticker="MSFT",
                        name="Microsoft Corporation",
                        market="US",
                        confidence=0.61,
                        entity_text="微软",
                        reasons=["entity linked to listed company"],
                        risk_tags=[],
                    ),
                ],
                classification={"category": "company_event", "confidence": 0.92},
                features={"price_signal": 4.7, "market_impact": 4.2},
                report={"final_score": 78.0},
                topic_trend={"trend_direction": "rising", "total_news_count": 6},
                document_text="英伟达签下大型云 AI 芯片订单，市场预期需求继续走高。",
            )
        )

        self.assertEqual(payload.stock_candidates[0].ticker, "NVDA")
        self.assertGreater(payload.stock_candidates[0].score, payload.stock_candidates[1].score)
        self.assertIn("classified as company_event", payload.stock_candidates[0].reasons)
        self.assertIn("strong price_signal", payload.stock_candidates[0].reasons)

    def test_primary_ticker_requires_strong_score_and_confidence(self) -> None:
        payload = self.agent.recommend(
            RecommendationInputs(
                entity_matches=[
                    StockEntityMatch(
                        ticker="NVDA",
                        name="NVIDIA Corporation",
                        market="US",
                        confidence=0.88,
                        entity_text="英伟达",
                        reasons=["entity linked to listed company"],
                        risk_tags=[],
                    )
                ],
                classification={"category": "company_event", "confidence": 0.95},
                features={"price_signal": 4.8, "market_impact": 4.5},
                report={"final_score": 82.0},
                topic_trend={"trend_direction": "rising"},
                document_text="英伟达新一代 AI 芯片获得超大规模客户追加订单，市场影响显著。",
            )
        )

        self.assertEqual(payload.primary_ticker, "NVDA")
        self.assertEqual(payload.stock_candidates[0].direction, "bullish")

    def test_ambiguous_or_weak_inputs_degrade_without_primary(self) -> None:
        ambiguous_payload = self.agent.recommend(
            RecommendationInputs(
                entity_matches=[
                    StockEntityMatch(
                        ticker="BABA",
                        name="Alibaba Group Holding Limited",
                        market="US",
                        confidence=0.78,
                        entity_text="阿里",
                        reasons=["exact-alias-match"],
                        risk_tags=["entity-ambiguous"],
                    ),
                    StockEntityMatch(
                        ticker="9988.HK",
                        name="Alibaba Group Holding Limited",
                        market="HK",
                        confidence=0.78,
                        entity_text="阿里",
                        reasons=["exact-alias-match"],
                        risk_tags=["entity-ambiguous"],
                    ),
                ],
                classification={"category": "company_event", "confidence": 0.88},
                features={"price_signal": 4.1, "market_impact": 3.9},
                report={"final_score": 76.0},
                topic_trend={"trend_direction": "rising"},
                document_text="阿里业务调整引发市场关注。",
            )
        )

        weak_payload = self.agent.recommend(
            RecommendationInputs(
                entity_matches=[
                    StockEntityMatch(
                        ticker="TSLA",
                        name="Tesla, Inc.",
                        market="US",
                        confidence=0.72,
                        entity_text="特斯拉",
                        reasons=["entity-linked"],
                        risk_tags=[],
                    )
                ],
                classification={"category": "financial_market", "confidence": 0.32},
                features={"price_signal": 2.8, "market_impact": 2.5},
                report={"final_score": 28.0},
                topic_trend={"trend_direction": "stable"},
                document_text="特斯拉波动",
            )
        )

        self.assertIsNone(ambiguous_payload.primary_ticker)
        self.assertIn("entity-ambiguous", ambiguous_payload.risk_tags)
        self.assertTrue(all("exploratory-only" in item.risk_tags for item in ambiguous_payload.stock_candidates))

        self.assertEqual(weak_payload.stock_candidates, [])
        self.assertIsNone(weak_payload.primary_ticker)
        self.assertIn("short-text", weak_payload.risk_tags)
        self.assertIn("low-classification-confidence", weak_payload.risk_tags)


if __name__ == "__main__":
    unittest.main()
