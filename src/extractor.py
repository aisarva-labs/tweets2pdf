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


_ARTICLE_EXTRACT_JS = r'''
() => {
    const articleView = document.querySelector('[data-testid="twitterArticleRichTextView"]');
    if (!articleView) {
        return null;
    }

    // Try to find the article title - it's displayed above the article body
    let articleTitle = '';
    let parent = articleView.parentElement;
    const candidates = [];

    for (let level = 0; level < 5 && parent; level++) {
        for (const sib of parent.children) {
            if (sib === articleView || sib.contains(articleView)) continue;

            const text = (sib.innerText || '').trim();
            if (text.length >= 20 && text.length < 300) {
                // Skip timestamps and stats
                if (text.includes('AM ') || text.includes('PM ') || text.includes('Views')) continue;
                // Skip promo text
                if (text.includes('upgrade') || text.includes('Premium')) continue;
                // Skip author handles
                if (text.includes('@')) continue;

                // Require enough letters (not just numbers)
                let letterCount = 0;
                for (const c of text) {
                    if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')) letterCount++;
                }
                if (letterCount < 10) continue;

                candidates.push({ text, level });
            }
        }
        parent = parent.parentElement;
        if (parent && parent.tagName === 'BODY') break;
    }

    // Pick the best candidate - prefer closer to article, then longer text
    if (candidates.length > 0) {
        candidates.sort((a, b) => {
            if (a.level !== b.level) return a.level - b.level;
            return b.text.length - a.text.length;
        });
        articleTitle = candidates[0].text;
    }

    // Collect all images from the article
    const images = [];
    const imgElements = articleView.querySelectorAll('img');
    imgElements.forEach(img => {
        if (img.src && !img.src.includes('emoji') && !img.src.includes('profile_images')) {
            let src = img.src;
            if (src.includes('name=')) {
                src = src.replace(/name=[a-z]+/i, 'name=large');
            }
            if (!images.includes(src)) {
                images.push(src);
            }
        }
    });

    // Build HTML preserving structure
    function processNode(node) {
        if (node.nodeType === Node.TEXT_NODE) {
            return node.textContent;
        }

        if (node.nodeType !== Node.ELEMENT_NODE) {
            return '';
        }

        const tag = node.tagName.toLowerCase();
        let children = Array.from(node.childNodes).map(processNode).join('');

        // Handle specific elements
        if (tag === 'img') {
            let src = node.src || '';
            if (src && !src.includes('emoji') && !src.includes('profile_images')) {
                if (src.includes('name=')) {
                    src = src.replace(/name=[a-z]+/i, 'name=large');
                }
                return '<img src="' + src + '" class="article-image" />';
            }
            return '';
        }

        // Check for heading styles (Twitter uses specific classes/styles)
        const fontSize = window.getComputedStyle(node).fontSize;
        const fontWeight = window.getComputedStyle(node).fontWeight;
        const isHeading = parseInt(fontSize) >= 20 || parseInt(fontWeight) >= 600;

        if (tag === 'span' || tag === 'div') {
            // Check if it's a heading based on styling
            if (isHeading && children.trim().length > 0 && children.trim().length < 200) {
                // Check if this looks like a section heading
                const text = children.trim();
                if (!text.includes('<') && parseInt(fontWeight) >= 600) {
                    return '<h2>' + text + '</h2>';
                }
            }

            // Check for bold text
            if (parseInt(fontWeight) >= 600 && !children.includes('<h')) {
                return '<strong>' + children + '</strong>';
            }

            return children;
        }

        if (tag === 'a') {
            const href = node.href || '';
            return '<a href="' + href + '">' + children + '</a>';
        }

        if (tag === 'br') {
            return '<br/>';
        }

        // Block elements
        if (['p', 'div', 'section', 'article'].includes(tag)) {
            if (children.trim()) {
                // Check if content already has block elements
                if (children.includes('<h') || children.includes('<p>') || children.includes('<img')) {
                    return children;
                }
                return '<p>' + children + '</p>';
            }
            return '';
        }

        return children;
    }

    // Get the HTML content
    let html = '';
    const blocks = articleView.children;
    for (const block of blocks) {
        const processed = processNode(block);
        if (processed.trim()) {
            html += processed + '\n';
        }
    }

    // Clean up the HTML
    html = html
        .replace(/<p>\s*<\/p>/g, '')  // Remove empty paragraphs
        .replace(/(<br\/>\s*){3,}/g, '<br/><br/>')  // Limit consecutive breaks
        .replace(/<p>\s*<br\/>\s*<\/p>/g, '')  // Remove paragraphs with only breaks
        .trim();

    // Get plain text as fallback
    const text = articleView.innerText;

    // Prepend title as H1 if found
    if (articleTitle) {
        html = '<h1 class="article-title">' + articleTitle + '</h1>\n' + html;
    }

    return {
        html: html,
        text: articleTitle ? articleTitle + '\n\n' + text : text,
        images: images,
        title: articleTitle
    };
}
'''


def extract_full_article(tweet_url: str, headless: bool = True) -> Optional[dict]:
    """
    Extract full article content from a Twitter Article by navigating to the tweet
    and clicking through to the article.

    Returns a dict with 'html' (formatted HTML), 'text' (plain text), and 'images' (list of URLs),
    or None if extraction fails.
    """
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
                # Go to the tweet
                page.goto(tweet_url, wait_until="domcontentloaded", timeout=30000)
                time.sleep(4)

                # Try to close any dialogs
                for selector in ['[aria-label="Close"]', 'button[aria-label="Close"]']:
                    try:
                        btn = page.query_selector(selector)
                        if btn:
                            btn.click()
                            time.sleep(0.5)
                    except Exception:
                        pass

                # Check if article content is already visible (twitterArticleRichTextView)
                article_content = page.query_selector('[data-testid="twitterArticleRichTextView"]')
                if article_content:
                    # Article is already expanded on the page
                    pass
                else:
                    # Look for article link and click it
                    article_link = page.query_selector('a[href*="/article/"]')
                    if not article_link:
                        return None

                    article_link.click()
                    time.sleep(5)

                # Scroll to load more content - scroll more to get all images
                for _ in range(10):
                    page.evaluate("window.scrollBy(0, 800)")
                    time.sleep(0.5)

                # Scroll back to top
                page.evaluate("window.scrollTo(0, 0)")
                time.sleep(0.5)

                # Extract article content with HTML structure and images
                result = page.evaluate(_ARTICLE_EXTRACT_JS)

                if result and result.get('text') and len(result.get('text', '')) > 500:
                    return result

                return None

            finally:
                browser.close()

    except Exception:
        return None


def extract_from_vxtwitter(username: str, tweet_id: str, extract_full_article_content: bool = True) -> Optional[Tweet]:
    """
    Extract tweet using vxtwitter/fxtwitter API.
    These are public services that provide tweet data.
    Also handles Twitter Articles (long-form content).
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

                # Check if this is a Twitter Article
                article = tweet_data.get("article")
                article_html = None  # Store HTML separately for articles
                if article:
                    # This is a Twitter Article - extract article content
                    title = article.get("title", "")
                    preview_text = article.get("preview_text", "")
                    article_image = article.get("image", "")

                    # Try to extract full article content with HTML and images
                    full_article_data = None
                    if extract_full_article_content:
                        tweet_url = f"https://x.com/{username}/status/{tweet_id}"
                        full_article_data = extract_full_article(tweet_url, headless=True)

                    if full_article_data:
                        # Use the full article content - prefer HTML if available
                        article_html = full_article_data.get('html', '')
                        text = full_article_data.get('text', '')
                        # Get images from the article
                        images = full_article_data.get('images', [])
                        # Add article cover image if not already included
                        if article_image and article_image not in images:
                            images.insert(0, article_image)
                    elif title and preview_text:
                        # Fallback to title + preview
                        text = f"**{title}**\n\n{preview_text}"
                        images = [article_image] if article_image else []
                    elif title:
                        text = f"**{title}**"
                        images = [article_image] if article_image else []
                    else:
                        text = preview_text or tweet_data.get("text", "")
                        images = [article_image] if article_image else []
                else:
                    text = tweet_data.get("text", "")
                    images = None  # Will be populated below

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

                # Get author info (vxtwitter uses user_name, user_screen_name format)
                author = tweet_data.get("author", {}) or tweet_data.get("user", {})
                author_name = (
                    author.get("name", "")
                    or tweet_data.get("user_name", "")
                    or tweet_data.get("author_name", "")
                    or username
                )
                author_handle = (
                    author.get("screen_name", "")
                    or author.get("handle", "")
                    or tweet_data.get("user_screen_name", "")
                )
                if author_handle and not author_handle.startswith("@"):
                    author_handle = f"@{author_handle}"
                if not author_handle:
                    author_handle = f"@{username}"

                author_avatar = (
                    author.get("avatar_url", "")
                    or author.get("profile_image_url", "")
                    or tweet_data.get("user_profile_image_url", "")
                )

                # Get media (if not already populated from article)
                if images is None:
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
                    article_html=article_html,
                )

        except Exception:
            continue

    return None


def _extract_tweet_from_article(page, article_selector: str = 'article[data-testid="tweet"]') -> Optional[dict]:
    """Extract tweet data from a single article element using JavaScript."""
    return page.evaluate(f"""
    (selector) => {{
        const article = document.querySelector(selector);
        if (!article) return null;

        const result = {{
            author_name: '',
            author_handle: '',
            author_avatar_url: '',
            text: '',
            timestamp: '',
            images: [],
            tweet_id: ''
        }};

        // Author name and handle
        const userCell = article.querySelector('[data-testid="User-Name"]');
        if (userCell) {{
            const spans = userCell.querySelectorAll('span');
            for (const span of spans) {{
                const text = span.textContent || '';
                if (text.startsWith('@')) {{
                    result.author_handle = text;
                }} else if (text && !text.includes('·') && !text.includes('Verified')) {{
                    result.author_name = text;
                }}
            }}
        }}

        // Avatar
        const avatar = article.querySelector('img[src*="profile_images"]');
        if (avatar) result.author_avatar_url = avatar.src;

        // Tweet text
        const tweetText = article.querySelector('[data-testid="tweetText"]');
        if (tweetText) result.text = tweetText.innerText;

        // Timestamp and tweet ID from link
        const timeEl = article.querySelector('time');
        if (timeEl) {{
            result.timestamp = timeEl.getAttribute('datetime');
            const link = timeEl.closest('a');
            if (link && link.href) {{
                const match = link.href.match(/status\\/(\\d+)/);
                if (match) result.tweet_id = match[1];
            }}
        }}

        // Images
        const photos = article.querySelectorAll('[data-testid="tweetPhoto"] img');
        photos.forEach(img => {{
            if (img.src && !img.src.includes('profile_images')) {{
                result.images.push(img.src);
            }}
        }});

        return result;
    }}
    """, article_selector)


def _dismiss_twitter_dialogs(page) -> None:
    """Aggressively dismiss Twitter login/signup dialogs and popups."""
    # Various selectors for close buttons and dismissable elements
    close_selectors = [
        '[aria-label="Close"]',
        'button[aria-label="Close"]',
        '[data-testid="xMigrationBottomBar"] [role="button"]',
        '[data-testid="sheetDialog"] [aria-label="Close"]',
        '[role="dialog"] [aria-label="Close"]',
        'div[data-testid="BottomBar"] button',
    ]

    for selector in close_selectors:
        try:
            buttons = page.query_selector_all(selector)
            for btn in buttons:
                try:
                    btn.click()
                    time.sleep(0.3)
                except Exception:
                    pass
        except Exception:
            pass

    # Try pressing Escape to close any modal
    try:
        page.keyboard.press("Escape")
        time.sleep(0.3)
    except Exception:
        pass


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

                # Aggressively dismiss any login/signup dialogs
                _dismiss_twitter_dialogs(page)

                # Wait for tweet
                try:
                    page.wait_for_selector('article[data-testid="tweet"]', timeout=15000)
                except PlaywrightTimeout:
                    return None

                time.sleep(1)

                # Dismiss dialogs again after content loads
                _dismiss_twitter_dialogs(page)

                # Extract main tweet data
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

                # Extract thread tweets if requested
                # NOTE: Twitter requires login to view thread replies, so thread extraction
                # may be limited or fail entirely for most tweets.
                thread_tweets = []
                if include_thread:
                    main_author_handle = tweet_data.get("author_handle", f"@{username}")

                    # Try to click "Show replies" or similar buttons
                    try:
                        show_buttons = page.query_selector_all('button, [role="button"]')
                        for btn in show_buttons:
                            try:
                                text = btn.inner_text().lower()
                                if 'show' in text and ('repl' in text or 'more' in text):
                                    btn.click()
                                    time.sleep(1)
                                    _dismiss_twitter_dialogs(page)
                                    break
                            except Exception:
                                pass
                    except Exception:
                        pass

                    # Scroll to load more tweets and collect thread
                    for scroll_attempt in range(8):  # More scrolls for longer threads
                        # Dismiss any popups before scrolling
                        _dismiss_twitter_dialogs(page)

                        page.evaluate("window.scrollBy(0, 600)")
                        time.sleep(1)

                        # Get all tweet articles after the main one
                        thread_data = page.evaluate("""
                        (mainAuthorHandle) => {
                            const articles = document.querySelectorAll('article[data-testid="tweet"]');
                            const threads = [];
                            let foundMain = false;

                            for (const article of articles) {
                                // Skip until we find the main tweet
                                const timeEl = article.querySelector('time');
                                const link = timeEl ? timeEl.closest('a') : null;

                                if (!foundMain) {
                                    foundMain = true;
                                    continue;  // Skip the main tweet
                                }

                                // Check if this tweet is from the same author
                                const userCell = article.querySelector('[data-testid="User-Name"]');
                                if (!userCell) continue;

                                let authorHandle = '';
                                const spans = userCell.querySelectorAll('span');
                                for (const span of spans) {
                                    const text = span.textContent || '';
                                    if (text.startsWith('@')) {
                                        authorHandle = text;
                                        break;
                                    }
                                }

                                // Only include tweets from the same author (thread continuation)
                                if (authorHandle.toLowerCase() !== mainAuthorHandle.toLowerCase()) {
                                    continue;
                                }

                                const tweetText = article.querySelector('[data-testid="tweetText"]');
                                if (!tweetText) continue;

                                const avatar = article.querySelector('img[src*="profile_images"]');
                                const photos = article.querySelectorAll('[data-testid="tweetPhoto"] img');
                                const images = [];
                                photos.forEach(img => {
                                    if (img.src && !img.src.includes('profile_images')) {
                                        images.push(img.src);
                                    }
                                });

                                // Get tweet ID
                                let tweetId = '';
                                if (link && link.href) {
                                    const match = link.href.match(/status\\/(\\d+)/);
                                    if (match) tweetId = match[1];
                                }

                                threads.push({
                                    tweet_id: tweetId,
                                    text: tweetText.innerText,
                                    timestamp: timeEl ? timeEl.getAttribute('datetime') : '',
                                    author_avatar_url: avatar ? avatar.src : '',
                                    images: images
                                });
                            }

                            return threads;
                        }
                        """, main_author_handle)

                        if thread_data:
                            for td in thread_data:
                                # Check if we already have this tweet
                                existing_ids = [t.id for t in thread_tweets]
                                if td.get("tweet_id") and td["tweet_id"] not in existing_ids:
                                    ts = datetime.now()
                                    if td.get("timestamp"):
                                        try:
                                            ts = datetime.fromisoformat(td["timestamp"].replace("Z", "+00:00"))
                                        except ValueError:
                                            pass

                                    thread_tweets.append(Tweet(
                                        id=td.get("tweet_id", ""),
                                        author_name=tweet_data.get("author_name", ""),
                                        author_handle=main_author_handle,
                                        author_avatar_url=td.get("author_avatar_url", ""),
                                        text=td.get("text", ""),
                                        timestamp=ts,
                                        likes=0,
                                        retweets=0,
                                        replies=0,
                                        views=0,
                                        images=td.get("images", []),
                                        videos=[],
                                        url=f"https://x.com/{username}/status/{td.get('tweet_id', '')}",
                                    ))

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
                    is_thread=len(thread_tweets) > 0,
                    thread_tweets=thread_tweets,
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

    # If thread is requested, we must use Playwright (APIs don't support threads)
    if include_thread:
        tweet = extract_from_twitter_direct(username, tweet_id, include_thread, headless)
        if tweet:
            return tweet
        # If Playwright fails, fall through to try APIs for at least the main tweet

    # Try vxtwitter/fxtwitter API first - better for articles and has more metadata
    tweet = extract_from_vxtwitter(username, tweet_id)
    if tweet:
        return tweet

    # Try Twitter's syndication API (official embed API)
    tweet = extract_from_syndication(username, tweet_id)
    if tweet:
        return tweet

    # Last resort: direct browser scraping (if not already tried)
    if not include_thread:
        tweet = extract_from_twitter_direct(username, tweet_id, include_thread, headless)
        if tweet:
            return tweet

    raise ValueError(
        "Could not extract tweet. This may be because:\n"
        "  - The tweet is private or deleted\n"
        "  - Twitter APIs are unavailable\n"
        "  - The tweet URL is invalid"
    )
