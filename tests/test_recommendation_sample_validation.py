import json
import unittest
from pathlib import Path

from opennews.recommendation import RecommendationAgent, RecommendationInputs, StockUniverse


SAMPLES_PATH = Path("seeds/recommendation_validation_samples.json")


class RecommendationSampleValidationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.samples = json.loads(SAMPLES_PATH.read_text(encoding="utf-8"))

    def setUp(self) -> None:
        self.universe = StockUniverse()
        self.agent = RecommendationAgent()

    def _run_sample(self, sample: dict) -> tuple[dict, object]:
        entity_matches = []
        for entity in sample["entities"]:
            entity_matches.extend(self.universe.resolve_entity(entity))

        payload = self.agent.recommend(
            RecommendationInputs(
                entity_matches=entity_matches,
                classification=sample["classification"],
                features=sample["features"],
                report=sample["report"],
                topic_trend=sample["topic_trend"],
                title=sample["title"],
                document_text=sample["document_text"],
            )
        )
        return sample["expected"], payload

    def test_samples_cover_strong_ambiguous_and_weak_paths(self) -> None:
        for sample in self.samples:
            with self.subTest(sample=sample["id"]):
                expected, payload = self._run_sample(sample)
                self.assertEqual(payload.primary_ticker, expected.get("primary_ticker"))

                if "top_candidate" in expected:
                    self.assertTrue(payload.stock_candidates)
                    self.assertEqual(payload.stock_candidates[0].ticker, expected["top_candidate"])

                if "candidate_tickers" in expected:
                    self.assertEqual(
                        {candidate.ticker for candidate in payload.stock_candidates},
                        set(expected["candidate_tickers"]),
                    )

                if "candidate_count" in expected:
                    self.assertEqual(len(payload.stock_candidates), expected["candidate_count"])

                for tag in expected.get("risk_tags_present", []):
                    self.assertIn(tag, payload.risk_tags)

                for tag in expected.get("risk_tags_absent", []):
                    self.assertNotIn(tag, payload.risk_tags)

                for tag in expected.get("candidate_risk_tags_present", []):
                    self.assertTrue(
                        payload.stock_candidates,
                        msg=f"{sample['id']} expected candidate risk tag {tag!r} but no candidates were returned",
                    )
                    self.assertTrue(
                        all(tag in candidate.risk_tags for candidate in payload.stock_candidates),
                        msg=f"{sample['id']} missing candidate risk tag {tag!r}",
                    )


if __name__ == "__main__":
    unittest.main()
