"""HTML template rendering using Jinja2."""

import base64
import os
import re
from pathlib import Path
from typing import Optional

import requests
from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup

from .models import Tweet, format_number


def convert_markdown_to_html(text: str) -> str:
    """Convert basic markdown to HTML (bold, italic, links)."""
    # Convert **bold** to <strong>
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    # Convert *italic* to <em>
    text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
    # Convert newlines to <br>
    text = text.replace('\n', '<br>')
    return text


TEMPLATES_DIR = Path(__file__).parent.parent / "templates"


def get_jinja_env() -> Environment:
    """Create Jinja2 environment with custom filters."""
    env = Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        autoescape=True,
    )
    env.filters["format_number"] = format_number
    return env


def download_image_as_base64(url: str) -> Optional[str]:
    """Download an image and convert to base64 data URI."""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        content_type = response.headers.get("content-type", "image/jpeg")
        if ";" in content_type:
            content_type = content_type.split(";")[0]

        b64_data = base64.b64encode(response.content).decode("utf-8")
        return f"data:{content_type};base64,{b64_data}"
    except Exception:
        return None


def embed_images_in_html(html: str, embed: bool = True) -> str:
    """
    Process HTML to embed images as base64 data URIs.
    Returns HTML with img src attributes replaced with base64 data.
    """
    if not embed or not html:
        return html

    # Find all img tags and replace their src with base64
    def replace_img(match):
        full_tag = match.group(0)
        src_match = re.search(r'src="([^"]+)"', full_tag)
        if not src_match:
            return full_tag

        img_url = src_match.group(1)
        # Skip if already base64
        if img_url.startswith('data:'):
            return full_tag

        # Download and convert to base64
        img_data = download_image_as_base64(img_url)
        if img_data:
            return full_tag.replace(f'src="{img_url}"', f'src="{img_data}"')
        return full_tag

    return re.sub(r'<img[^>]+>', replace_img, html)


def prepare_tweet_for_template(tweet: Tweet, embed_images: bool = True) -> dict:
    """Prepare tweet data for template rendering."""
    # Check if this is a Twitter Article with HTML content
    is_article = bool(tweet.article_html)

    # Prepare HTML content
    if is_article and tweet.article_html:
        # Use article HTML with embedded images
        article_html = tweet.article_html
        if embed_images:
            article_html = embed_images_in_html(article_html, embed=True)
        text_html = Markup(article_html)
    else:
        # Regular tweet - convert markdown to HTML
        text_html = Markup(convert_markdown_to_html(tweet.text))

    data = {
        "id": tweet.id,
        "author_name": tweet.author_name,
        "author_handle": tweet.author_handle,
        "author_avatar_url": tweet.author_avatar_url,
        "author_avatar_data": None,
        "text": tweet.text,
        "text_html": text_html,
        "is_article": is_article,
        "timestamp": tweet.timestamp,
        "timestamp_formatted": tweet.timestamp.strftime("%b %d, %Y · %I:%M %p"),
        "likes": tweet.likes,
        "likes_formatted": format_number(tweet.likes),
        "retweets": tweet.retweets,
        "retweets_formatted": format_number(tweet.retweets),
        "replies": tweet.replies,
        "replies_formatted": format_number(tweet.replies),
        "views": tweet.views,
        "views_formatted": format_number(tweet.views),
        "images": [],
        "videos": tweet.videos,
        "url": tweet.url,
        "is_thread": tweet.is_thread,
        "thread_tweets": [],
    }

    if embed_images:
        # Download and embed avatar
        if tweet.author_avatar_url:
            avatar_data = download_image_as_base64(tweet.author_avatar_url)
            if avatar_data:
                data["author_avatar_data"] = avatar_data

        # Download and embed images (for non-article tweets or cover images)
        # For articles, images are already embedded in the HTML
        if not is_article:
            for img_url in tweet.images:
                img_data = download_image_as_base64(img_url)
                if img_data:
                    data["images"].append({"url": img_url, "data": img_data})
                else:
                    data["images"].append({"url": img_url, "data": None})
    else:
        if not is_article:
            data["images"] = [{"url": url, "data": None} for url in tweet.images]

    # Process thread tweets recursively
    for thread_tweet in tweet.thread_tweets:
        data["thread_tweets"].append(
            prepare_tweet_for_template(thread_tweet, embed_images)
        )

    return data


def render_html(tweet: Tweet, embed_images: bool = True, include_stats: bool = True) -> str:
    """
    Render tweet as standalone HTML.

    Args:
        tweet: Tweet object to render
        embed_images: Whether to embed images as base64
        include_stats: Whether to include engagement stats

    Returns:
        Complete HTML document string
    """
    env = get_jinja_env()
    template = env.get_template("article.html")

    tweet_data = prepare_tweet_for_template(tweet, embed_images)
    tweet_data["include_stats"] = include_stats

    return template.render(tweet=tweet_data)


def render_html_fragment(tweet: Tweet, embed_images: bool = True, include_stats: bool = True) -> str:
    """
    Render tweet as HTML fragment (no doctype, html, body tags).
    Useful for embedding in other documents.
    """
    env = get_jinja_env()
    template = env.get_template("fragment.html")

    tweet_data = prepare_tweet_for_template(tweet, embed_images)
    tweet_data["include_stats"] = include_stats

    return template.render(tweet=tweet_data)
