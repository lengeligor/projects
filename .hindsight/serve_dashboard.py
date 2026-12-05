#!/usr/bin/env python3
"""
Simple HTTP server to serve the Hindsight dashboard.

Usage:
    python3 .hindsight/serve_dashboard.py
    
Then open http://localhost:8000 in your browser.
"""

import http.server
import socketserver
import os
import sys
from datetime import datetime


PORT = 8000
DIRECTORY = os.path.dirname(os.path.abspath(__file__))


class Handler(http.server.SimpleHTTPRequestHandler):
    """Custom handler with CORS and project-aware serving."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)
    
    def end_headers(self):
        # Add CORS headers for local development
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()
    
    def log_message(self, format, *args):
        # Suppress default logging for cleaner output
        pass


def main():
    print(f"\n{'='*60}")
    print(f"Hindsight Dashboard Server")
    print(f"{'='*60}")
    print(f"Starting server at http://localhost:{PORT}")
    print(f"Serving from: {DIRECTORY}")
    print(f"\nOpen your browser and go to: http://localhost:{PORT}")
    print(f"Press Ctrl+C to stop the server\n")
    
    try:
        with socketserver.TCPServer(("", PORT), Handler) as httpd:
            print(f"Server running at {datetime.now().strftime('%H:%M:%S')}")
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\nServer stopped.")
        sys.exit(0)
    except OSError as e:
        if e.errno == 98:  # Address already in use
            print(f"Port {PORT} is already in use. Try a different port or kill the existing process.")
        else:
            print(f"Error starting server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()