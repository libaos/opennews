import unittest

from opennews.recommendation import StockUniverse
from opennews.recommendation.stock_universe import default_alias_normalizer


class StockUniverseTest(unittest.TestCase):
    def setUp(self) -> None:
        self.universe = StockUniverse()

    def test_exact_alias_match_returns_single_security(self) -> None:
        matches = self.universe.resolve_entity("英伟达")

        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].ticker, "NVDA")
        self.assertEqual(matches[0].market, "US")
        self.assertGreaterEqual(matches[0].confidence, 0.9)
        self.assertEqual(matches[0].risk_tags, [])

    def test_ambiguous_alias_keeps_multiple_candidates_without_primary_bias(self) -> None:
        matches = self.universe.resolve_entity("阿里")

        self.assertEqual({match.ticker for match in matches}, {"BABA", "9988.HK"})
        self.assertTrue(all(match.confidence < 0.9 for match in matches))
        self.assertTrue(all("entity-ambiguous" in match.risk_tags for match in matches))

    def test_market_lookup_and_alias_normalization_cover_market_metadata_path(self) -> None:
        self.assertEqual(default_alias_normalizer("Tencent Holdings Limited"), "tencent")
        self.assertEqual(default_alias_normalizer("Alibaba Group Holdings Ltd."), "alibaba")
        self.assertEqual(self.universe.lookup_market("0700.HK"), "HK")

        matches = self.universe.resolve_entity("Alibaba Group Holdings Ltd.")
        self.assertEqual({match.ticker for match in matches}, {"BABA", "9988.HK"})


if __name__ == "__main__":
    unittest.main()
