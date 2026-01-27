"""Flask web application for Twitter/X to PDF converter."""

import os
import uuid
import tempfile
from pathlib import Path

from flask import Flask, request, jsonify, send_file, render_template
from flask_cors import CORS

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.extractor import extract_tweet
from src.generators import (
    generate_pdf,
    generate_html,
    generate_markdown,
    generate_epub,
    generate_json,
)

app = Flask(__name__,
            template_folder='templates',
            static_folder='static')
CORS(app)

# Temp directory for generated files (cleaned up after download)
TEMP_DIR = Path(tempfile.gettempdir()) / "twitterconvert"
TEMP_DIR.mkdir(exist_ok=True)


@app.route('/')
def index():
    """Serve the main page."""
    return render_template('index.html')


@app.route('/favicon.ico')
def favicon():
    """Serve favicon at root level."""
    return send_file(
        Path(app.static_folder) / 'favicon.ico',
        mimetype='image/vnd.microsoft.icon'
    )


@app.route('/robots.txt')
def robots():
    """Serve robots.txt at root level."""
    return send_file(
        Path(app.static_folder) / 'robots.txt',
        mimetype='text/plain'
    )


@app.route('/api/convert', methods=['POST'])
def convert_tweet():
    """
    Convert a tweet to the requested format.

    Request JSON:
    {
        "url": "https://x.com/user/status/123",
        "format": "pdf",  # pdf, html, md, epub, json
        "include_thread": false,
        "include_images": true,
        "include_stats": true
    }

    Returns: File download
    """
    try:
        data = request.get_json()

        if not data or 'url' not in data:
            return jsonify({'error': 'Missing tweet URL'}), 400

        url = data['url'].strip()
        output_format = data.get('format', 'pdf').lower()
        include_thread = data.get('include_thread', False)
        include_images = data.get('include_images', True)
        include_stats = data.get('include_stats', True)

        # Validate URL
        if not url.startswith(('https://twitter.com/', 'https://x.com/',
                               'http://twitter.com/', 'http://x.com/')):
            return jsonify({'error': 'Invalid Twitter/X URL'}), 400

        # Validate format
        valid_formats = ['pdf', 'html', 'md', 'epub', 'json']
        if output_format not in valid_formats:
            return jsonify({'error': f'Invalid format. Use: {", ".join(valid_formats)}'}), 400

        # Extract tweet
        tweet = extract_tweet(url, include_thread=include_thread, headless=True)

        # Generate unique filename
        file_id = str(uuid.uuid4())[:8]
        filename = f"tweet_{tweet.id}_{file_id}.{output_format}"
        output_path = TEMP_DIR / filename

        # Generate output
        if output_format == 'pdf':
            generate_pdf(tweet, str(output_path),
                        embed_images=include_images,
                        include_stats=include_stats)
            mimetype = 'application/pdf'
        elif output_format == 'html':
            generate_html(tweet, str(output_path),
                         embed_images=include_images,
                         include_stats=include_stats)
            mimetype = 'text/html'
        elif output_format == 'md':
            generate_markdown(tweet, str(output_path),
                             include_stats=include_stats,
                             include_images=include_images)
            mimetype = 'text/markdown'
        elif output_format == 'epub':
            generate_epub(tweet, str(output_path),
                         include_stats=include_stats)
            mimetype = 'application/epub+zip'
        elif output_format == 'json':
            generate_json(tweet, str(output_path))
            mimetype = 'application/json'

        # Send file and schedule cleanup
        response = send_file(
            output_path,
            mimetype=mimetype,
            as_attachment=True,
            download_name=filename
        )

        # Clean up file after sending (using callback)
        @response.call_on_close
        def cleanup():
            try:
                if output_path.exists():
                    output_path.unlink()
            except Exception:
                pass

        return response

    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Conversion failed: {str(e)}'}), 500


@app.route('/api/health')
def health():
    """Health check endpoint."""
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'false').lower() == 'true'
    app.run(host='0.0.0.0', port=port, debug=debug)
