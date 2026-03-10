#!/usr/bin/env python3
"""
Frontend Static Server for V14 Travel Itinerary Engine
Serves the frontend and connects to the V14 backend API.
"""

import os
import json
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse
import requests
from pathlib import Path

class FrontendHandler(SimpleHTTPRequestHandler):
    """Custom handler that serves frontend and proxies API requests to V14 backend."""
    
    def __init__(self, *args, **kwargs):
        self.v14_backend = "http://localhost:8000"
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests - serve static files or proxy to V14 backend."""
        parsed = urlparse(self.path)
        
        # Proxy API requests to V14 backend
        if parsed.path.startswith('/api/') or parsed.path in ['/health', '/metrics', '/generate-itinerary']:
            self.proxy_to_v14()
        else:
            # Serve static files
            super().do_GET()
    
    def do_POST(self):
        """Handle POST requests - proxy to V14 backend."""
        parsed = urlparse(self.path)
        
        # Proxy API requests to V14 backend
        if parsed.path.startswith('/api/') or parsed.path in ['/health', '/metrics', '/generate-itinerary']:
            self.proxy_to_v14()
        else:
            self.send_error(404, "Not Found")
    
    def proxy_to_v14(self):
        """Proxy request to V14 backend."""
        try:
            # Read request body if any
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length) if content_length > 0 else None
            
            # Make request to V14 backend
            url = f"{self.v14_backend}{self.path}"
            headers = dict(self.headers)
            
            # Remove host header to avoid conflicts
            headers.pop('host', None)
            
            response = requests.request(
                method=self.command,
                url=url,
                headers=headers,
                data=body,
                timeout=30
            )
            
            # Send response back to client
            self.send_response(response.status_code)
            
            # Copy headers from V14 response
            for header, value in response.headers.items():
                if header.lower() not in ['content-length', 'transfer-encoding']:
                    self.send_header(header, value)
            
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
            self.end_headers()
            
            # Send response body
            if response.content:
                self.wfile.write(response.content)
                
        except requests.exceptions.RequestException as e:
            print(f"Proxy error: {e}")
            self.send_error(502, f"Backend proxy error: {str(e)}")
        except Exception as e:
            print(f"Unexpected error: {e}")
            self.send_error(500, f"Internal server error: {str(e)}")
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
    
    def log_message(self, format, *args):
        """Custom logging to reduce noise."""
        if self.path.startswith('/generate-itinerary'):
            print(f"[V14 API] {format % args}")
        elif not self.path.endswith(('.css', '.js', '.ico')):
            print(f"[Frontend] {format % args}")

def main():
    """Start the frontend server."""
    # Change to frontend directory
    frontend_dir = Path(__file__).parent
    os.chdir(frontend_dir)
    
    # Find available port
    port = 3000
    while port < 3010:
        try:
            server = HTTPServer(('localhost', port), FrontendHandler)
            print(f"🌐 Travel Planner Pro running on http://localhost:{port}")
            print(f"🔗 Connected to V15 Production Engine: http://localhost:8000")
            print(f"📱 Open your browser and navigate to: http://localhost:{port}")
            print(f"⚡ Travel Planner Pro - Frontend Ready!")
            break
        except OSError:
            port += 1
    else:
        print("❌ Could not find available port 3000-3009")
        return
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Frontend server stopped")
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
