"""
Vercel Serverless Function - iTwin Report API

This function exposes the iTwin Report Generator as a REST API endpoint.

Endpoints:
    GET /api/report?itwin_id=...&imodel_id=...&format=json|markdown|html
"""

import os
import json
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, asdict
import requests


# =============================================================================
# Configuration
# =============================================================================

BENTLEY_TOKEN_URL = "https://ims.bentley.com/connect/token"
BENTLEY_API_BASE_URL = "https://api.bentley.com"
DEFAULT_SCOPES = "itwin-platform imodels:read itwins:read"


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class ITwinInfo:
    id: str
    display_name: str
    number: Optional[str] = None
    type: Optional[str] = None
    sub_class: Optional[str] = None
    status: Optional[str] = None


@dataclass
class IModelInfo:
    id: str
    display_name: str
    description: Optional[str] = None
    state: Optional[str] = None
    created_date: Optional[str] = None
    itwin_id: str = ""


@dataclass
class CategoryInfo:
    name: str
    element_count: int


# =============================================================================
# API Client (Simplified for Serverless)
# =============================================================================

def get_access_token() -> str:
    """Get OAuth access token from Bentley IMS."""
    client_id = os.environ.get("CLIENT_ID")
    client_secret = os.environ.get("CLIENT_SECRET")
    scopes = os.environ.get("SCOPES", DEFAULT_SCOPES)
    
    if not client_id or not client_secret:
        raise ValueError("CLIENT_ID and CLIENT_SECRET environment variables are required")
    
    response = requests.post(
        BENTLEY_TOKEN_URL,
        data={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
            "scope": scopes,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    response.raise_for_status()
    return response.json()["access_token"]


def make_api_request(endpoint: str, token: str) -> dict:
    """Make authenticated request to iTwin Platform API."""
    response = requests.get(
        f"{BENTLEY_API_BASE_URL}{endpoint}",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.bentley.itwin-platform.v1+json",
        },
    )
    response.raise_for_status()
    return response.json()


def get_itwin(itwin_id: str, token: str) -> ITwinInfo:
    """Fetch iTwin details."""
    data = make_api_request(f"/itwins/{itwin_id}", token)
    itwin = data.get("iTwin", {})
    return ITwinInfo(
        id=itwin.get("id", itwin_id),
        display_name=itwin.get("displayName", "Unknown"),
        number=itwin.get("number"),
        type=itwin.get("type"),
        sub_class=itwin.get("subClass"),
        status=itwin.get("status"),
    )


def get_imodel(imodel_id: str, token: str) -> IModelInfo:
    """Fetch iModel details."""
    data = make_api_request(f"/imodels/{imodel_id}", token)
    imodel = data.get("iModel", {})
    return IModelInfo(
        id=imodel.get("id", imodel_id),
        display_name=imodel.get("displayName", "Unknown"),
        description=imodel.get("description"),
        state=imodel.get("state"),
        created_date=imodel.get("createdDateTime"),
        itwin_id=imodel.get("iTwinId", ""),
    )


def get_report_data(itwin_id: str, imodel_id: str) -> dict:
    """Gather all report data."""
    token = get_access_token()
    itwin = get_itwin(itwin_id, token)
    imodel = get_imodel(imodel_id, token)
    
    # Categories placeholder (would need Insights API for real data)
    categories = [
        CategoryInfo(name="Structural Elements", element_count=0),
        CategoryInfo(name="Architectural Elements", element_count=0),
        CategoryInfo(name="MEP Elements", element_count=0),
    ]
    
    return {
        "itwin": asdict(itwin),
        "imodel": asdict(imodel),
        "categories": [asdict(c) for c in categories],
        "total_elements": sum(c.element_count for c in categories),
        "generated_at": datetime.now().isoformat(),
    }


# =============================================================================
# Report Generation
# =============================================================================

def format_date(iso_date: Optional[str]) -> str:
    """Format ISO date for display."""
    if not iso_date:
        return "N/A"
    try:
        dt = datetime.fromisoformat(iso_date.replace("Z", "+00:00"))
        return dt.strftime("%B %d, %Y at %H:%M UTC")
    except (ValueError, AttributeError):
        return iso_date


def generate_markdown_report(data: dict) -> str:
    """Generate Markdown report from data."""
    itwin = data["itwin"]
    imodel = data["imodel"]
    categories = data["categories"]
    
    report = f"""# iModel Analysis Report

> **Professional Infrastructure Digital Twin Report**

---

## 📋 Report Metadata

| Property | Value |
|----------|-------|
| **Report Generated** | {format_date(data["generated_at"])} |
| **iTwin ID** | `{itwin["id"]}` |
| **iModel ID** | `{imodel["id"]}` |

---

## 🏗️ iTwin Information

| Property | Value |
|----------|-------|
| **Name** | {itwin["display_name"]} |
| **ID** | `{itwin["id"]}` |
| **Number** | {itwin.get("number") or "N/A"} |
| **Type** | {itwin.get("type") or "Unknown"} |
| **Sub-Class** | {itwin.get("sub_class") or "N/A"} |
| **Status** | {itwin.get("status") or "Unknown"} |

---

## 📐 iModel Details

| Property | Value |
|----------|-------|
| **Name** | {imodel["display_name"]} |
| **ID** | `{imodel["id"]}` |
| **Description** | {imodel.get("description") or "No description"} |
| **State** | {imodel.get("state") or "Unknown"} |
| **Created** | {format_date(imodel.get("created_date"))} |

---

## 📊 Element Categories

| Category | Element Count |
|----------|---------------|
"""
    
    for cat in categories:
        report += f"| {cat['name']} | {cat['element_count']:,} |\n"
    
    report += f"""
---

## 📈 Summary

- **Total Categories**: {len(categories)}
- **Total Elements**: {data["total_elements"]:,}

---

*Generated by iTwin Report Generator*
"""
    
    return report


def generate_html_report(data: dict) -> str:
    """Generate HTML report from data."""
    markdown = generate_markdown_report(data)
    
    # Simple markdown to HTML conversion
    html = markdown
    html = html.replace("# iModel", "<h1>iModel")
    html = html.replace("\n## ", "</h1>\n<h2>")
    html = html.replace("\n---\n", "</h2>\n<hr>\n")
    
    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>iModel Report</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            max-width: 900px;
            margin: 0 auto;
            padding: 40px;
            background: #f5f5f5;
        }}
        .container {{
            background: white;
            padding: 40px;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }}
        h1 {{ color: #0066b8; border-bottom: 3px solid #0066b8; padding-bottom: 10px; }}
        h2 {{ color: #005a9e; margin-top: 30px; }}
        table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 12px; text-align: left; }}
        th {{ background: #0066b8; color: white; }}
        tr:nth-child(even) {{ background: #f9f9f9; }}
        code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; }}
        blockquote {{ border-left: 4px solid #0066b8; margin: 20px 0; padding: 10px 20px; background: #f8f9fa; }}
    </style>
</head>
<body>
    <div class="container">
        <pre style="white-space: pre-wrap; font-family: inherit;">{markdown}</pre>
    </div>
</body>
</html>"""


# =============================================================================
# Vercel Handler
# =============================================================================

class handler(BaseHTTPRequestHandler):
    """Vercel serverless function handler."""
    
    def do_GET(self):
        """Handle GET requests."""
        try:
            # Parse query parameters
            parsed = urlparse(self.path)
            params = parse_qs(parsed.query)
            
            itwin_id = params.get("itwin_id", [None])[0]
            imodel_id = params.get("imodel_id", [None])[0]
            format_type = params.get("format", ["json"])[0]
            
            # Validate required parameters
            if not itwin_id or not imodel_id:
                self.send_error_response(400, {
                    "error": "Missing required parameters",
                    "message": "Both itwin_id and imodel_id are required",
                    "usage": "/api/report?itwin_id=<ID>&imodel_id=<ID>&format=json|markdown|html"
                })
                return
            
            # Get report data
            data = get_report_data(itwin_id, imodel_id)
            
            # Return in requested format
            if format_type == "json":
                self.send_json_response(200, {
                    "success": True,
                    "data": data
                })
            elif format_type == "markdown":
                content = generate_markdown_report(data)
                self.send_text_response(200, content, "text/markdown")
            elif format_type == "html":
                content = generate_html_report(data)
                self.send_text_response(200, content, "text/html")
            else:
                self.send_error_response(400, {
                    "error": "Invalid format",
                    "message": f"Unknown format: {format_type}",
                    "valid_formats": ["json", "markdown", "html"]
                })
                
        except ValueError as e:
            self.send_error_response(401, {
                "error": "Authentication error",
                "message": str(e)
            })
        except requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response else 500
            self.send_error_response(status, {
                "error": "API error",
                "message": str(e)
            })
        except Exception as e:
            self.send_error_response(500, {
                "error": "Internal server error",
                "message": str(e)
            })
    
    def send_json_response(self, status: int, data: dict):
        """Send JSON response."""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode())
    
    def send_text_response(self, status: int, content: str, content_type: str):
        """Send text response."""
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(content.encode())
    
    def send_error_response(self, status: int, data: dict):
        """Send error response."""
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, indent=2).encode())
    
    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

