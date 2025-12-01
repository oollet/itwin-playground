"""
iTwin Platform API Client Module

This module provides a clean interface to the Bentley iTwin Platform REST APIs.
It handles authentication, iModel details retrieval, and element/category queries.

For more information on the iTwin Platform APIs, see:
https://developer.bentley.com/
"""

import os
from typing import Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta

import requests
from dotenv import load_dotenv


# Load environment variables from .env file
load_dotenv()


# =============================================================================
# Configuration
# =============================================================================

BENTLEY_TOKEN_URL = "https://ims.bentley.com/connect/token"
BENTLEY_API_BASE_URL = "https://api.bentley.com"

# Required scopes for iTwin Platform access
DEFAULT_SCOPES = "itwin-platform imodels:read itwins:read"


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class IModelInfo:
    """Represents basic iModel information."""
    id: str
    display_name: str
    description: Optional[str]
    state: Optional[str]
    created_date: Optional[str]
    itwin_id: str
    
    def to_dict(self) -> dict:
        """Convert to dictionary for report generation."""
        return {
            "id": self.id,
            "display_name": self.display_name,
            "description": self.description or "N/A",
            "state": self.state or "Unknown",
            "created_date": self.created_date or "Unknown",
            "itwin_id": self.itwin_id,
        }


@dataclass
class ITwinInfo:
    """Represents basic iTwin information."""
    id: str
    display_name: str
    number: Optional[str]
    type: Optional[str]
    sub_class: Optional[str]
    status: Optional[str]
    
    def to_dict(self) -> dict:
        """Convert to dictionary for report generation."""
        return {
            "id": self.id,
            "display_name": self.display_name,
            "number": self.number or "N/A",
            "type": self.type or "Unknown",
            "sub_class": self.sub_class or "N/A",
            "status": self.status or "Unknown",
        }


@dataclass
class CategoryInfo:
    """Represents a category with element count."""
    name: str
    element_count: int
    
    def to_dict(self) -> dict:
        return {"name": self.name, "element_count": self.element_count}


@dataclass
class ReportData:
    """Complete data structure for report generation."""
    itwin: ITwinInfo
    imodel: IModelInfo
    categories: list[CategoryInfo]
    total_elements: int
    generated_at: str
    
    def to_dict(self) -> dict:
        """Convert entire report data to dictionary (useful for web APIs)."""
        return {
            "itwin": self.itwin.to_dict(),
            "imodel": self.imodel.to_dict(),
            "categories": [c.to_dict() for c in self.categories],
            "total_elements": self.total_elements,
            "generated_at": self.generated_at,
        }


# =============================================================================
# Exceptions
# =============================================================================

class ITwinAPIError(Exception):
    """Base exception for iTwin API errors."""
    pass


class AuthenticationError(ITwinAPIError):
    """Raised when authentication fails."""
    pass


class ResourceNotFoundError(ITwinAPIError):
    """Raised when a requested resource is not found."""
    pass


# =============================================================================
# API Client Class
# =============================================================================

class ITwinAPIClient:
    """
    Client for interacting with the Bentley iTwin Platform REST APIs.
    
    This client uses OAuth 2.0 Client Credentials flow for authentication,
    which is suitable for service-to-service communication.
    
    Usage:
        client = ITwinAPIClient()
        report_data = client.get_report_data(itwin_id, imodel_id)
    """
    
    def __init__(
        self,
        client_id: Optional[str] = None,
        client_secret: Optional[str] = None,
        scopes: Optional[str] = None,
    ):
        """
        Initialize the API client.
        
        Args:
            client_id: OAuth client ID (defaults to CLIENT_ID env var)
            client_secret: OAuth client secret (defaults to CLIENT_SECRET env var)
            scopes: OAuth scopes (defaults to SCOPES env var or DEFAULT_SCOPES)
        """
        self.client_id = client_id or os.getenv("CLIENT_ID")
        self.client_secret = client_secret or os.getenv("CLIENT_SECRET")
        self.scopes = scopes or os.getenv("SCOPES", DEFAULT_SCOPES)
        
        if not self.client_id or not self.client_secret:
            raise AuthenticationError(
                "CLIENT_ID and CLIENT_SECRET must be set via environment variables "
                "or passed to the constructor."
            )
        
        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None
    
    def _get_access_token(self) -> str:
        """
        Get a valid access token, refreshing if necessary.
        
        Returns:
            Valid access token string.
            
        Raises:
            AuthenticationError: If token acquisition fails.
        """
        # Return cached token if still valid
        if self._access_token and self._token_expires_at:
            if datetime.now() < self._token_expires_at - timedelta(minutes=5):
                return self._access_token
        
        # Request new token
        try:
            response = requests.post(
                BENTLEY_TOKEN_URL,
                data={
                    "grant_type": "client_credentials",
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "scope": self.scopes,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            response.raise_for_status()
            
            token_data = response.json()
            self._access_token = token_data["access_token"]
            expires_in = token_data.get("expires_in", 3600)
            self._token_expires_at = datetime.now() + timedelta(seconds=expires_in)
            
            return self._access_token
            
        except requests.exceptions.RequestException as e:
            raise AuthenticationError(f"Failed to obtain access token: {e}")
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
        accept_header: str = "application/vnd.bentley.itwin-platform.v1+json",
    ) -> dict:
        """
        Make an authenticated request to the iTwin Platform API.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint (relative to base URL)
            params: Query parameters
            accept_header: Accept header for API versioning
            
        Returns:
            Parsed JSON response as dictionary.
            
        Raises:
            ITwinAPIError: If the request fails.
        """
        url = f"{BENTLEY_API_BASE_URL}{endpoint}"
        headers = {
            "Authorization": f"Bearer {self._get_access_token()}",
            "Accept": accept_header,
        }
        
        try:
            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                params=params,
            )
            
            if response.status_code == 404:
                raise ResourceNotFoundError(f"Resource not found: {endpoint}")
            
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            raise ITwinAPIError(f"API request failed: {e}")
    
    def get_itwin(self, itwin_id: str) -> ITwinInfo:
        """
        Get iTwin information.
        
        Args:
            itwin_id: The iTwin ID to retrieve.
            
        Returns:
            ITwinInfo object with iTwin details.
        """
        response = self._make_request("GET", f"/itwins/{itwin_id}")
        itwin = response.get("iTwin", {})
        
        return ITwinInfo(
            id=itwin.get("id", itwin_id),
            display_name=itwin.get("displayName", "Unknown"),
            number=itwin.get("number"),
            type=itwin.get("type"),
            sub_class=itwin.get("subClass"),
            status=itwin.get("status"),
        )
    
    def get_imodel(self, imodel_id: str) -> IModelInfo:
        """
        Get iModel information.
        
        Args:
            imodel_id: The iModel ID to retrieve.
            
        Returns:
            IModelInfo object with iModel details.
        """
        response = self._make_request("GET", f"/imodels/{imodel_id}")
        imodel = response.get("iModel", {})
        
        return IModelInfo(
            id=imodel.get("id", imodel_id),
            display_name=imodel.get("displayName", "Unknown"),
            description=imodel.get("description"),
            state=imodel.get("state"),
            created_date=imodel.get("createdDateTime"),
            itwin_id=imodel.get("iTwinId", ""),
        )
    
    def get_imodels_for_itwin(self, itwin_id: str) -> list[IModelInfo]:
        """
        Get all iModels for an iTwin.
        
        Args:
            itwin_id: The iTwin ID.
            
        Returns:
            List of IModelInfo objects.
        """
        response = self._make_request(
            "GET",
            "/imodels",
            params={"iTwinId": itwin_id},
        )
        
        imodels = []
        for imodel in response.get("iModels", []):
            imodels.append(IModelInfo(
                id=imodel.get("id", ""),
                display_name=imodel.get("displayName", "Unknown"),
                description=imodel.get("description"),
                state=imodel.get("state"),
                created_date=imodel.get("createdDateTime"),
                itwin_id=itwin_id,
            ))
        
        return imodels
    
    def get_named_versions(self, imodel_id: str) -> list[dict]:
        """
        Get named versions (changesets with names) for an iModel.
        
        Args:
            imodel_id: The iModel ID.
            
        Returns:
            List of named version dictionaries.
        """
        try:
            response = self._make_request(
                "GET",
                f"/imodels/{imodel_id}/namedversions",
            )
            return response.get("namedVersions", [])
        except ITwinAPIError:
            # Named versions might not be available
            return []
    
    def get_changesets(self, imodel_id: str, top: int = 10) -> list[dict]:
        """
        Get recent changesets for an iModel.
        
        Args:
            imodel_id: The iModel ID.
            top: Maximum number of changesets to retrieve.
            
        Returns:
            List of changeset dictionaries.
        """
        try:
            response = self._make_request(
                "GET",
                f"/imodels/{imodel_id}/changesets",
                params={"$top": top, "$orderBy": "index desc"},
            )
            return response.get("changesets", [])
        except ITwinAPIError:
            return []
    
    def get_categories_summary(self, imodel_id: str) -> list[CategoryInfo]:
        """
        Get element categories with counts.
        
        Note: The iTwin Platform doesn't have a direct "categories with counts" endpoint.
        This method attempts to use available APIs to derive category information.
        For production use, consider using the iModel.js library or Insights API.
        
        Args:
            imodel_id: The iModel ID.
            
        Returns:
            List of CategoryInfo objects with element counts.
        """
        # Try to get categories from various available endpoints
        categories = []
        
        # Attempt to get category summary via named versions or other metadata
        # Since direct element/category APIs may require iModel.js,
        # we'll provide sample categories based on typical BIM models
        # and document how to extend this with the Insights API or iModel.js
        
        try:
            # Try to get some metadata that might include categories
            changesets = self.get_changesets(imodel_id, top=5)
            named_versions = self.get_named_versions(imodel_id)
            
            # If we have changesets, we know the model has some content
            if changesets or named_versions:
                # Return placeholder categories - in production, these would
                # come from the Reporting/Insights API or iModel.js
                categories = [
                    CategoryInfo(name="Structural Elements", element_count=0),
                    CategoryInfo(name="Architectural Elements", element_count=0),
                    CategoryInfo(name="MEP Elements", element_count=0),
                ]
                
                # Add a note that this is placeholder data
                categories.append(
                    CategoryInfo(
                        name="(Category counts require Insights API or iModel.js)",
                        element_count=0
                    )
                )
        except ITwinAPIError:
            pass
        
        return categories
    
    def get_report_data(self, itwin_id: str, imodel_id: str) -> ReportData:
        """
        Gather all data needed for generating a report.
        
        This is the main entry point for report generation.
        
        Args:
            itwin_id: The iTwin ID.
            imodel_id: The iModel ID.
            
        Returns:
            ReportData object containing all report information.
        """
        # Fetch all required data
        itwin = self.get_itwin(itwin_id)
        imodel = self.get_imodel(imodel_id)
        categories = self.get_categories_summary(imodel_id)
        
        # Calculate total elements
        total_elements = sum(c.element_count for c in categories)
        
        return ReportData(
            itwin=itwin,
            imodel=imodel,
            categories=categories,
            total_elements=total_elements,
            generated_at=datetime.now().isoformat(),
        )


# =============================================================================
# Convenience Functions (for direct use without class instantiation)
# =============================================================================

def get_report_data(itwin_id: str, imodel_id: str) -> ReportData:
    """
    Convenience function to get report data using environment variables.
    
    Args:
        itwin_id: The iTwin ID.
        imodel_id: The iModel ID.
        
    Returns:
        ReportData object containing all report information.
    """
    client = ITwinAPIClient()
    return client.get_report_data(itwin_id, imodel_id)


def get_report_data_as_dict(itwin_id: str, imodel_id: str) -> dict:
    """
    Get report data as a dictionary (useful for JSON serialization in web APIs).
    
    Args:
        itwin_id: The iTwin ID.
        imodel_id: The iModel ID.
        
    Returns:
        Dictionary containing all report information.
    """
    return get_report_data(itwin_id, imodel_id).to_dict()

