import importlib.util
import unittest
from http import HTTPStatus
from pathlib import Path
from types import SimpleNamespace


SERVER_PATH = Path("web/server.py").resolve()
SPEC = importlib.util.spec_from_file_location("opennews_web_server", SERVER_PATH)
assert SPEC is not None and SPEC.loader is not None
SERVER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SERVER)


class FakeDb:
    def __init__(self, latest_records, batch_records, records_result):
        self._latest_records = latest_records
        self._batch_records = batch_records
        self._records_result = records_result

    def ensure_schema(self):
        return None

    def get_latest_batch_records(self):
        return self._latest_records

    def get_batch_records(self, batch_id):
        return self._batch_records.get(batch_id, [])

    def get_records_since(self, hours, page=1, score_lo=0, score_hi=100):
        return self._records_result


class FakeHandler:
    def __init__(self, path: str):
        self.path = path
        self.status = None
        self.body = None
        self.error = None

    def _json_response(self, obj, status=HTTPStatus.OK):
        self.status = status
        self.body = obj

    def _json_error(self, msg: str, status: HTTPStatus):
        self.status = status
        self.error = msg


class RecordApiRecommendationContractTest(unittest.TestCase):
    def setUp(self) -> None:
        self.latest_records = [
            {
                "news": {"news_id": "new-1"},
                "report": {"final_score": 80},
                "recommendation": {
                    "stock_candidates": [{"ticker": "NVDA"}],
                    "summary": {"headline": "Top candidate: NVDA"},
                    "risk_tags": [],
                    "primary_ticker": "NVDA",
                },
            },
            {
                "news": {"news_id": "old-1"},
                "report": {"final_score": 51},
            },
        ]
        self.records_result = {
            "items": self.latest_records,
            "page": 1,
            "total_pages": 1,
            "total_topics": 1,
            "total_items": 2,
            "above75": 1,
            "score_bins": [0] * 100,
            "levels": {"高": 1, "中": 1, "低": 0},
        }
        self.original_db = SERVER._db
        SERVER._db = lambda: FakeDb(
            latest_records=self.latest_records,
            batch_records={12: self.latest_records},
            records_result=self.records_result,
        )

    def tearDown(self) -> None:
        SERVER._db = self.original_db

    def test_latest_batch_keeps_recommendation_and_old_records(self) -> None:
        handler = FakeHandler("/api/batches/latest")

        SERVER.OpenNewsHandler._handle_latest(handler)

        self.assertEqual(handler.status, HTTPStatus.OK)
        self.assertEqual(handler.body[0]["recommendation"]["primary_ticker"], "NVDA")
        self.assertNotIn("recommendation", handler.body[1])

    def test_batch_read_keeps_compatibility_when_recommendation_missing(self) -> None:
        handler = FakeHandler("/api/batches/12")

        SERVER.OpenNewsHandler._handle_read(handler, "12")

        self.assertEqual(handler.status, HTTPStatus.OK)
        self.assertEqual(handler.body[0]["recommendation"]["stock_candidates"][0]["ticker"], "NVDA")
        self.assertNotIn("recommendation", handler.body[1])

    def test_records_endpoint_returns_recommendation_without_breaking_old_payloads(self) -> None:
        handler = FakeHandler("/api/records?hours=24&page=1")

        SERVER.OpenNewsHandler._handle_records(handler)

        self.assertEqual(handler.status, HTTPStatus.OK)
        items = handler.body["items"]
        self.assertEqual(items[0]["recommendation"]["summary"]["headline"], "Top candidate: NVDA")
        self.assertNotIn("recommendation", items[1])


if __name__ == "__main__":
    unittest.main()
