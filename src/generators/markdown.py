"""Markdown export for tweets."""

from pathlib import Path

from ..models import Tweet, format_number


def tweet_to_markdown(tweet: Tweet, include_stats: bool = True, include_images: bool = True) -> str:
    """Convert a single tweet to markdown."""
    lines = []

    # Author header
    lines.append(f"## {tweet.author_name} ({tweet.author_handle})")
    lines.append("")

    # Tweet text
    lines.append(tweet.text)
    lines.append("")

    # Images
    if include_images and tweet.images:
        for i, img_url in enumerate(tweet.images, 1):
            lines.append(f"![Image {i}]({img_url})")
        lines.append("")

    # Footer with timestamp and stats
    lines.append(f"*{tweet.timestamp.strftime('%b %d, %Y at %I:%M %p')}*")

    if include_stats:
        stats = []
        if tweet.replies:
            stats.append(f"{format_number(tweet.replies)} replies")
        if tweet.retweets:
            stats.append(f"{format_number(tweet.retweets)} reposts")
        if tweet.likes:
            stats.append(f"{format_number(tweet.likes)} likes")
        if tweet.views:
            stats.append(f"{format_number(tweet.views)} views")

        if stats:
            lines.append(f"*{' · '.join(stats)}*")

    lines.append("")

    return "\n".join(lines)


def generate_markdown(
    tweet: Tweet,
    output_path: str,
    include_stats: bool = True,
    include_images: bool = True,
) -> Path:
    """
    Generate a Markdown file from a tweet.

    Args:
        tweet: Tweet object to render
        output_path: Path for the output Markdown file
        include_stats: Whether to include engagement stats
        include_images: Whether to include image links

    Returns:
        Path to the generated Markdown file
    """
    output_path = Path(output_path)

    lines = []

    # Title
    lines.append(f"# Tweet by {tweet.author_name}")
    lines.append("")

    # Main tweet
    lines.append(tweet_to_markdown(tweet, include_stats, include_images))

    # Thread tweets
    if tweet.is_thread and tweet.thread_tweets:
        lines.append("---")
        lines.append("")
        lines.append("### Thread")
        lines.append("")

        for thread_tweet in tweet.thread_tweets:
            lines.append(tweet_to_markdown(thread_tweet, include_stats=False, include_images=include_images))
            lines.append("---")
            lines.append("")

    # Source link
    if tweet.url:
        lines.append(f"[View original on X]({tweet.url})")
        lines.append("")

    content = "\n".join(lines)
    output_path.write_text(content, encoding="utf-8")

    return output_path
