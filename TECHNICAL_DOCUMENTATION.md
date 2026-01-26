# ThreadSnap (tweets2pdf.com) - Technical Documentation

## Table of Contents
1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Tech Stack](#tech-stack)
4. [Project Structure](#project-structure)
5. [Core Components](#core-components)
6. [Data Flow](#data-flow)
7. [API Reference](#api-reference)
8. [Deployment](#deployment)
9. [Configuration](#configuration)
10. [Limitations & Known Issues](#limitations--known-issues)

---

## Overview

**ThreadSnap** is an open-source tool that converts Twitter/X posts into clean, readable documents. It extracts tweet content (including Twitter Articles) and generates output in multiple formats: PDF, HTML, Markdown, EPUB, and JSON.

### Key Features
- **No Twitter API required** - Uses public syndication APIs and browser automation
- **Multiple output formats** - PDF, HTML, Markdown, EPUB, JSON
- **Twitter Article support** - Full extraction of long-form Twitter Articles with images and formatting
- **Thread support** - Extract multi-tweet threads (limited by Twitter's login requirements)
- **Image embedding** - Base64 image embedding for self-contained documents
- **Web UI + CLI** - Both browser-based and command-line interfaces

### URLs
- **Production**: https://tweets2pdf.com
- **Repository**: https://github.com/AkhilGurrapu/threadsnap

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              ThreadSnap Architecture                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│    ┌──────────────┐         ┌──────────────┐         ┌──────────────┐      │
│    │   Web UI     │         │   Flask API  │         │     CLI      │      │
│    │ (index.html) │────────▶│  (app.py)    │◀────────│  (cli.py)    │      │
│    └──────────────┘         └──────┬───────┘         └──────────────┘      │
│                                    │                                        │
│                                    ▼                                        │
│    ┌────────────────────────────────────────────────────────────────┐      │
│    │                      EXTRACTOR (extractor.py)                   │      │
│    │  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐    │      │
│    │  │ vxtwitter   │  │ syndication │  │ Playwright Direct   │    │      │
│    │  │ API         │  │ API         │  │ (Articles/Threads)  │    │      │
│    │  └──────┬──────┘  └──────┬──────┘  └──────────┬──────────┘    │      │
│    │         │                │                    │                │      │
│    │         └────────────────┼────────────────────┘                │      │
│    │                          ▼                                     │      │
│    │                   Tweet Dataclass                              │      │
│    └────────────────────────────────────────────────────────────────┘      │
│                                    │                                        │
│                                    ▼                                        │
│    ┌────────────────────────────────────────────────────────────────┐      │
│    │                     TEMPLATER (templater.py)                    │      │
│    │  • Jinja2 HTML rendering                                       │      │
│    │  • Image downloading & base64 encoding                         │      │
│    │  • Markdown conversion                                         │      │
│    └────────────────────────────────────────────────────────────────┘      │
│                                    │                                        │
│                                    ▼                                        │
│    ┌────────────────────────────────────────────────────────────────┐      │
│    │                       GENERATORS                                │      │
│    │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐  │      │
│    │  │  PDF    │ │  HTML   │ │Markdown │ │  EPUB   │ │  JSON   │  │      │
│    │  │WeasyPrnt│ │ Jinja2  │ │ Custom  │ │ebooklib │ │ Native  │  │      │
│    │  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘  │      │
│    └────────────────────────────────────────────────────────────────┘      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Request Flow

1. **User Input** → Tweet URL submitted via Web UI or CLI
2. **Validation** → URL parsed to extract username and tweet ID
3. **Extraction** → Multiple APIs attempted in order:
   - vxtwitter/fxtwitter API (preferred - has article metadata)
   - Twitter syndication API (official embed API)
   - Playwright direct scraping (fallback, used for articles)
4. **Article Detection** → If tweet contains a Twitter Article, Playwright extracts full HTML content
5. **Templating** → Tweet data rendered to HTML using Jinja2 templates
6. **Image Embedding** → Images downloaded and converted to base64 data URIs
7. **Generation** → HTML converted to requested output format
8. **Response** → File sent to user, then deleted from server

---

## Tech Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| **Web Framework** | Flask 3.0 | REST API and web server |
| **Browser Automation** | Playwright | Tweet extraction, article scraping |
| **Template Engine** | Jinja2 | HTML generation |
| **PDF Generation** | WeasyPrint | HTML to PDF conversion |
| **EPUB Generation** | ebooklib | E-book format creation |
| **CLI Framework** | Click | Command-line interface |
| **Image Processing** | Pillow, requests | Image downloading and manipulation |
| **WSGI Server** | Gunicorn | Production server |
| **Reverse Proxy** | Nginx | SSL termination, static files |
| **SSL Certificates** | Let's Encrypt (certbot) | HTTPS |

### System Requirements
- **Python**: 3.11+
- **RAM**: 2GB minimum (Playwright + WeasyPrint)
- **Disk**: 1GB for dependencies
- **OS**: Linux (Ubuntu 22.04 recommended), macOS, Windows

---

## Project Structure

```
twitterconvert/
├── src/                          # Core library
│   ├── __init__.py              # Package init, version
│   ├── __main__.py              # Entry point for `python -m`
│   ├── cli.py                   # Click CLI implementation
│   ├── extractor.py             # Tweet extraction (APIs + Playwright)
│   ├── models.py                # Tweet dataclass
│   ├── templater.py             # HTML rendering, image embedding
│   └── generators/              # Output format generators
│       ├── __init__.py
│       ├── pdf.py               # WeasyPrint PDF generation
│       ├── html.py              # Standalone HTML export
│       ├── markdown.py          # Markdown export
│       ├── epub.py              # EPUB e-book generation
│       └── json_export.py       # JSON data export
│
├── web/                          # Flask web application
│   ├── __init__.py
│   ├── app.py                   # Flask routes and API
│   └── templates/
│       └── index.html           # Web UI (single-page app)
│
├── templates/                    # Jinja2 templates for output
│   ├── article.html             # Full document template
│   └── fragment.html            # Embeddable fragment template
│
├── terraform/                    # Infrastructure as Code
│   ├── main.tf                  # AWS EC2 configuration
│   └── deploy.sh                # Deployment script
│
├── .github/
│   └── workflows/
│       └── deploy.yml           # GitHub Actions CI/CD
│
├── requirements.txt             # Python dependencies
├── setup.py                     # Package installation
├── install.sh                   # EC2 setup script
└── TECHNICAL_DOCUMENTATION.md   # This file
```

---

## Core Components

### 1. Extractor (`src/extractor.py`)

The extractor is responsible for fetching tweet data from Twitter/X. It uses multiple strategies:

#### Extraction Methods (in order of preference)

```python
def extract_tweet(url: str, include_thread: bool = False, headless: bool = True) -> Tweet
```

1. **vxtwitter/fxtwitter API** (`extract_from_vxtwitter`)
   - Public APIs that mirror Twitter data
   - Best for: Regular tweets, article metadata
   - Endpoints:
     - `https://api.vxtwitter.com/{user}/status/{id}`
     - `https://api.fxtwitter.com/{user}/status/{id}`

2. **Twitter Syndication API** (`extract_from_syndication`)
   - Official Twitter embed API (no auth required)
   - Best for: Basic tweet data
   - Endpoint: `https://cdn.syndication.twimg.com/tweet-result?id={id}`

3. **Playwright Direct** (`extract_from_twitter_direct`)
   - Browser automation fallback
   - Best for: Threads, dynamic content
   - Limitation: Twitter blocks content without login

#### Twitter Article Extraction

```python
def extract_full_article(tweet_url: str, headless: bool = True) -> Optional[dict]
```

For Twitter Articles (long-form content), Playwright:
1. Navigates to tweet URL
2. Finds `[data-testid="twitterArticleRichTextView"]` element
3. Extracts article title from surrounding DOM
4. Processes HTML preserving:
   - H1/H2 headings (based on font-weight)
   - Paragraphs
   - Links
   - Images (upgraded to large size)
5. Returns `{html, text, images, title}`

### 2. Models (`src/models.py`)

```python
@dataclass
class Tweet:
    id: str                              # Tweet ID
    author_name: str                     # Display name
    author_handle: str                   # @username
    author_avatar_url: str               # Profile image URL
    text: str                            # Tweet text content
    timestamp: datetime                  # Posted time
    likes: int = 0                       # Like count
    retweets: int = 0                    # Retweet count
    replies: int = 0                     # Reply count
    views: int = 0                       # View count
    images: List[str] = []               # Image URLs
    videos: List[str] = []               # Video URLs
    quoted_tweet: Optional['Tweet'] = None
    is_thread: bool = False
    thread_tweets: List['Tweet'] = []    # Thread continuation
    url: str = ""                        # Original tweet URL
    article_html: Optional[str] = None   # HTML for Twitter Articles
```

### 3. Templater (`src/templater.py`)

Handles HTML generation and image processing.

#### Key Functions

```python
def prepare_tweet_for_template(tweet: Tweet, embed_images: bool = True) -> dict
```
- Converts Tweet dataclass to template-ready dict
- Downloads and embeds images as base64
- Handles Twitter Articles with embedded HTML

```python
def download_image_as_base64(url: str) -> Optional[str]
```
- Downloads image from URL
- Converts to base64 data URI
- Format: `data:{content-type};base64,{data}`

```python
def embed_images_in_html(html: str, embed: bool = True) -> str
```
- Finds all `<img>` tags in HTML
- Replaces `src` URLs with base64 data URIs

### 4. Generators (`src/generators/`)

#### PDF Generator (`pdf.py`)
```python
def generate_pdf(tweet: Tweet, output_path: str,
                 page_size: str = "a4",
                 embed_images: bool = True,
                 include_stats: bool = True) -> Path
```
- Uses WeasyPrint for HTML→PDF conversion
- Supports A4 and Letter page sizes
- CSS print media styles for proper pagination

#### HTML Generator (`html.py`)
```python
def generate_html(tweet: Tweet, output_path: str,
                  embed_images: bool = True,
                  include_stats: bool = True) -> Path
```
- Produces standalone HTML document
- All images embedded as base64 (no external dependencies)

#### Markdown Generator (`markdown.py`)
```python
def generate_markdown(tweet: Tweet, output_path: str,
                      include_stats: bool = True,
                      include_images: bool = True) -> Path
```
- Clean Markdown format
- Images as Markdown links or embedded

#### EPUB Generator (`epub.py`)
```python
def generate_epub(tweet: Tweet, output_path: str,
                  include_stats: bool = True) -> Path
```
- Uses ebooklib
- E-reader compatible format
- Embedded styles and images

#### JSON Generator (`json_export.py`)
```python
def generate_json(tweet: Tweet, output_path: str) -> Path
```
- Raw tweet data in JSON format
- Useful for further processing

### 5. Templates (`templates/`)

#### `article.html`
Full document template with:
- Twitter-style tweet card layout
- Article mode CSS for long-form content
- Responsive design
- Print-optimized styles

Key CSS classes:
```css
.tweet                    /* Main tweet container */
.tweet.article-mode       /* Twitter Article styling */
.tweet-header             /* Author avatar, name, handle */
.tweet-text               /* Content area */
.tweet-images             /* Image gallery */
.tweet-footer             /* Timestamp, stats */
.article-title            /* H1 for article titles */
```

---

## Data Flow

### Web UI Flow

```
┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐
│  User   │    │ Browser │    │  Nginx  │    │ Gunicorn│    │  Flask  │
│         │    │         │    │         │    │         │    │         │
└────┬────┘    └────┬────┘    └────┬────┘    └────┬────┘    └────┬────┘
     │              │              │              │              │
     │  1. Paste URL│              │              │              │
     │─────────────▶│              │              │              │
     │              │              │              │              │
     │              │ 2. POST /api/convert        │              │
     │              │─────────────▶│─────────────▶│─────────────▶│
     │              │              │              │              │
     │              │              │              │    3. Extract tweet
     │              │              │              │    4. Generate file
     │              │              │              │              │
     │              │  5. File download (binary)  │              │
     │              │◀─────────────│◀─────────────│◀─────────────│
     │              │              │              │              │
     │ 6. Save file │              │              │              │
     │◀─────────────│              │              │              │
```

### CLI Flow

```bash
$ twitterconvert https://x.com/user/status/123 -o tweet.pdf --thread

1. Parse arguments (Click)
2. Validate URL
3. extract_tweet(url, include_thread=True)
   ├── Try vxtwitter API
   ├── Try syndication API
   └── Try Playwright (if needed)
4. generate_pdf(tweet, "tweet.pdf")
   ├── render_html(tweet)
   ├── Download/embed images
   └── WeasyPrint HTML→PDF
5. Save file to disk
```

---

## API Reference

### REST API Endpoints

#### `POST /api/convert`

Convert a tweet to the requested format.

**Request Body:**
```json
{
    "url": "https://x.com/user/status/123456789",
    "format": "pdf",
    "include_thread": false,
    "include_images": true,
    "include_stats": true
}
```

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `url` | string | Yes | - | Twitter/X post URL |
| `format` | string | No | `"pdf"` | Output format: `pdf`, `html`, `md`, `epub`, `json` |
| `include_thread` | boolean | No | `false` | Extract thread replies |
| `include_images` | boolean | No | `true` | Embed images in output |
| `include_stats` | boolean | No | `true` | Include engagement stats |

**Response:**
- **Success**: Binary file download with appropriate Content-Type
- **Error**: JSON `{"error": "message"}`

**Status Codes:**
- `200` - Success, file returned
- `400` - Invalid URL or parameters
- `500` - Extraction or conversion failed

#### `GET /api/health`

Health check endpoint.

**Response:**
```json
{"status": "ok"}
```

---

## Deployment

### Infrastructure

```
┌─────────────────────────────────────────────────────────────┐
│                        AWS EC2                               │
│                    (m7i-flex.large)                         │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                     Ubuntu 22.04                      │   │
│  │                                                       │   │
│  │   ┌─────────┐      ┌─────────┐      ┌───────────┐   │   │
│  │   │  Nginx  │─────▶│Gunicorn │─────▶│   Flask   │   │   │
│  │   │  :80    │      │  :5000  │      │   App     │   │   │
│  │   │  :443   │      │         │      │           │   │   │
│  │   └─────────┘      └─────────┘      └───────────┘   │   │
│  │        │                                             │   │
│  │        ▼                                             │   │
│  │   Let's Encrypt                                      │   │
│  │   (certbot)                                          │   │
│  │                                                       │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
          │
          │ DNS
          ▼
    tweets2pdf.com → 203.0.113.10
```

### Server Setup

```bash
# 1. Install system dependencies
sudo apt-get update
sudo apt-get install -y python3-pip python3-venv nginx \
    libpango-1.0-0 libharfbuzz0b libpangoft2-1.0-0 \
    libffi-dev libcairo2 fonts-noto-color-emoji

# 2. Create application directory
sudo mkdir -p /opt/threadsnap/app
cd /opt/threadsnap/app

# 3. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 4. Install Python dependencies
pip install -r requirements.txt

# 5. Install Playwright browsers
playwright install chromium --with-deps

# 6. Configure systemd service
sudo systemctl enable threadsnap
sudo systemctl start threadsnap

# 7. Configure nginx
sudo ln -s /etc/nginx/sites-available/threadsnap /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

# 8. Setup SSL
sudo certbot --nginx -d tweets2pdf.com -d www.tweets2pdf.com
```

### Systemd Service (`/etc/systemd/system/threadsnap.service`)

```ini
[Unit]
Description=ThreadSnap Tweet Converter
After=network.target

[Service]
Type=simple
User=threadsnap
Group=threadsnap
WorkingDirectory=/opt/threadsnap/app
Environment="PATH=/opt/threadsnap/app/venv/bin"
ExecStart=/opt/threadsnap/app/venv/bin/gunicorn \
    --workers 2 \
    --bind 127.0.0.1:5000 \
    --timeout 120 \
    web.app:app
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### Nginx Configuration (`/etc/nginx/sites-available/threadsnap`)

```nginx
server {
    listen 80;
    listen 443 ssl;
    server_name tweets2pdf.com www.tweets2pdf.com;

    ssl_certificate /etc/letsencrypt/live/tweets2pdf.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/tweets2pdf.com/privkey.pem;

    client_max_body_size 10M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
        proxy_connect_timeout 120s;
    }
}
```

### CI/CD (GitHub Actions)

The `.github/workflows/deploy.yml` workflow:

1. **Trigger**: Push to `main` branch
2. **Steps**:
   - Checkout code
   - Setup SSH key from secrets
   - Create deployment tarball
   - Upload to EC2 via SCP
   - Extract and install on server
   - Restart threadsnap service
   - Verify health endpoint

**Required Secrets:**
- `EC2_HOST` - Server IP address
- `EC2_SSH_PRIVATE_KEY` - SSH private key for deployment

---

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PORT` | `5000` | Flask server port |
| `FLASK_DEBUG` | `false` | Enable debug mode |

### CLI Options

```
Usage: twitterconvert [OPTIONS] URL

Options:
  -o, --output PATH        Output file path
  -t, --thread             Include thread replies
  --type [pdf|html|md|epub|json]
                           Output format (default: pdf)
  --page-size [a4|letter]  Page size for PDF
  --no-images              Skip image embedding
  --no-stats               Hide engagement statistics
  --headless/--no-headless Run browser in headless mode
  -v, --verbose            Enable verbose output
  --version                Show version
  --help                   Show this message
```

---

## Limitations & Known Issues

### 1. Thread Extraction

**Issue**: Twitter requires login to view thread replies.

**Impact**: Thread extraction (`--thread` flag) returns empty or partial results.

**Workaround**: Currently none without Twitter API authentication.

**Potential Fix**: Implement Twitter API v2 with Bearer Token authentication.

### 2. Rate Limiting

**Issue**: Twitter and proxy APIs may rate-limit requests.

**Impact**: Extraction fails with timeout or 429 errors.

**Mitigation**:
- Random delays between requests
- User-agent rotation
- Fallback to multiple APIs

### 3. Private/Deleted Tweets

**Issue**: Cannot access private or deleted tweets.

**Impact**: Extraction fails with clear error message.

**Expected Behavior**: By design - only public tweets supported.

### 4. Large Articles

**Issue**: Very long Twitter Articles may timeout.

**Impact**: Partial extraction or failure.

**Mitigation**:
- Increased timeout (120s)
- Multiple scroll attempts
- Lazy image loading

### 5. Emoji Rendering

**Issue**: Some emojis may not render in PDFs.

**Fix**: Install `fonts-noto-color-emoji` on server:
```bash
sudo apt install fonts-noto-color-emoji
sudo systemctl restart threadsnap
```

### 6. Memory Usage

**Issue**: Playwright + WeasyPrint can use significant RAM.

**Requirements**: Minimum 2GB RAM recommended.

**Mitigation**:
- Single Chromium instance per request
- File cleanup after download
- Gunicorn worker limits

---

## Development

### Local Setup

```bash
# Clone repository
git clone https://github.com/AkhilGurrapu/threadsnap.git
cd threadsnap

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -e .

# Install Playwright browsers
playwright install chromium

# Run development server
python -m web.app
# or
flask --app web.app run --debug

# Run CLI
twitterconvert https://x.com/user/status/123 -o test.pdf
```

### Testing

```bash
# Test extraction
python -c "
from src.extractor import extract_tweet
tweet = extract_tweet('https://x.com/user/status/123')
print(tweet.text)
"

# Test PDF generation
python -c "
from src.extractor import extract_tweet
from src.generators import generate_pdf
tweet = extract_tweet('https://x.com/user/status/123')
generate_pdf(tweet, 'test.pdf')
"
```

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-01 | Initial release |
| 1.1.0 | 2026-01 | Twitter Article support with images |
| 1.2.0 | 2026-01 | Article title extraction |

---

## License

MIT License - See LICENSE file for details.

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes
4. Submit pull request

## Support

- GitHub Issues: https://github.com/AkhilGurrapu/threadsnap/issues
- Domain: https://tweets2pdf.com
