"""Offline tests for demo/build_demo_data.py. Run: python -m unittest discover -s demo"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_demo_data as demo  # noqa: E402


class FixedAnalyzer:
    """Returns preset scores so the counting rule can be tested exactly."""

    def __init__(self, scores):
        self.scores = scores

    def polarity_scores(self, text):
        return self.scores[text]


class ReadTweetsTest(unittest.TestCase):
    def test_reads_committed_demo_files(self):
        tweets = demo.read_tweets(demo.DEFAULT_INPUTS)
        self.assertEqual(len(tweets), 57)
        self.assertTrue(all(t["id"].isdigit() for t in tweets))

    def test_keeps_commas_in_text_and_skips_header_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "t.txt"
            path.write_text(
                "ID,TIMESTAMP (UTC),CONTENT\n"
                "\n"
                "1,2023-02-13T03:26:50.000Z,hello, world\n"
                "1,2023-02-13T03:26:50.000Z,hello, world\n",
                encoding="utf-8",
            )
            tweets = demo.read_tweets([path])
        self.assertEqual(tweets, [{"id": "1", "created_at": "2023-02-13T03:26:50.000Z", "text": "hello, world"}])


class ScoreTweetsTest(unittest.TestCase):
    def test_counting_rule_matches_original_lambda(self):
        tweets = [
            {"id": "1", "created_at": "2023-02-13T03:26:50.000Z", "text": "good"},
            {"id": "2", "created_at": "2023-02-13T03:26:50.000Z", "text": "bad"},
            {"id": "3", "created_at": "2023-02-13T03:26:50.000Z", "text": "tie"},
            {"id": "4", "created_at": "2023-02-13T03:26:50.000Z", "text": "great"},
        ]
        analyzer = FixedAnalyzer({
            "good": {"pos": 0.6, "neg": 0.1},
            "bad": {"pos": 0.0, "neg": 0.5},
            "tie": {"pos": 0.0, "neg": 0.0},  # ties count as negative, as in ov-lambda
            "great": {"pos": 0.9, "neg": 0.0},
        })
        items, summary = demo.score_tweets(tweets, analyzer)
        self.assertEqual(summary["positive"], 2)
        self.assertEqual(summary["negative"], 2)
        self.assertEqual(summary["positive_percentage"], 50.0)
        self.assertEqual(
            set(items[0]),
            {"id", "Comment", "Date", "PositiveSentiment", "NegativeSentiment"},
        )
        self.assertEqual(items[0]["Date"], "02/13/2023 03:26")

    def test_vader_on_demo_data_is_consistent(self):
        items, summary = demo.score_tweets(demo.read_tweets(demo.DEFAULT_INPUTS))
        self.assertEqual(summary["total"], 57)
        self.assertEqual(summary["positive"] + summary["negative"], 57)
        self.assertAlmostEqual(summary["positive_percentage"] + summary["negative_percentage"], 100.0, places=1)
        for item in items:
            self.assertGreaterEqual(item["PositiveSentiment"], 0.0)
            self.assertLessEqual(item["NegativeSentiment"], 1.0)


if __name__ == "__main__":
    unittest.main()
