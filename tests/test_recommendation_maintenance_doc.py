import unittest
from pathlib import Path


DOC_PATH = Path("docs/stock-candidate-recommendation-maintenance.zh.md")


class RecommendationMaintenanceDocTest(unittest.TestCase):
    def test_doc_records_seed_source_thresholds_and_mvp_limits(self) -> None:
        source = DOC_PATH.read_text(encoding="utf-8")

        self.assertIn("seeds/stock_universe_seed.json", source)
        self.assertIn("acceptance_threshold = 0.70", source)
        self.assertIn("fuzzy_threshold = 0.74", source)
        self.assertIn("primary_score_threshold = 75.0", source)
        self.assertIn("primary_confidence_threshold = 0.85", source)
        self.assertIn("exploratory-only", source)
        self.assertIn("不做宏观/政策新闻到板块、ETF、成分股的映射", source)
        self.assertIn("python tests/run_recommendation_contract_suite.py", source)
        self.assertIn("tests.test_recommendation_sample_validation", source)


if __name__ == "__main__":
    unittest.main()
