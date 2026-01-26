"""Command-line interface for Twitter PDF Converter."""

import sys
from pathlib import Path
from typing import Optional

import click

from . import __version__
from .extractor import extract_tweet
from .generators import (
    generate_pdf,
    generate_html,
    generate_markdown,
    generate_epub,
    generate_json,
)


OUTPUT_TYPES = ["pdf", "html", "md", "epub", "json"]
PAGE_SIZES = ["a4", "letter"]


def get_default_filename(url: str, output_type: str) -> str:
    """Generate default output filename from URL."""
    try:
        parts = url.rstrip("/").split("/")
        tweet_id = parts[-1].split("?")[0]
        return f"tweet_{tweet_id}.{output_type}"
    except Exception:
        return f"tweet.{output_type}"


@click.command()
@click.argument("url")
@click.option(
    "-o", "--output",
    type=click.Path(),
    help="Output file path. Defaults to tweet_<id>.<format>",
)
@click.option(
    "-t", "--thread",
    is_flag=True,
    default=False,
    help="Include thread replies from the same author",
)
@click.option(
    "--type",
    "output_type",
    type=click.Choice(OUTPUT_TYPES, case_sensitive=False),
    default="pdf",
    help="Output format (default: pdf)",
)
@click.option(
    "--page-size",
    type=click.Choice(PAGE_SIZES, case_sensitive=False),
    default="a4",
    help="Page size for PDF output (default: a4)",
)
@click.option(
    "--no-images",
    is_flag=True,
    default=False,
    help="Skip image embedding (faster, smaller files)",
)
@click.option(
    "--no-stats",
    is_flag=True,
    default=False,
    help="Hide engagement statistics",
)
@click.option(
    "--headless/--no-headless",
    default=True,
    help="Run browser in headless mode (default: headless)",
)
@click.option(
    "-v", "--verbose",
    is_flag=True,
    default=False,
    help="Enable verbose output",
)
@click.version_option(version=__version__)
def main(
    url: str,
    output: Optional[str],
    thread: bool,
    output_type: str,
    page_size: str,
    no_images: bool,
    no_stats: bool,
    headless: bool,
    verbose: bool,
):
    """
    Convert Twitter/X posts to clean, readable documents.

    URL should be a Twitter/X post URL, e.g.:
    https://x.com/username/status/1234567890

    Examples:

    \b
      # Convert a tweet to PDF
      twitterconvert https://x.com/user/status/123 -o tweet.pdf

    \b
      # Convert with thread
      twitterconvert https://x.com/user/status/123 --thread -o thread.pdf

    \b
      # Convert to Markdown
      twitterconvert https://x.com/user/status/123 --type md -o tweet.md

    \b
      # Convert to EPUB for e-readers
      twitterconvert https://x.com/user/status/123 --type epub -o tweet.epub
    """
    # Validate URL
    if not url.startswith(("https://twitter.com/", "https://x.com/", "http://twitter.com/", "http://x.com/")):
        click.echo("Error: Invalid URL. Please provide a Twitter/X post URL.", err=True)
        click.echo("Example: https://x.com/username/status/1234567890", err=True)
        sys.exit(1)

    # Determine output path
    if output is None:
        output = get_default_filename(url, output_type)

    output_path = Path(output)

    # Ensure correct extension
    expected_ext = f".{output_type}"
    if output_path.suffix.lower() != expected_ext:
        output_path = output_path.with_suffix(expected_ext)

    if verbose:
        click.echo(f"Extracting tweet from: {url}")
        if thread:
            click.echo("Including thread replies...")

    try:
        # Extract tweet data
        with click.progressbar(
            length=3,
            label="Processing",
            show_pos=True,
        ) as bar:
            bar.update(0)

            if verbose:
                click.echo("\n  Fetching tweet...")

            tweet = extract_tweet(url, include_thread=thread, headless=headless)
            bar.update(1)

            if verbose:
                click.echo(f"  Found: {tweet.author_name} ({tweet.author_handle})")
                click.echo(f"  Text: {tweet.text[:100]}..." if len(tweet.text) > 100 else f"  Text: {tweet.text}")
                if tweet.is_thread:
                    click.echo(f"  Thread: {len(tweet.thread_tweets)} additional tweets")

            if verbose:
                click.echo(f"\n  Generating {output_type.upper()}...")

            # Generate output
            embed_images = not no_images
            include_stats = not no_stats

            if output_type == "pdf":
                generate_pdf(
                    tweet,
                    str(output_path),
                    page_size=page_size,
                    embed_images=embed_images,
                    include_stats=include_stats,
                )
            elif output_type == "html":
                generate_html(
                    tweet,
                    str(output_path),
                    embed_images=embed_images,
                    include_stats=include_stats,
                )
            elif output_type == "md":
                generate_markdown(
                    tweet,
                    str(output_path),
                    include_stats=include_stats,
                    include_images=embed_images,
                )
            elif output_type == "epub":
                generate_epub(
                    tweet,
                    str(output_path),
                    include_stats=include_stats,
                )
            elif output_type == "json":
                generate_json(tweet, str(output_path))

            bar.update(2)

        click.echo(f"\nSaved to: {output_path.absolute()}")

    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
