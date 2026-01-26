"""JSON export for tweets."""

import json
from pathlib import Path

from ..models import Tweet


def generate_json(
    tweet: Tweet,
    output_path: str,
    pretty: bool = True,
) -> Path:
    """
    Export tweet data as JSON.

    Args:
        tweet: Tweet object to export
        output_path: Path for the output JSON file
        pretty: Whether to format JSON with indentation

    Returns:
        Path to the generated JSON file
    """
    output_path = Path(output_path)

    data = tweet.to_dict()

    if pretty:
        content = json.dumps(data, indent=2, ensure_ascii=False)
    else:
        content = json.dumps(data, ensure_ascii=False)

    output_path.write_text(content, encoding="utf-8")

    return output_path
