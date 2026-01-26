"""PDF generation using WeasyPrint."""

from pathlib import Path
from typing import Literal

from weasyprint import HTML, CSS

from ..models import Tweet
from ..templater import render_html


def generate_pdf(
    tweet: Tweet,
    output_path: str,
    page_size: Literal["a4", "letter"] = "a4",
    embed_images: bool = True,
    include_stats: bool = True,
) -> Path:
    """
    Generate a PDF from a tweet.

    Args:
        tweet: Tweet object to render
        output_path: Path for the output PDF file
        page_size: Page size ('a4' or 'letter')
        embed_images: Whether to embed images in the PDF
        include_stats: Whether to include engagement stats

    Returns:
        Path to the generated PDF file
    """
    output_path = Path(output_path)

    # Render HTML
    html_content = render_html(tweet, embed_images=embed_images, include_stats=include_stats)

    # Page size CSS
    if page_size == "letter":
        page_css = "@page { size: letter; margin: 1in; }"
    else:
        page_css = "@page { size: A4; margin: 2cm; }"

    # Create PDF with WeasyPrint
    html_doc = HTML(string=html_content)
    css = CSS(string=page_css)

    html_doc.write_pdf(output_path, stylesheets=[css])

    return output_path
