"""Tweet data extraction using Playwright and Twitter syndication API."""

import random
import re
import time
import json
from datetime import datetime
from typing import Optional, List
from urllib.parse import urlparse

import requests
from playwright.sync_api import sync_playwright, Page, TimeoutError as PlaywrightTimeout

from .models import Tweet


USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
]


def parse_tweet_url(url: str) -> tuple[str, str]:
    """Extract username and tweet ID from URL."""
    parsed = urlparse(url)
    path_parts = parsed.path.strip("/").split("/")

    if len(path_parts) >= 3 and path_parts[1] == "status":
        return path_parts[0], path_parts[2].split("?")[0]

    raise ValueError(f"Invalid tweet URL: {url}")


def parse_count(text: str) -> int:
    """Parse engagement count strings like '5.7K', '1.2M' to integers."""
    if not text:
        return 0

    if isinstance(text, (int, float)):
        return int(text)

    text = str(text).strip().upper().replace(",", "")

    multipliers = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}

    for suffix, mult in multipliers.items():
        if text.endswith(suffix):
            try:
                return int(float(text[:-1]) * mult)
            except ValueError:
                return 0

    try:
        return int(text)
    except ValueError:
        return 0


def extract_from_syndication(username: str, tweet_id: str) -> Optional[Tweet]:
    """
    Extract tweet using Twitter's syndication CDN API.
    This is the API used for embedded tweets and doesn't require authentication.
    """
    # Use the CDN syndication endpoint - this is what Twitter uses for embedded tweets
    syndication_url = (
        f"https://cdn.syndication.twimg.com/tweet-result"
        f"?id={tweet_id}&lang=en"
        f"&features=tfw_timeline_list%3A%3Btfw_follower_count_sunset%3Atrue"
        f"%3Btfw_tweet_edit_backend%3Aon%3Btfw_refsrc_session%3Aon"
        f"%3Btfw_fosnr_soft_interventions_enabled%3Aon"
        f"%3Btfw_show_birdwatch_pivots_enabled%3Aon"
        f"%3Btfw_use_profile_image_shape_enabled%3Aon"
        f"%3Btfw_video_hls_dynamic_manifests_15082%3Atrue_bitrate"
        f"%3Btfw_legacy_timeline_sunset%3Atrue"
        f"%3Btfw_tweet_edit_frontend%3Aon"
        f"&token=0"
    )

    try:
        headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "application/json",
        }

        response = requests.get(syndication_url, headers=headers, timeout=15)
        if response.status_code == 200:
            data = response.json()

            # Check if we got valid data
            if not data or data.get("__typename") == "TweetTombstone":
                return None

            text = data.get("text", "")
            if not text:
                return None

            # Get user info
            user = data.get("user", {})
            author_name = user.get("name", username)
            author_handle = f"@{user.get('screen_name', username)}"
            author_avatar = user.get("profile_image_url_https", "")

            # Parse timestamp
            timestamp = datetime.now()
            created_at = data.get("created_at", "")
            if created_at:
                try:
                    # Format: "Wed Oct 27 13:51:11 +0000 2021"
                    timestamp = datetime.strptime(created_at, "%a %b %d %H:%M:%S %z %Y")
                except ValueError:
                    pass

            # Get engagement stats
            likes = data.get("favorite_count", 0)
            retweets = data.get("retweet_count", 0) or data.get("conversation_count", 0)

            # Get media
            images = []
            photos = data.get("photos", [])
            for photo in photos:
                if isinstance(photo, dict):
                    img_url = photo.get("url", "")
                    if img_url:
                        images.append(img_url)

            # Also check mediaDetails for more media
            media_details = data.get("mediaDetails", [])
            for media in media_details:
                if isinstance(media, dict) and media.get("type") == "photo":
                    img_url = media.get("media_url_https", "")
                    if img_url and img_url not in images:
                        images.append(img_url)

            return Tweet(
                id=tweet_id,
                author_name=author_name,
                author_handle=author_handle,
                author_avatar_url=author_avatar,
                text=text,
                timestamp=timestamp,
                likes=likes,
                retweets=retweets,
                replies=0,
                views=0,
                images=images,
                videos=[],
                url=f"https://x.com/{username}/status/{tweet_id}",
            )

    except Exception:
        pass

    return None


def extract_from_vxtwitter(username: str, tweet_id: str) -> Optional[Tweet]:
    """
    Extract tweet using vxtwitter/fxtwitter API.
    These are public services that provide tweet data.
    """
    apis = [
        f"https://api.vxtwitter.com/{username}/status/{tweet_id}",
        f"https://api.fxtwitter.com/{username}/status/{tweet_id}",
    ]

    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json",
    }

    for api_url in apis:
        try:
            response = requests.get(api_url, headers=headers, timeout=15)
            if response.status_code == 200:
                data = response.json()

                # Handle vxtwitter/fxtwitter response format
                tweet_data = data.get("tweet", data)

                text = tweet_data.get("text", "")
                if not text:
                    continue

                # Parse timestamp
                timestamp = datetime.now()
                ts_str = tweet_data.get("created_at", "") or tweet_data.get("date", "")
                if ts_str:
                    try:
                        # Handle various formats
                        for fmt in [
                            "%a %b %d %H:%M:%S %z %Y",
                            "%Y-%m-%dT%H:%M:%S.%fZ",
                            "%Y-%m-%dT%H:%M:%SZ",
                        ]:
                            try:
                                timestamp = datetime.strptime(ts_str, fmt)
                                break
                            except ValueError:
                                continue
                    except Exception:
                        pass

                # Get author info
                author = tweet_data.get("author", {}) or tweet_data.get("user", {})
                author_name = author.get("name", "") or tweet_data.get("author_name", username)
                author_handle = author.get("screen_name", "") or author.get("handle", "")
                if author_handle and not author_handle.startswith("@"):
                    author_handle = f"@{author_handle}"
                if not author_handle:
                    author_handle = f"@{username}"

                author_avatar = author.get("avatar_url", "") or author.get("profile_image_url", "")

                # Get media
                images = []
                media = tweet_data.get("media", {})
                if isinstance(media, dict):
                    photos = media.get("photos", []) or media.get("images", [])
                    for photo in photos:
                        if isinstance(photo, dict):
                            img_url = photo.get("url", "") or photo.get("media_url_https", "")
                            if img_url:
                                images.append(img_url)
                        elif isinstance(photo, str):
                            images.append(photo)
                elif isinstance(media, list):
                    for item in media:
                        if isinstance(item, dict) and item.get("type") == "photo":
                            img_url = item.get("url", "") or item.get("media_url_https", "")
                            if img_url:
                                images.append(img_url)

                # Also check mediaURLs for older API format
                media_urls = tweet_data.get("mediaURLs", [])
                if media_urls:
                    for url in media_urls:
                        if url and url not in images:
                            images.append(url)

                return Tweet(
                    id=tweet_id,
                    author_name=author_name,
                    author_handle=author_handle,
                    author_avatar_url=author_avatar,
                    text=text,
                    timestamp=timestamp,
                    likes=parse_count(tweet_data.get("likes", 0) or tweet_data.get("favorite_count", 0)),
                    retweets=parse_count(tweet_data.get("retweets", 0) or tweet_data.get("retweet_count", 0)),
                    replies=parse_count(tweet_data.get("replies", 0) or tweet_data.get("reply_count", 0)),
                    views=parse_count(tweet_data.get("views", 0) or tweet_data.get("view_count", 0)),
                    images=images,
                    videos=[],
                    url=f"https://x.com/{username}/status/{tweet_id}",
                )

        except Exception:
            continue

    return None


def extract_from_twitter_direct(
    username: str,
    tweet_id: str,
    include_thread: bool,
    headless: bool,
) -> Optional[Tweet]:
    """Try to extract tweet directly from Twitter/X using Playwright."""
    normalized_url = f"https://x.com/{username}/status/{tweet_id}"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context(
                user_agent=random.choice(USER_AGENTS),
                viewport={"width": 1280, "height": 900},
                locale="en-US",
            )

            page = context.new_page()

            try:
                page.goto(normalized_url, wait_until="domcontentloaded", timeout=30000)
                time.sleep(3)

                # Try to close login dialogs
                for selector in ['[aria-label="Close"]', 'button[aria-label="Close"]']:
                    try:
                        close_btn = page.query_selector(selector)
                        if close_btn:
                            close_btn.click()
                            time.sleep(0.5)
                    except Exception:
                        pass

                # Wait for tweet
                try:
                    page.wait_for_selector('article[data-testid="tweet"]', timeout=15000)
                except PlaywrightTimeout:
                    return None

                time.sleep(1)

                # Extract tweet data
                tweet_data = page.evaluate("""
                () => {
                    const article = document.querySelector('article[data-testid="tweet"]');
                    if (!article) return null;

                    const result = {
                        author_name: '',
                        author_handle: '',
                        author_avatar_url: '',
                        text: '',
                        timestamp: '',
                        images: []
                    };

                    // Author name and handle
                    const userCell = article.querySelector('[data-testid="User-Name"]');
                    if (userCell) {
                        const spans = userCell.querySelectorAll('span');
                        for (const span of spans) {
                            const text = span.textContent || '';
                            if (text.startsWith('@')) {
                                result.author_handle = text;
                            } else if (text && !text.includes('·') && !text.includes('Verified')) {
                                result.author_name = text;
                            }
                        }
                    }

                    // Avatar
                    const avatar = article.querySelector('img[src*="profile_images"]');
                    if (avatar) result.author_avatar_url = avatar.src;

                    // Tweet text
                    const tweetText = article.querySelector('[data-testid="tweetText"]');
                    if (tweetText) result.text = tweetText.innerText;

                    // Timestamp
                    const timeEl = article.querySelector('time');
                    if (timeEl) result.timestamp = timeEl.getAttribute('datetime');

                    // Images
                    const photos = article.querySelectorAll('[data-testid="tweetPhoto"] img');
                    photos.forEach(img => {
                        if (img.src && !img.src.includes('profile_images')) {
                            result.images.push(img.src);
                        }
                    });

                    return result;
                }
                """)

                if not tweet_data or not tweet_data.get("text"):
                    return None

                timestamp = datetime.now()
                if tweet_data.get("timestamp"):
                    try:
                        timestamp = datetime.fromisoformat(
                            tweet_data["timestamp"].replace("Z", "+00:00")
                        )
                    except ValueError:
                        pass

                return Tweet(
                    id=tweet_id,
                    author_name=tweet_data.get("author_name", ""),
                    author_handle=tweet_data.get("author_handle", f"@{username}"),
                    author_avatar_url=tweet_data.get("author_avatar_url", ""),
                    text=tweet_data.get("text", ""),
                    timestamp=timestamp,
                    likes=0,
                    retweets=0,
                    replies=0,
                    views=0,
                    images=tweet_data.get("images", []),
                    videos=[],
                    url=normalized_url,
                )

            finally:
                browser.close()

    except Exception:
        return None


def extract_tweet(url: str, include_thread: bool = False, headless: bool = True) -> Tweet:
    """
    Extract tweet data from a Twitter/X URL.

    Args:
        url: The tweet URL (twitter.com or x.com)
        include_thread: Whether to extract thread replies
        headless: Whether to run browser in headless mode

    Returns:
        Tweet object with extracted data

    Raises:
        ValueError: If URL is invalid or tweet cannot be extracted
    """
    username, tweet_id = parse_tweet_url(url)

    # Try Twitter's syndication API first (most reliable, official API)
    tweet = extract_from_syndication(username, tweet_id)
    if tweet:
        return tweet

    # Try vxtwitter/fxtwitter API (third-party but often has more data)
    tweet = extract_from_vxtwitter(username, tweet_id)
    if tweet:
        return tweet

    # Last resort: direct browser scraping
    tweet = extract_from_twitter_direct(username, tweet_id, include_thread, headless)
    if tweet:
        return tweet

    raise ValueError(
        "Could not extract tweet. This may be because:\n"
        "  - The tweet is private or deleted\n"
        "  - Twitter APIs are unavailable\n"
        "  - The tweet URL is invalid"
    )
