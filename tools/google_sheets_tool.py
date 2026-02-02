"""
Google Sheets Tool for Listing Management
Reads and manages Sam's property listings from Google Sheets
"""

from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
import os
import json
from datetime import datetime, date
from pathlib import Path

# Conditional imports for Google Sheets
try:
    import gspread
    from google.oauth2.service_account import Credentials
    GSPREAD_AVAILABLE = True
except ImportError:
    GSPREAD_AVAILABLE = False


class GoogleSheetsInput(BaseModel):
    """Input schema for Google Sheets operations"""
    action: Literal["read_all", "get_new", "get_by_status", "mark_posted", "get_listing"] = Field(
        description="Action to perform: read_all, get_new, get_by_status, mark_posted, get_listing"
    )
    listing_id: Optional[str] = Field(
        default=None,
        description="MLS number for specific listing operations"
    )
    status_filter: Optional[str] = Field(
        default=None,
        description="Status to filter by: active, pending, sold, coming_soon"
    )


class GoogleSheetsTool(BaseTool):
    """
    Tool for reading and managing property listings from Google Sheets.
    Sam adds listings to the sheet, agent reads them for content creation.
    """
    name: str = "Google Sheets Listing Manager"
    description: str = """Reads property listing data from Sam's Google Sheet.
    Can fetch all listings, filter by status (active, pending, sold, coming_soon),
    get new listings needing content, or mark listings as posted.
    Returns structured listing data for content creation."""
    args_schema: type[BaseModel] = GoogleSheetsInput

    def __init__(self):
        super().__init__()
        self.sheet_id = os.getenv("GOOGLE_SHEET_ID")
        self.credentials_path = os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json")
        self._client = None

        # Fallback to local JSON file if no Google Sheets configured
        self.local_file = Path("data/listings_input.json")

    @property
    def client(self):
        """Lazy initialization of Google Sheets client"""
        if self._client is None and GSPREAD_AVAILABLE and os.path.exists(self.credentials_path):
            try:
                scopes = [
                    "https://www.googleapis.com/auth/spreadsheets",
                    "https://www.googleapis.com/auth/drive.readonly"
                ]
                creds = Credentials.from_service_account_file(
                    self.credentials_path,
                    scopes=scopes
                )
                self._client = gspread.authorize(creds)
            except Exception as e:
                print(f"Google Sheets auth failed: {e}")
                self._client = None
        return self._client

    def _run(
        self,
        action: str,
        listing_id: Optional[str] = None,
        status_filter: Optional[str] = None
    ) -> str:
        """Execute the Google Sheets operation"""

        # Try Google Sheets first, fall back to local file
        if self.client and self.sheet_id:
            return self._execute_sheets_action(action, listing_id, status_filter)
        else:
            return self._execute_local_action(action, listing_id, status_filter)

    def _execute_sheets_action(
        self,
        action: str,
        listing_id: Optional[str],
        status_filter: Optional[str]
    ) -> str:
        """Execute action using Google Sheets"""
        try:
            sheet = self.client.open_by_key(self.sheet_id).sheet1
            records = sheet.get_all_records()

            if action == "read_all":
                return json.dumps(records, indent=2, default=str)

            elif action == "get_new":
                new_listings = [
                    r for r in records
                    if r.get("content_status", "").lower() in ["", "pending", "new", "needs_content"]
                ]
                return json.dumps(new_listings, indent=2, default=str)

            elif action == "get_by_status":
                if not status_filter:
                    return "Error: status_filter required for get_by_status action"
                filtered = [
                    r for r in records
                    if r.get("listing_status", "").lower() == status_filter.lower()
                ]
                return json.dumps(filtered, indent=2, default=str)

            elif action == "get_listing":
                if not listing_id:
                    return "Error: listing_id required for get_listing action"
                listing = next(
                    (r for r in records if r.get("mls_number") == listing_id),
                    None
                )
                if listing:
                    return json.dumps(listing, indent=2, default=str)
                return f"Listing {listing_id} not found"

            elif action == "mark_posted":
                if not listing_id:
                    return "Error: listing_id required for mark_posted action"
                return self._mark_as_posted_sheets(sheet, listing_id)

            else:
                return f"Unknown action: {action}"

        except Exception as e:
            return f"Google Sheets error: {str(e)}"

    def _execute_local_action(
        self,
        action: str,
        listing_id: Optional[str],
        status_filter: Optional[str]
    ) -> str:
        """Execute action using local JSON file"""
        if not self.local_file.exists():
            # Create sample file if it doesn't exist
            self._create_sample_listings_file()

        try:
            with open(self.local_file, "r") as f:
                data = json.load(f)
                records = data.get("listings", [])

            if action == "read_all":
                return json.dumps(records, indent=2, default=str)

            elif action == "get_new":
                new_listings = [
                    r for r in records
                    if r.get("content_status", "").lower() in ["", "pending", "new", "needs_content"]
                ]
                return json.dumps(new_listings, indent=2, default=str)

            elif action == "get_by_status":
                if not status_filter:
                    return "Error: status_filter required for get_by_status action"
                filtered = [
                    r for r in records
                    if r.get("listing_status", "").lower() == status_filter.lower()
                ]
                return json.dumps(filtered, indent=2, default=str)

            elif action == "get_listing":
                if not listing_id:
                    return "Error: listing_id required for get_listing action"
                listing = next(
                    (r for r in records if r.get("mls_number") == listing_id),
                    None
                )
                if listing:
                    return json.dumps(listing, indent=2, default=str)
                return f"Listing {listing_id} not found"

            elif action == "mark_posted":
                if not listing_id:
                    return "Error: listing_id required for mark_posted action"
                return self._mark_as_posted_local(listing_id)

            else:
                return f"Unknown action: {action}"

        except Exception as e:
            return f"Local file error: {str(e)}"

    def _mark_as_posted_sheets(self, sheet, listing_id: str) -> str:
        """Mark a listing as posted in Google Sheets"""
        try:
            cell = sheet.find(listing_id)
            if cell:
                # Find the content_status column (assuming it's column N = 14)
                # Adjust based on actual sheet structure
                content_status_col = 14
                sheet.update_cell(cell.row, content_status_col, "posted")
                sheet.update_cell(cell.row, content_status_col + 1, str(date.today()))
                return f"Listing {listing_id} marked as posted"
            return f"Listing {listing_id} not found in sheet"
        except Exception as e:
            return f"Error marking listing: {str(e)}"

    def _mark_as_posted_local(self, listing_id: str) -> str:
        """Mark a listing as posted in local JSON file"""
        try:
            with open(self.local_file, "r") as f:
                data = json.load(f)

            for listing in data.get("listings", []):
                if listing.get("mls_number") == listing_id:
                    listing["content_status"] = "posted"
                    listing["last_content_date"] = str(date.today())
                    break

            with open(self.local_file, "w") as f:
                json.dump(data, f, indent=2)

            return f"Listing {listing_id} marked as posted"

        except Exception as e:
            return f"Error marking listing: {str(e)}"

    def _create_sample_listings_file(self):
        """Create a sample listings JSON file for testing"""
        sample_data = {
            "listings": [
                {
                    "mls_number": "MLS123456",
                    "address": "123 Rosemary Way",
                    "city": "Rosemary Beach",
                    "price": 2450000,
                    "bedrooms": 4,
                    "bathrooms": 4.5,
                    "square_feet": 3200,
                    "property_type": "Single Family",
                    "listing_status": "active",
                    "description": "Stunning coastal retreat steps from the beach with Gulf views.",
                    "features": ["Gulf views", "Private pool", "Deeded beach access", "Gourmet kitchen"],
                    "photos": [],
                    "listing_date": "2026-01-15",
                    "content_status": "pending"
                },
                {
                    "mls_number": "MLS789012",
                    "address": "456 Alys Beach Drive",
                    "city": "Alys Beach",
                    "price": 3200000,
                    "bedrooms": 5,
                    "bathrooms": 5.5,
                    "square_feet": 4100,
                    "property_type": "Single Family",
                    "listing_status": "active",
                    "description": "Iconic Bermuda-style home in exclusive Alys Beach.",
                    "features": ["Caliza Pool access", "Rooftop terrace", "Smart home", "3-car garage"],
                    "photos": [],
                    "listing_date": "2026-01-20",
                    "content_status": "pending"
                },
                {
                    "mls_number": "MLS345678",
                    "address": "789 Inlet Beach Lane",
                    "city": "Inlet Beach",
                    "price": 1650000,
                    "bedrooms": 4,
                    "bathrooms": 3,
                    "square_feet": 2800,
                    "property_type": "Single Family",
                    "listing_status": "pending",
                    "description": "Beautiful home under contract! This won't last long.",
                    "features": ["Beach access", "Updated kitchen", "Large lot", "Rental history"],
                    "photos": [],
                    "listing_date": "2026-01-10",
                    "content_status": "pending"
                }
            ],
            "last_updated": str(datetime.now())
        }

        self.local_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.local_file, "w") as f:
            json.dump(sample_data, f, indent=2)


# Google Sheet Template Documentation
GOOGLE_SHEET_TEMPLATE = """
GOOGLE SHEET TEMPLATE FOR SAM NOTTE LISTINGS
=============================================

Create a Google Sheet with the following columns:

Column A: mls_number (unique identifier)
Column B: address (street address)
Column C: city (Rosemary Beach, Alys Beach, etc.)
Column D: price (numeric, no formatting)
Column E: bedrooms (number)
Column F: bathrooms (number, can be decimal like 4.5)
Column G: square_feet (number)
Column H: property_type (Single Family, Condo, Townhouse)
Column I: listing_status (active, pending, sold, coming_soon)
Column J: description (property description text)
Column K: features (comma-separated list)
Column L: photos (comma-separated URLs)
Column M: listing_date (YYYY-MM-DD format)
Column N: content_status (pending, posted - agent manages this)
Column O: last_content_date (agent fills this in)

SETUP INSTRUCTIONS:
1. Create Google Sheet with above columns
2. Enable Google Sheets API in Google Cloud Console
3. Create service account and download credentials JSON
4. Share the sheet with the service account email
5. Set GOOGLE_SHEET_ID and GOOGLE_CREDENTIALS_PATH in .env

SAMPLE ROW:
MLS123456 | 123 Main St | Rosemary Beach | 2450000 | 4 | 4.5 | 3200 | Single Family | active | Beautiful home... | Gulf views, Pool | url1,url2 | 2026-01-15 | pending |
"""
