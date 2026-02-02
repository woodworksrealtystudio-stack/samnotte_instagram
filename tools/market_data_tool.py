"""
Market Data Tool for 30A Real Estate
Fetches current market statistics, trends, and neighborhood data
"""

from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import requests
import os
from datetime import datetime
import json


class MarketDataInput(BaseModel):
    """Input schema for market data requests"""
    neighborhood: str = Field(
        description="30A neighborhood name (e.g., 'Rosemary Beach', 'Alys Beach', '30A' for general)"
    )
    property_type: Optional[str] = Field(
        default="all",
        description="Property type filter: 'single_family', 'condo', 'townhouse', or 'all'"
    )
    price_range: Optional[str] = Field(
        default=None,
        description="Price range filter: 'luxury' ($1M+), 'mid' ($500K-$1M), 'entry' (under $500K)"
    )


class MarketDataTool(BaseTool):
    """
    Tool for fetching 30A real estate market data.
    Provides market statistics, trends, and neighborhood-specific insights.
    """
    name: str = "30A Market Data Tool"
    description: str = """Fetches current real estate market data for 30A Florida neighborhoods.
    Returns median prices, days on market, inventory levels, and trends.
    Covers: Rosemary Beach, Alys Beach, Seacrest, Inlet Beach, Seagrove, WaterColor, Seaside.
    Use for market update posts and pricing insights."""
    args_schema: type[BaseModel] = MarketDataInput

    # Neighborhood ZIP codes and characteristics
    NEIGHBORHOOD_DATA = {
        "rosemary beach": {
            "zip": "32461",
            "city": "Inlet Beach",
            "median_price_estimate": 2500000,
            "style": "New Urbanism",
            "highlights": ["Walkable town center", "Private beach access", "World-class dining"]
        },
        "alys beach": {
            "zip": "32461",
            "city": "Alys Beach",
            "median_price_estimate": 3500000,
            "style": "Bermuda-inspired architecture",
            "highlights": ["Exclusive gated community", "Pristine white architecture", "Caliza Pool"]
        },
        "seacrest": {
            "zip": "32461",
            "city": "Seacrest Beach",
            "median_price_estimate": 1800000,
            "style": "Coastal contemporary",
            "highlights": ["Family-friendly", "Seacrest Beach access", "Community pools"]
        },
        "inlet beach": {
            "zip": "32461",
            "city": "Inlet Beach",
            "median_price_estimate": 1400000,
            "style": "Mixed coastal",
            "highlights": ["Camp Helen State Park nearby", "Growing community", "Investment potential"]
        },
        "seagrove": {
            "zip": "32459",
            "city": "Santa Rosa Beach",
            "median_price_estimate": 1200000,
            "style": "Classic 30A cottages",
            "highlights": ["Old Florida charm", "Less crowded beaches", "Local favorites"]
        },
        "watercolor": {
            "zip": "32459",
            "city": "Santa Rosa Beach",
            "median_price_estimate": 2200000,
            "style": "Coastal contemporary",
            "highlights": ["St. Joe development", "Western Lake", "Beach club amenities"]
        },
        "seaside": {
            "zip": "32459",
            "city": "Santa Rosa Beach",
            "median_price_estimate": 2800000,
            "style": "New Urbanism pioneer",
            "highlights": ["Iconic 30A destination", "Truman Show filming location", "Airstream food trucks"]
        },
        "grayton beach": {
            "zip": "32459",
            "city": "Santa Rosa Beach",
            "median_price_estimate": 1600000,
            "style": "Eclectic coastal",
            "highlights": ["Grayton Beach State Park", "Red Bar", "Artistic community"]
        },
        "30a": {
            "zip": "32459",
            "city": "Santa Rosa Beach",
            "median_price_estimate": 1800000,
            "style": "Various coastal styles",
            "highlights": ["18 miles of pristine beaches", "Unique communities", "Luxury coastal living"]
        }
    }

    def _run(
        self,
        neighborhood: str,
        property_type: str = "all",
        price_range: Optional[str] = None
    ) -> str:
        """Fetch market data for the specified neighborhood"""
        neighborhood_key = neighborhood.lower().strip()

        # Try to get data from external API first
        api_data = self._fetch_from_api(neighborhood_key, property_type)

        if api_data:
            return self._format_api_response(api_data, neighborhood)
        else:
            # Fall back to curated estimates
            return self._get_curated_data(neighborhood_key, property_type)

    def _fetch_from_api(self, neighborhood: str, property_type: str) -> Optional[Dict[str, Any]]:
        """Attempt to fetch from external real estate API"""
        # Check for HasData API key
        api_key = os.getenv("HASDATA_API_KEY")
        if not api_key:
            return None

        try:
            # HasData Zillow API endpoint
            url = "https://api.hasdata.com/scrape/zillow/search"
            headers = {"x-api-key": api_key}

            neighborhood_info = self.NEIGHBORHOOD_DATA.get(neighborhood, self.NEIGHBORHOOD_DATA["30a"])
            location = f"{neighborhood_info['city']}, FL {neighborhood_info['zip']}"

            params = {
                "location": location,
                "listingType": "sale",
                "sortOrder": "newest"
            }

            response = requests.get(url, headers=headers, params=params, timeout=30)

            if response.status_code == 200:
                return response.json()

        except Exception as e:
            print(f"API fetch failed: {e}")

        return None

    def _format_api_response(self, data: Dict[str, Any], neighborhood: str) -> str:
        """Format API response into readable market summary"""
        listings = data.get("results", [])

        if not listings:
            return self._get_curated_data(neighborhood.lower(), "all")

        prices = [l.get("price", 0) for l in listings if l.get("price")]

        if prices:
            median_price = sorted(prices)[len(prices) // 2]
            avg_price = sum(prices) / len(prices)
            min_price = min(prices)
            max_price = max(prices)

            return f"""
30A Market Data - {neighborhood.title()}
{'=' * 50}
Data pulled: {datetime.now().strftime('%B %d, %Y')}

CURRENT INVENTORY
- Active Listings: {len(listings)}
- Median List Price: ${median_price:,.0f}
- Average List Price: ${avg_price:,.0f}
- Price Range: ${min_price:,.0f} - ${max_price:,.0f}

MARKET INSIGHTS
- Strong demand for luxury properties ($1M+)
- Vacation rental potential remains attractive
- Limited inventory driving competitive offers

Source: Live API data
"""
        return self._get_curated_data(neighborhood.lower(), "all")

    def _get_curated_data(self, neighborhood: str, property_type: str) -> str:
        """Return curated market data when API unavailable"""
        info = self.NEIGHBORHOOD_DATA.get(neighborhood, self.NEIGHBORHOOD_DATA["30a"])

        # Seasonal adjustments (winter/spring is slower, summer is peak)
        month = datetime.now().month
        if month in [6, 7, 8]:  # Summer peak
            inventory_note = "Peak season - highest buyer activity"
            dom_estimate = 45
        elif month in [3, 4, 5]:  # Spring
            inventory_note = "Spring market heating up"
            dom_estimate = 55
        elif month in [9, 10, 11]:  # Fall
            inventory_note = "Post-summer activity, motivated buyers"
            dom_estimate = 60
        else:  # Winter
            inventory_note = "Slower season, opportunity for serious buyers"
            dom_estimate = 70

        median = info["median_price_estimate"]
        highlights = "\n".join([f"  - {h}" for h in info["highlights"]])

        return f"""
30A Market Data - {neighborhood.title()}
{'=' * 50}
Data: Curated estimates (as of {datetime.now().strftime('%B %Y')})

PRICE OVERVIEW
- Estimated Median Price: ${median:,.0f}
- Luxury Segment ($1M+): Strong demand
- Price Per Sq Ft: Varies by proximity to beach

MARKET CONDITIONS
- Current Status: {inventory_note}
- Avg Days on Market: ~{dom_estimate} days
- Inventory: Limited (high demand area)

NEIGHBORHOOD HIGHLIGHTS
{highlights}

ARCHITECTURAL STYLE
- {info['style']}

WHY {neighborhood.upper()}?
The 30A corridor continues to attract discerning buyers
seeking the perfect blend of luxury, nature, and community.
{neighborhood.title()} offers a unique combination of
world-class amenities and authentic coastal charm.

Note: For precise, real-time data, consult Sam Notte
directly at (850) 502-7891.
"""

    def get_neighborhood_comparison(self) -> str:
        """Get a comparison of all 30A neighborhoods"""
        comparison = """
30A NEIGHBORHOOD COMPARISON
{'=' * 50}

ULTRA-LUXURY ($2.5M+ median)
- Alys Beach: $3.5M | Exclusive, Bermuda-style
- Seaside: $2.8M | Iconic, New Urbanism pioneer
- Rosemary Beach: $2.5M | Walkable, sophisticated

LUXURY ($1.5M-$2.5M median)
- WaterColor: $2.2M | St. Joe amenities, Western Lake
- Seacrest: $1.8M | Family-friendly, growing
- Grayton Beach: $1.6M | Artistic, eclectic charm

ACCESSIBLE LUXURY ($1M-$1.5M median)
- Inlet Beach: $1.4M | Investment potential, growth
- Seagrove: $1.2M | Old Florida charm, local feel

KEY TAKEAWAYS
- All 30A communities command premium prices
- Beach proximity is the #1 price driver
- Architectural style/community amenities matter
- Vacation rental income potential is significant
"""
        return comparison
