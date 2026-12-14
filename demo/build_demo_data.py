"""Build offline demo data for the OtterView front end.

The original back end (ov-lambda in ov_setup.yml) pulled tweets from the X API,
scored each one with Amazon Comprehend DetectSentiment, stored the results in
DynamoDB, and returned the share of positive tweets. The RetrieveItems Lambda
then served every DynamoDB item to the front end as JSON.

Neither the X API nor Amazon Comprehend can be called in CI, so this script
reproduces that data flow locally:

  * input: the tweets saved in Data/demo (id, created_at, text)
  * scoring: VADER (vaderSentiment), used here only as an offline stand-in
    for Amazon Comprehend. Its "pos" and "neg" values are not the same
    measure as Comprehend's Positive and Negative scores.
  * counting: the same rule as ov-lambda (positive if Positive > Negative,
    otherwise negative)
  * output: a JSON list with the same keys the RetrieveItems Lambda returned
    (id, Comment, Date, PositiveSentiment, NegativeSentiment)

Usage:
  python demo/build_demo_data.py --out otterview-frontend/public/demo-data.json \
      --summary demo-summary.md

Prints POS_PERCENT=<value> so a shell or CI step can pass it to the front end
build as REACT_APP_ENV_POS_PERCENT.
"""

import argparse
import json
from datetime import datetime
from pathlib import Path

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUTS = [
    REPO_ROOT / "Data" / "demo" / "tweets.txt",
    REPO_ROOT / "Data" / "demo" / "more_tweets.txt",
]


def read_tweets(paths):
    """Read 'id,created_at,text' lines. Skips blank lines and the header row."""
    tweets = []
    seen_ids = set()
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line or line.startswith("ID,"):
                    continue
                tweet_id, created_at, text = line.split(",", 2)
                if tweet_id in seen_ids:
                    continue
                seen_ids.add(tweet_id)
                tweets.append({"id": tweet_id, "created_at": created_at, "text": text})
    return tweets


def score_tweets(tweets, analyzer=None):
    """Return (items, summary) in the shape the original Lambdas produced."""
    analyzer = analyzer or SentimentIntensityAnalyzer()
    items = []
    number_of_positive = 0
    number_of_negative = 0
    for tweet in tweets:
        scores = analyzer.polarity_scores(tweet["text"])
        positive = scores["pos"]
        negative = scores["neg"]
        # Same rule as ov-lambda in ov_setup.yml.
        if positive > negative:
            number_of_positive += 1
        else:
            number_of_negative += 1
        created = datetime.strptime(tweet["created_at"], "%Y-%m-%dT%H:%M:%S.%fZ")
        items.append({
            "id": int(tweet["id"]),
            "Comment": tweet["text"],
            "Date": created.strftime("%m/%d/%Y %H:%M"),
            "PositiveSentiment": positive,
            "NegativeSentiment": negative,
        })
    total = len(items)
    summary = {
        "total": total,
        "positive": number_of_positive,
        "negative": number_of_negative,
        "positive_percentage": round(number_of_positive / total * 100, 2) if total else 0.0,
        "negative_percentage": round(number_of_negative / total * 100, 2) if total else 0.0,
    }
    return items, summary


def summary_markdown(summary, items, sample_size=5):
    lines = [
        "## OtterView offline sentiment demo",
        "",
        "Scored with VADER as an offline stand-in for Amazon Comprehend.",
        "",
        "| Measure | Value |",
        "| --- | --- |",
        f"| Total comments | {summary['total']} |",
        f"| Positive comments | {summary['positive']} ({summary['positive_percentage']}%) |",
        f"| Negative comments | {summary['negative']} ({summary['negative_percentage']}%) |",
        "",
        f"First {sample_size} scored comments:",
        "",
        "| Positive | Negative | Comment |",
        "| --- | --- | --- |",
    ]
    for item in items[:sample_size]:
        comment = item["Comment"].replace("|", "\\|")
        lines.append(f"| {item['PositiveSentiment']:.3f} | {item['NegativeSentiment']:.3f} | {comment} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True, help="where to write the JSON items")
    parser.add_argument("--summary", type=Path, help="optional Markdown summary file")
    parser.add_argument("inputs", nargs="*", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args()

    items, summary = score_tweets(read_tweets(args.inputs))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.summary:
        args.summary.write_text(summary_markdown(summary, items), encoding="utf-8")

    print(f"TOTAL={summary['total']}")
    print(f"POSITIVE={summary['positive']}")
    print(f"NEGATIVE={summary['negative']}")
    print(f"POS_PERCENT={summary['positive_percentage']}")


if __name__ == "__main__":
    main()
