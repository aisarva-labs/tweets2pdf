"""Standalone HTML export."""

from pathlib import Path

from ..models import Tweet
from ..templater import render_html


def generate_html(
    tweet: Tweet,
    output_path: str,
    embed_images: bool = True,
    include_stats: bool = True,
) -> Path:
    """
    Generate a standalone HTML file from a tweet.

    Args:
        tweet: Tweet object to render
        output_path: Path for the output HTML file
        embed_images: Whether to embed images as base64
        include_stats: Whether to include engagement stats

    Returns:
        Path to the generated HTML file
    """
    output_path = Path(output_path)

    html_content = render_html(tweet, embed_images=embed_images, include_stats=include_stats)

    output_path.write_text(html_content, encoding="utf-8")

    return output_path
