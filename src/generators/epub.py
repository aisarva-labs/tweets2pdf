"""EPUB e-book generation for tweets."""

import uuid
from pathlib import Path

from ebooklib import epub

from ..models import Tweet, format_number


def create_tweet_html(tweet: Tweet, include_stats: bool = True) -> str:
    """Create HTML content for a tweet in EPUB format."""
    html_parts = ['<div class="tweet">']

    # Author
    html_parts.append('<div class="tweet-header">')
    html_parts.append(f'<p class="author-name">{tweet.author_name}</p>')
    html_parts.append(f'<p class="author-handle">{tweet.author_handle}</p>')
    html_parts.append('</div>')

    # Text
    text_html = tweet.text.replace("\n", "<br/>")
    html_parts.append(f'<div class="tweet-text"><p>{text_html}</p></div>')

    # Images (as references - actual images added separately)
    for i, _ in enumerate(tweet.images):
        img_id = f"img_{tweet.id}_{i}" if tweet.id else f"img_{i}"
        html_parts.append(f'<p><img src="{img_id}.jpg" alt="Tweet image" class="tweet-image"/></p>')

    # Footer
    html_parts.append('<div class="tweet-footer">')
    html_parts.append(f'<p class="tweet-timestamp">{tweet.timestamp.strftime("%b %d, %Y at %I:%M %p")}</p>')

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
            html_parts.append(f'<p class="tweet-stats">{" · ".join(stats)}</p>')

    html_parts.append('</div>')
    html_parts.append('</div>')

    return "\n".join(html_parts)


def generate_epub(
    tweet: Tweet,
    output_path: str,
    include_stats: bool = True,
) -> Path:
    """
    Generate an EPUB e-book from a tweet.

    Args:
        tweet: Tweet object to render
        output_path: Path for the output EPUB file
        include_stats: Whether to include engagement stats

    Returns:
        Path to the generated EPUB file
    """
    output_path = Path(output_path)

    # Create EPUB book
    book = epub.EpubBook()

    # Set metadata
    book.set_identifier(f"tweet-{tweet.id}-{uuid.uuid4().hex[:8]}")
    book.set_title(f"Tweet by {tweet.author_name}")
    book.set_language("en")
    book.add_author(tweet.author_name)

    # Add CSS
    css_content = """
    body { font-family: Georgia, serif; line-height: 1.6; margin: 1em; }
    .tweet { margin-bottom: 2em; padding-bottom: 1em; border-bottom: 1px solid #ddd; }
    .tweet-header { margin-bottom: 0.75em; }
    .author-name { font-weight: bold; font-size: 1.1em; margin: 0; }
    .author-handle { color: #666; font-size: 0.9em; margin: 0; }
    .tweet-text { font-size: 1.1em; line-height: 1.6; margin-bottom: 0.75em; }
    .tweet-text p { margin: 0; }
    .tweet-image { max-width: 100%; }
    .tweet-footer { color: #666; font-size: 0.85em; margin-top: 0.75em; }
    .tweet-footer p { margin: 0.25em 0; }
    .thread-separator { text-align: center; margin: 1em 0; color: #999; }
    """
    css = epub.EpubItem(
        uid="style",
        file_name="style/main.css",
        media_type="text/css",
        content=css_content,
    )
    book.add_item(css)

    # Create main chapter
    chapter_content = ['<html><head><link rel="stylesheet" href="style/main.css"/></head><body>']
    chapter_content.append(f"<h1>Tweet by {tweet.author_name}</h1>")
    chapter_content.append(create_tweet_html(tweet, include_stats))

    # Add thread tweets
    if tweet.is_thread and tweet.thread_tweets:
        chapter_content.append('<p class="thread-separator">— Thread —</p>')

        for thread_tweet in tweet.thread_tweets:
            chapter_content.append(create_tweet_html(thread_tweet, include_stats=False))

    # Source link
    if tweet.url:
        chapter_content.append(f'<p style="margin-top: 2em; text-align: center;"><a href="{tweet.url}">View original on X</a></p>')

    chapter_content.append("</body></html>")

    chapter = epub.EpubHtml(
        title="Tweet",
        file_name="tweet.xhtml",
        lang="en",
    )
    chapter.content = "\n".join(chapter_content)
    chapter.add_item(css)
    book.add_item(chapter)

    # Set spine and TOC
    book.spine = ["nav", chapter]
    book.toc = [epub.Link("tweet.xhtml", "Tweet", "tweet")]
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    # Write EPUB file
    epub.write_epub(str(output_path), book)

    return output_path
