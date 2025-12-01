#!/usr/bin/env python3
"""
iTwin Report Generator - CLI Entry Point

A command-line tool for generating professional reports from Bentley iTwin Platform data.

Usage:
    python generate_report.py --itwin-id <ID> --imodel-id <ID> [--output-dir ./] [--pdf]

Example:
    python generate_report.py \\
        --itwin-id "abc123-def456" \\
        --imodel-id "xyz789-uvw012" \\
        --pdf

For more information, see the README.md file.
"""

import argparse
import sys
import os
from pathlib import Path

# Add the current directory to the path for local imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from itwin_api import (
    ITwinAPIClient,
    get_report_data,
    AuthenticationError,
    ResourceNotFoundError,
    ITwinAPIError,
)
from report_generator import (
    generate_report,
    save_report,
    export_to_pdf,
    generate_and_save_report,
)


# =============================================================================
# CLI Configuration
# =============================================================================

PROGRAM_NAME = "iTwin Report Generator"
VERSION = "1.0.0"
DESCRIPTION = """
Generate professional reports from Bentley iTwin Platform iModels.

This tool connects to the iTwin Platform REST APIs to extract iModel
information and generates a formatted Markdown report. Optionally,
the report can also be exported to PDF.

Before running, ensure you have set up your authentication credentials
in a .env file or as environment variables:

    CLIENT_ID=your_client_id
    CLIENT_SECRET=your_client_secret
    SCOPES=itwin-platform imodels:read itwins:read
"""


# =============================================================================
# CLI Helper Functions
# =============================================================================

def print_banner():
    """Print the program banner."""
    print(f"\n{'=' * 60}")
    print(f"  {PROGRAM_NAME} v{VERSION}")
    print(f"{'=' * 60}\n")


def print_success(message: str):
    """Print a success message."""
    print(f"✅ {message}")


def print_error(message: str):
    """Print an error message."""
    print(f"❌ {message}", file=sys.stderr)


def print_info(message: str):
    """Print an info message."""
    print(f"ℹ️  {message}")


def print_step(step: int, total: int, message: str):
    """Print a progress step."""
    print(f"[{step}/{total}] {message}")


# =============================================================================
# Main CLI Function
# =============================================================================

def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="generate_report",
        description=DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    # Required arguments
    parser.add_argument(
        "--itwin-id",
        required=True,
        help="The iTwin ID (UUID) to generate report for",
    )
    parser.add_argument(
        "--imodel-id",
        required=True,
        help="The iModel ID (UUID) to analyze",
    )
    
    # Optional arguments
    parser.add_argument(
        "--output-dir",
        default=".",
        help="Directory to save the report (default: current directory)",
    )
    parser.add_argument(
        "--filename",
        default="report",
        help="Base filename for the report (default: report)",
    )
    parser.add_argument(
        "--pdf",
        action="store_true",
        help="Also export the report as PDF",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Also output raw data as JSON",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress progress output",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{PROGRAM_NAME} v{VERSION}",
    )
    
    args = parser.parse_args()
    
    # Print banner unless quiet mode
    if not args.quiet:
        print_banner()
    
    # Validate output directory
    output_dir = Path(args.output_dir)
    if not output_dir.exists():
        try:
            output_dir.mkdir(parents=True)
            if not args.quiet:
                print_info(f"Created output directory: {output_dir}")
        except OSError as e:
            print_error(f"Cannot create output directory: {e}")
            sys.exit(1)
    
    try:
        # Step 1: Authenticate
        if not args.quiet:
            print_step(1, 4, "Authenticating with iTwin Platform...")
        
        client = ITwinAPIClient()
        
        # Step 2: Fetch data
        if not args.quiet:
            print_step(2, 4, "Fetching iTwin and iModel data...")
        
        report_data = client.get_report_data(args.itwin_id, args.imodel_id)
        
        if not args.quiet:
            print_success(f"Retrieved data for iModel: {report_data.imodel.display_name}")
        
        # Step 3: Generate report
        if not args.quiet:
            print_step(3, 4, "Generating report...")
        
        result = generate_and_save_report(
            report_data=report_data,
            output_dir=str(output_dir),
            filename=args.filename,
            export_pdf=args.pdf,
        )
        
        # Step 4: Save JSON if requested
        if args.json:
            import json
            json_path = output_dir / f"{args.filename}.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(report_data.to_dict(), f, indent=2)
            result["json"] = str(json_path.absolute())
        
        if not args.quiet:
            print_step(4, 4, "Done!")
            print()
        
        # Print results
        if not args.quiet:
            print("📄 Generated Files:")
            print(f"   Markdown: {result['markdown']}")
            
            if "pdf" in result:
                print(f"   PDF:      {result['pdf']}")
            elif "pdf_error" in result:
                print_error(f"   PDF export failed: {result['pdf_error']}")
            
            if "json" in result:
                print(f"   JSON:     {result['json']}")
            
            print()
            print_success("Report generation complete!")
            print()
        else:
            # In quiet mode, just print the main output path
            print(result["markdown"])
        
        return 0
        
    except AuthenticationError as e:
        print_error(f"Authentication failed: {e}")
        print_info("Make sure CLIENT_ID and CLIENT_SECRET are set in your .env file")
        print_info("See README.md for setup instructions")
        sys.exit(2)
        
    except ResourceNotFoundError as e:
        print_error(f"Resource not found: {e}")
        print_info("Verify that the iTwin ID and iModel ID are correct")
        sys.exit(3)
        
    except ITwinAPIError as e:
        print_error(f"API error: {e}")
        sys.exit(4)
        
    except KeyboardInterrupt:
        print("\n")
        print_info("Operation cancelled by user")
        sys.exit(130)
        
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        if not args.quiet:
            import traceback
            traceback.print_exc()
        sys.exit(1)


# =============================================================================
# Web API Helper Functions (for future web app integration)
# =============================================================================

def generate_report_api(itwin_id: str, imodel_id: str, format: str = "markdown") -> dict:
    """
    API-friendly function for generating reports.
    
    This function is designed to be called from a web framework (Flask, FastAPI, etc.)
    
    Args:
        itwin_id: The iTwin ID.
        imodel_id: The iModel ID.
        format: Output format ("markdown", "json", or "html").
        
    Returns:
        Dictionary with report data and/or content.
        
    Example usage in FastAPI:
        @app.get("/api/report/{itwin_id}/{imodel_id}")
        async def get_report(itwin_id: str, imodel_id: str, format: str = "json"):
            return generate_report_api(itwin_id, imodel_id, format)
    """
    try:
        # Get report data
        report_data = get_report_data(itwin_id, imodel_id)
        
        if format == "json":
            return {
                "success": True,
                "data": report_data.to_dict(),
            }
        elif format == "markdown":
            content = generate_report(report_data)
            return {
                "success": True,
                "content": content,
                "content_type": "text/markdown",
            }
        elif format == "html":
            import markdown
            md_content = generate_report(report_data)
            html_content = markdown.markdown(md_content, extensions=["tables"])
            return {
                "success": True,
                "content": html_content,
                "content_type": "text/html",
            }
        else:
            return {
                "success": False,
                "error": f"Unknown format: {format}",
            }
            
    except AuthenticationError as e:
        return {"success": False, "error": f"Authentication failed: {e}"}
    except ResourceNotFoundError as e:
        return {"success": False, "error": f"Resource not found: {e}"}
    except ITwinAPIError as e:
        return {"success": False, "error": f"API error: {e}"}
    except Exception as e:
        return {"success": False, "error": f"Unexpected error: {e}"}


# =============================================================================
# Entry Point
# =============================================================================

if __name__ == "__main__":
    sys.exit(main())

