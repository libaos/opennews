import unittest
from pathlib import Path


DETAIL_PANEL_PATH = Path("web/src/components/DetailPanel.vue")


class DetailPanelRecommendationEmptyStateContractTest(unittest.TestCase):
    def test_detail_panel_handles_missing_recommendation_payload(self) -> None:
        source = DETAIL_PANEL_PATH.read_text(encoding="utf-8")

        self.assertIn('v-if="!hasRecommendation || !hasRecommendationCandidates"', source)
        self.assertIn("hasRecommendation.value ? '暂无强推荐' : '无推荐结果'", source)
        self.assertIn("该记录创建于推荐能力上线前，详情页继续兼容读取，不会影响其他分析字段。", source)

    def test_detail_panel_marks_exploratory_candidates_as_watchlist(self) -> None:
        source = DETAIL_PANEL_PATH.read_text(encoding="utf-8")

        self.assertIn("const isExploratoryRecommendation = computed(", source)
        self.assertIn("!recommendation.value?.primary_ticker", source)
        self.assertIn("WATCHLIST · 观察标的", source)
        self.assertIn("当前候选处于观察标的状态，尚不足以形成强主推荐。", source)


if __name__ == "__main__":
    unittest.main()
