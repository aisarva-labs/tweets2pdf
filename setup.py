"""Setup script for twitterconvert."""

from setuptools import setup, find_packages
from pathlib import Path

# Read README for long description
readme_path = Path(__file__).parent / "README.md"
long_description = ""
if readme_path.exists():
    long_description = readme_path.read_text(encoding="utf-8")

setup(
    name="twitterconvert",
    version="1.0.0",
    description="Convert Twitter/X posts to clean, readable PDFs and other formats",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Your Name",
    author_email="your.email@example.com",
    url="https://github.com/yourusername/twitterconvert",
    license="MIT",
    packages=find_packages(),
    package_dir={"twitterconvert": "src"},
    package_data={
        "twitterconvert": ["../templates/*.html", "../templates/*.css"],
    },
    include_package_data=True,
    python_requires=">=3.9",
    install_requires=[
        "playwright>=1.40.0",
        "Jinja2>=3.1.0",
        "weasyprint>=60.0",
        "ebooklib>=0.18",
        "click>=8.1.0",
        "Pillow>=10.0.0",
        "requests>=2.31.0",
    ],
    entry_points={
        "console_scripts": [
            "twitterconvert=src.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Utilities",
    ],
    keywords="twitter x pdf converter epub markdown",
)
