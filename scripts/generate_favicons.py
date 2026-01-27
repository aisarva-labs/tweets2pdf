#!/usr/bin/env python3
"""Generate favicon and social media assets for tweets2pdf.

Run this script after deployment to generate all favicon PNG files:
    python scripts/generate_favicons.py
"""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def create_gradient_icon(size: int, corner_radius_ratio: float = 0.1875) -> Image.Image:
    """Create a gradient icon with rounded corners and 'T' letter."""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))

    # Create gradient background
    for y in range(size):
        for x in range(size):
            # 135 degree gradient from #00a8e8 to #00d4ff
            t = (x + y) / (2 * size)
            r = int(0 + (0 - 0) * t)
            g = int(168 + (212 - 168) * t)
            b = int(232 + (255 - 232) * t)

            # Check if within rounded rectangle
            corner_radius = int(size * corner_radius_ratio)

            # Check corners
            in_shape = True
            # Top-left corner
            if x < corner_radius and y < corner_radius:
                if (x - corner_radius) ** 2 + (y - corner_radius) ** 2 > corner_radius ** 2:
                    in_shape = False
            # Top-right corner
            if x >= size - corner_radius and y < corner_radius:
                if (x - (size - corner_radius)) ** 2 + (y - corner_radius) ** 2 > corner_radius ** 2:
                    in_shape = False
            # Bottom-left corner
            if x < corner_radius and y >= size - corner_radius:
                if (x - corner_radius) ** 2 + (y - (size - corner_radius)) ** 2 > corner_radius ** 2:
                    in_shape = False
            # Bottom-right corner
            if x >= size - corner_radius and y >= size - corner_radius:
                if (x - (size - corner_radius)) ** 2 + (y - (size - corner_radius)) ** 2 > corner_radius ** 2:
                    in_shape = False

            if in_shape:
                img.putpixel((x, y), (r, g, b, 255))

    # Draw the "T" letter
    draw = ImageDraw.Draw(img)
    font_size = int(size * 0.55)

    # Try different font paths for different systems
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
        "/System/Library/Fonts/Helvetica.ttc",  # macOS
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",  # Arch Linux
        "C:\\Windows\\Fonts\\arial.ttf",  # Windows
    ]

    font = None
    for font_path in font_paths:
        try:
            font = ImageFont.truetype(font_path, font_size)
            break
        except (OSError, IOError):
            continue

    if font is None:
        font = ImageFont.load_default()

    # Get text bounding box
    bbox = draw.textbbox((0, 0), "T", font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    # Center the text
    x = (size - text_width) // 2 - bbox[0]
    y = (size - text_height) // 2 - bbox[1] - int(size * 0.02)

    draw.text((x, y), "T", fill=(255, 255, 255, 255), font=font)

    return img


def create_og_image(width: int = 1200, height: int = 630) -> Image.Image:
    """Create Open Graph social sharing image."""
    img = Image.new('RGB', (width, height), (12, 24, 33))  # --bg-primary color
    draw = ImageDraw.Draw(img)

    # Draw gradient background stripe
    stripe_height = 200
    stripe_y = (height - stripe_height) // 2
    for y in range(stripe_y, stripe_y + stripe_height):
        for x in range(width):
            t = x / width
            r = int(0 + (0 - 0) * t)
            g = int(168 + (212 - 168) * t)
            b = int(232 + (255 - 232) * t)
            # Fade at edges
            alpha = 1.0
            edge_dist = min(y - stripe_y, stripe_y + stripe_height - y)
            if edge_dist < 40:
                alpha = edge_dist / 40
            r = int(12 + (r - 12) * alpha * 0.3)
            g = int(24 + (g - 24) * alpha * 0.3)
            b = int(33 + (b - 33) * alpha * 0.3)
            img.putpixel((x, y), (r, g, b))

    # Draw icon
    icon_size = 120
    icon = create_gradient_icon(icon_size)
    icon_x = (width - icon_size) // 2
    icon_y = height // 2 - 100
    img.paste(icon, (icon_x, icon_y), icon)

    # Draw text
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    ]

    title_font = None
    subtitle_font = None
    for font_path in font_paths:
        try:
            title_font = ImageFont.truetype(font_path, 64)
            subtitle_font = ImageFont.truetype(font_path, 28)
            break
        except (OSError, IOError):
            continue

    if title_font is None:
        title_font = ImageFont.load_default()
        subtitle_font = ImageFont.load_default()

    # Title
    title = "tweets2pdf"
    bbox = draw.textbbox((0, 0), title, font=title_font)
    title_x = (width - (bbox[2] - bbox[0])) // 2
    title_y = height // 2 + 40
    draw.text((title_x, title_y), title, fill=(255, 255, 255), font=title_font)

    # Subtitle
    subtitle = "Convert Twitter Threads to PDF, EPUB & More"
    bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
    subtitle_x = (width - (bbox[2] - bbox[0])) // 2
    subtitle_y = title_y + 80
    draw.text((subtitle_x, subtitle_y), subtitle, fill=(136, 153, 166), font=subtitle_font)

    return img


def main():
    # Determine project root and static directory
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    static_dir = project_root / "web" / "static"
    static_dir.mkdir(parents=True, exist_ok=True)

    print(f"Generating favicons in {static_dir}...")

    # Generate all icon sizes
    sizes = {
        'favicon-16x16.png': 16,
        'favicon-32x32.png': 32,
        'apple-touch-icon.png': 180,
        'android-chrome-192x192.png': 192,
        'android-chrome-512x512.png': 512,
    }

    for filename, size in sizes.items():
        icon = create_gradient_icon(size)
        output_path = static_dir / filename
        icon.save(output_path, 'PNG')
        print(f"  Created {filename}")

    # Create favicon.ico (multi-size)
    icon_16 = create_gradient_icon(16)
    icon_32 = create_gradient_icon(32)
    ico_path = static_dir / 'favicon.ico'
    icon_16.save(ico_path, format='ICO', sizes=[(16, 16), (32, 32)])
    print("  Created favicon.ico")

    # Create OG image for social sharing
    og_image = create_og_image()
    og_path = static_dir / 'og-image.png'
    og_image.save(og_path, 'PNG')
    print("  Created og-image.png")

    print("\nAll favicon and social assets generated successfully!")
    print("\nMake sure to also have these files (already created):")
    print("  - favicon.svg")
    print("  - site.webmanifest")
    print("  - robots.txt")


if __name__ == '__main__':
    main()
