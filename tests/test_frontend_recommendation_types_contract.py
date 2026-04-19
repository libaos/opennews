import re
import unittest
from pathlib import Path


TYPES_PATH = Path("web/src/types.ts")


def _interface_body(source: str, interface_name: str) -> str:
    pattern = rf"export interface {interface_name} \{{(?P<body>.*?)\n\}}"
    match = re.search(pattern, source, re.DOTALL)
    if match is None:
        raise AssertionError(f"interface {interface_name} not found")
    return match.group("body")


class FrontendRecommendationTypesContractTest(unittest.TestCase):
    def test_recommendation_payload_types_match_backend_contract(self) -> None:
        source = TYPES_PATH.read_text(encoding="utf-8")

        candidate_body = _interface_body(source, "RecommendationCandidateData")
        self.assertIn("ticker: string", candidate_body)
        self.assertIn("name: string", candidate_body)
        self.assertIn("market: string", candidate_body)
        self.assertIn("direction: RecommendationDirection", candidate_body)
        self.assertIn("score: number", candidate_body)
        self.assertIn("confidence: number", candidate_body)
        self.assertIn("reasons: string[]", candidate_body)
        self.assertIn("risk_tags: string[]", candidate_body)

        summary_body = _interface_body(source, "RecommendationSummaryData")
        self.assertIn("headline?: string", summary_body)
        self.assertIn("thesis?: string", summary_body)
        self.assertIn("confidence_note?: string", summary_body)

        payload_body = _interface_body(source, "RecommendationData")
        self.assertIn("stock_candidates: RecommendationCandidateData[]", payload_body)
        self.assertIn("summary: RecommendationSummaryData", payload_body)
        self.assertIn("risk_tags: string[]", payload_body)
        self.assertIn("primary_ticker?: string", payload_body)

    def test_batch_item_keeps_recommendation_optional_for_old_records(self) -> None:
        source = TYPES_PATH.read_text(encoding="utf-8")
        batch_item_body = _interface_body(source, "BatchItem")
        self.assertIn("recommendation?: RecommendationData", batch_item_body)


if __name__ == "__main__":
    unittest.main()
