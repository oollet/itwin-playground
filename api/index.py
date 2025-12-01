"""
Vercel Serverless Function - API Index

Welcome endpoint for the iTwin Report API.
"""

import json
from http.server import BaseHTTPRequestHandler


class handler(BaseHTTPRequestHandler):
    """API welcome/health endpoint."""
    
    def do_GET(self):
        """Return API information."""
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        
        response = {
            "name": "iTwin Report Generator API",
            "version": "1.0.0",
            "status": "healthy",
            "endpoints": {
                "GET /api": "This welcome message",
                "GET /api/report": "Generate iModel report",
            },
            "usage": {
                "report": {
                    "url": "/api/report",
                    "method": "GET",
                    "params": {
                        "itwin_id": "(required) The iTwin ID",
                        "imodel_id": "(required) The iModel ID", 
                        "format": "(optional) json | markdown | html (default: json)"
                    },
                    "example": "/api/report?itwin_id=abc123&imodel_id=xyz789&format=json"
                }
            },
            "documentation": "https://github.com/oollet/itwin-playground"
        }
        
        self.wfile.write(json.dumps(response, indent=2).encode())
    
    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()

