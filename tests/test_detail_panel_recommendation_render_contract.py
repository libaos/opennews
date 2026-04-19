import unittest
from pathlib import Path


DETAIL_PANEL_PATH = Path("web/src/components/DetailPanel.vue")


class DetailPanelRecommendationRenderContractTest(unittest.TestCase):
    def test_detail_panel_renders_recommendation_candidates_with_core_signals(self) -> None:
        source = DETAIL_PANEL_PATH.read_text(encoding="utf-8")

        self.assertIn('v-for="candidate in recommendationCandidates"', source)
        self.assertIn('{{ candidate.ticker }}', source)
        self.assertIn('{{ candidate.market }}', source)
        self.assertIn('{{ candidate.name }}', source)
        self.assertIn('{{ directionLabel(candidate.direction) }}', source)
        self.assertIn('{{ candidate.score.toFixed(1) }}', source)
        self.assertIn('{{ Math.round(candidate.confidence * 100) }}%', source)
        self.assertIn('v-if="candidate.reasons.length"', source)
        self.assertIn('v-if="candidate.risk_tags.length"', source)

    def test_detail_panel_surfaces_summary_and_top_level_risk_tags(self) -> None:
        source = DETAIL_PANEL_PATH.read_text(encoding="utf-8")

        self.assertIn("recommendationSummary.headline", source)
        self.assertIn("recommendationSummary.thesis", source)
        self.assertIn("recommendationSummary.confidence_note", source)
        self.assertIn('v-if="recommendationRiskTags.length"', source)
        self.assertIn("riskTagLabel(tag)", source)


if __name__ == "__main__":
    unittest.main()
