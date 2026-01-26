# Twitter/X to PDF Converter

Convert Twitter/X posts to clean, article-style PDFs and other formats. No Twitter UI clutter, no login prompts - just the content you want to read.

## Features

- **Clean output** - Article-style formatting, no Twitter UI chrome
- **Multiple formats** - PDF, HTML, Markdown, EPUB, JSON
- **Thread support** - Extract entire threads with `--thread` flag
- **Image embedding** - Automatically downloads and embeds images
- **Lightweight** - Runs on AWS t2.micro/m7i-flex instances
- **Public tweets only** - No authentication required

## Installation

### Quick Install (Ubuntu/Debian)

```bash
git clone https://github.com/yourusername/twitterconvert.git
cd twitterconvert
chmod +x install.sh
./install.sh
```

### Manual Install

```bash
# Install system dependencies (Ubuntu/Debian)
sudo apt-get install -y python3-pip python3-venv \
    libpango-1.0-0 libharfbuzz0b libpangoft2-1.0-0 \
    libffi-dev libcairo2

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browser
playwright install chromium --with-deps
```

### macOS

```bash
brew install cairo pango gdk-pixbuf libffi
pip install -r requirements.txt
playwright install chromium
```

## Usage

### Basic Usage

```bash
# Convert a tweet to PDF
python -m src https://x.com/user/status/1234567890 -o tweet.pdf

# Or use the command after installation
twitterconvert https://x.com/user/status/1234567890 -o tweet.pdf
```

### Output Formats

```bash
# PDF (default)
python -m src https://x.com/user/status/123 -o tweet.pdf

# HTML
python -m src https://x.com/user/status/123 --type html -o tweet.html

# Markdown
python -m src https://x.com/user/status/123 --type md -o tweet.md

# EPUB (for e-readers)
python -m src https://x.com/user/status/123 --type epub -o tweet.epub

# JSON (raw data)
python -m src https://x.com/user/status/123 --type json -o tweet.json
```

### Thread Extraction

```bash
# Include thread replies from the same author
python -m src https://x.com/user/status/123 --thread -o thread.pdf
```

### Options

| Option | Short | Description |
|--------|-------|-------------|
| `--output` | `-o` | Output file path |
| `--thread` | `-t` | Include thread replies |
| `--type` | | Output format: pdf, html, md, epub, json |
| `--page-size` | | PDF page size: a4, letter |
| `--no-images` | | Skip image embedding |
| `--no-stats` | | Hide engagement statistics |
| `--verbose` | `-v` | Enable verbose output |
| `--help` | | Show help message |

## AWS EC2 Deployment

This tool is designed to run on AWS EC2 instances, including the cost-effective m7i-flex.large (8GB RAM, 2 vCPU).

```bash
# SSH into your instance
ssh ec2-user@your-instance

# Clone and install
git clone https://github.com/yourusername/twitterconvert.git
cd twitterconvert
./install.sh

# Activate environment and run
source venv/bin/activate
python -m src https://x.com/user/status/123 -o output.pdf
```

Memory usage is typically 300-500MB, well within the 8GB available.

## Output Example

The tool generates clean, article-style documents:

```
┌────────────────────────────────────────┐
│  ┌──────┐                              │
│  │avatar│  Author Name  @handle        │
│  └──────┘                              │
├────────────────────────────────────────┤
│                                        │
│  Tweet text with proper typography,    │
│  line height, and readable font size.  │
│                                        │
│  ┌────────────────────────────────┐   │
│  │         Embedded Image         │   │
│  └────────────────────────────────┘   │
│                                        │
├────────────────────────────────────────┤
│  Jan 25, 2026 · 1:34 AM               │
│  💬 237  🔁 648  ❤️ 5.7K  👁 969K       │
└────────────────────────────────────────┘
```

## Limitations

- **Public tweets only** - Private/protected tweets are not supported
- **Rate limiting** - Twitter may rate-limit repeated requests
- **No authentication** - Cannot access tweets requiring login
- **Media** - Videos are not embedded (poster images are used)

## Tech Stack

| Component | Library |
|-----------|---------|
| Browser automation | Playwright |
| Template engine | Jinja2 |
| PDF generation | WeasyPrint |
| EPUB generation | ebooklib |
| CLI interface | Click |
| Image handling | Pillow, requests |

## License

MIT License - see LICENSE file for details.

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests.
