#!/bin/bash
# Installation script for Twitter PDF Converter
# Compatible with Ubuntu EC2 instances (m7i-flex.large or similar)

set -e

echo "=== Twitter PDF Converter Installation ==="
echo ""

# Detect OS
if [[ -f /etc/os-release ]]; then
    . /etc/os-release
    OS=$ID
else
    OS=$(uname -s)
fi

echo "Detected OS: $OS"
echo ""

# Install system dependencies
echo "Installing system dependencies..."
if [[ "$OS" == "ubuntu" || "$OS" == "debian" ]]; then
    sudo apt-get update
    sudo apt-get install -y \
        python3-pip \
        python3-venv \
        libpango-1.0-0 \
        libharfbuzz0b \
        libpangoft2-1.0-0 \
        libffi-dev \
        libcairo2 \
        libcairo2-dev \
        libgdk-pixbuf2.0-0 \
        libffi-dev \
        shared-mime-info
elif [[ "$OS" == "amzn" || "$OS" == "rhel" || "$OS" == "centos" ]]; then
    sudo yum install -y \
        python3-pip \
        python3-devel \
        pango \
        cairo \
        cairo-devel \
        gdk-pixbuf2 \
        libffi-devel
elif [[ "$OS" == "Darwin" ]]; then
    echo "macOS detected. Installing via Homebrew..."
    if ! command -v brew &> /dev/null; then
        echo "Homebrew not found. Please install Homebrew first."
        exit 1
    fi
    brew install cairo pango gdk-pixbuf libffi
else
    echo "Unsupported OS. Please install dependencies manually:"
    echo "  - Python 3.9+"
    echo "  - Cairo"
    echo "  - Pango"
    echo "  - GDK-Pixbuf"
    echo "  - libffi"
fi

echo ""
echo "Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

echo ""
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "Installing Playwright and Chromium..."
playwright install chromium --with-deps

echo ""
echo "Installing twitterconvert..."
pip install -e .

echo ""
echo "=== Installation Complete ==="
echo ""
echo "To activate the virtual environment:"
echo "  source venv/bin/activate"
echo ""
echo "To convert a tweet:"
echo "  python -m src https://x.com/user/status/123 -o tweet.pdf"
echo ""
echo "Or after installation:"
echo "  twitterconvert https://x.com/user/status/123 -o tweet.pdf"
echo ""
