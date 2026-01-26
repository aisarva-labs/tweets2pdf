"""Data models for tweet extraction."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class Tweet:
    """Represents a single tweet with all its metadata."""

    id: str
    author_name: str
    author_handle: str
    author_avatar_url: str
    text: str
    timestamp: datetime
    likes: int = 0
    retweets: int = 0
    replies: int = 0
    views: int = 0
    images: List[str] = field(default_factory=list)
    videos: List[str] = field(default_factory=list)
    quoted_tweet: Optional['Tweet'] = None
    is_thread: bool = False
    thread_tweets: List['Tweet'] = field(default_factory=list)
    url: str = ""
    article_html: Optional[str] = None  # HTML content for Twitter Articles

    def to_dict(self) -> dict:
        """Convert tweet to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "author_name": self.author_name,
            "author_handle": self.author_handle,
            "author_avatar_url": self.author_avatar_url,
            "text": self.text,
            "timestamp": self.timestamp.isoformat(),
            "likes": self.likes,
            "retweets": self.retweets,
            "replies": self.replies,
            "views": self.views,
            "images": self.images,
            "videos": self.videos,
            "quoted_tweet": self.quoted_tweet.to_dict() if self.quoted_tweet else None,
            "is_thread": self.is_thread,
            "thread_tweets": [t.to_dict() for t in self.thread_tweets],
            "url": self.url,
            "article_html": self.article_html,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Tweet':
        """Create Tweet from dictionary."""
        thread_tweets = [cls.from_dict(t) for t in data.get("thread_tweets", [])]
        quoted = cls.from_dict(data["quoted_tweet"]) if data.get("quoted_tweet") else None

        return cls(
            id=data["id"],
            author_name=data["author_name"],
            author_handle=data["author_handle"],
            author_avatar_url=data["author_avatar_url"],
            text=data["text"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            likes=data.get("likes", 0),
            retweets=data.get("retweets", 0),
            replies=data.get("replies", 0),
            views=data.get("views", 0),
            images=data.get("images", []),
            videos=data.get("videos", []),
            quoted_tweet=quoted,
            is_thread=data.get("is_thread", False),
            thread_tweets=thread_tweets,
            url=data.get("url", ""),
            article_html=data.get("article_html"),
        )


def format_number(num: int) -> str:
    """Format large numbers with K/M suffixes."""
    if num >= 1_000_000:
        return f"{num / 1_000_000:.1f}M"
    elif num >= 1_000:
        return f"{num / 1_000:.1f}K"
    return str(num)
