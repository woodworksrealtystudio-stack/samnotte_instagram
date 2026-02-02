"""
Data models for Sam Notte Instagram Agent
Pydantic models for state management, posts, listings, and calendars
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, date
from enum import Enum
from uuid import uuid4


class PostType(str, Enum):
    """14 post types for content rotation"""
    JUST_LISTED = "just_listed"
    UNDER_CONTRACT = "under_contract"
    SOLD = "sold"
    PRICE_IMPROVEMENT = "price_improvement"
    OPEN_HOUSE = "open_house"
    MARKET_UPDATE = "market_update"
    NEIGHBORHOOD_SPOTLIGHT = "neighborhood_spotlight"
    COMING_SOON = "coming_soon"
    BUYER_SELLER_TIPS = "buyer_seller_tips"
    LIFESTYLE = "lifestyle"
    PERSONAL = "personal"
    TESTIMONIAL = "testimonial"
    THROWBACK = "throwback"
    SEASONAL = "seasonal"


class PostStatus(str, Enum):
    """Post lifecycle status"""
    DRAFT = "draft"
    READY = "ready"
    SCHEDULED = "scheduled"
    POSTED = "posted"
    FAILED = "failed"


class ContentFormat(str, Enum):
    """Instagram content formats"""
    SINGLE_IMAGE = "single_image"
    CAROUSEL = "carousel"
    REEL = "reel"
    STORY = "story"


class MarketData(BaseModel):
    """30A real estate market statistics"""
    date_pulled: datetime = Field(default_factory=datetime.now)
    median_price: Optional[float] = None
    avg_days_on_market: Optional[int] = None
    active_listings: Optional[int] = None
    sold_last_30_days: Optional[int] = None
    price_per_sqft: Optional[float] = None
    neighborhood: str = ""
    year_over_year_change: Optional[float] = None
    source: str = ""
    raw_data: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Listing(BaseModel):
    """Real estate listing data from Google Sheet"""
    mls_number: Optional[str] = None
    address: str
    city: str  # Rosemary Beach, Alys Beach, Seacrest, Inlet Beach, etc.
    price: float
    bedrooms: int
    bathrooms: float
    square_feet: int
    lot_size: Optional[str] = None
    year_built: Optional[int] = None
    property_type: str = "Single Family"  # Single Family, Condo, Townhouse
    description: str = ""
    features: List[str] = Field(default_factory=list)
    photos: List[str] = Field(default_factory=list)  # URLs to property photos
    listing_status: str = "active"  # active, pending, sold, coming_soon
    listing_date: Optional[date] = None
    sold_price: Optional[float] = None
    sold_date: Optional[date] = None
    days_on_market: Optional[int] = None
    content_status: str = "pending"  # pending, posted
    last_content_date: Optional[date] = None

    @property
    def formatted_price(self) -> str:
        """Format price as $X,XXX,XXX"""
        return f"${self.price:,.0f}"

    @property
    def beds_baths_sqft(self) -> str:
        """Format as 4 Beds | 3.5 Baths | 2,500 SF"""
        baths = int(self.bathrooms) if self.bathrooms == int(self.bathrooms) else self.bathrooms
        return f"{self.bedrooms} Beds | {baths} Baths | {self.square_feet:,} SF"

    class Config:
        json_encoders = {
            date: lambda v: v.isoformat() if v else None
        }


class PostPackage(BaseModel):
    """Complete post ready for publishing to Instagram"""
    id: str = Field(default_factory=lambda: f"post_{datetime.now().strftime('%Y%m%d')}_{str(uuid4())[:8]}")
    post_type: PostType
    content_format: ContentFormat
    caption: str
    hashtags: List[str] = Field(default_factory=list)
    hashtag_string: str = ""  # Ready to copy/paste
    call_to_action: str = ""
    location_tag: str = ""
    image_urls: List[str] = Field(default_factory=list)
    image_prompts: List[str] = Field(default_factory=list)  # For AI-generated images
    reel_script: Optional[str] = None  # For voice mode reels
    scheduled_time: Optional[datetime] = None
    status: PostStatus = PostStatus.DRAFT
    listing: Optional[Listing] = None
    created_at: datetime = Field(default_factory=datetime.now)
    posted_at: Optional[datetime] = None
    instagram_post_id: Optional[str] = None

    def model_post_init(self, __context):
        """Generate hashtag string after initialization"""
        if self.hashtags and not self.hashtag_string:
            self.hashtag_string = " ".join(self.hashtags)

    @property
    def full_caption(self) -> str:
        """Caption with hashtags appended"""
        return f"{self.caption}\n\n{self.hashtag_string}"

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }


class CalendarDay(BaseModel):
    """Single day in the content calendar"""
    day_name: str  # Monday, Tuesday, etc.
    date: date
    post_type: PostType
    theme: str
    source: str = "new_content"  # new_content, evergreen, listing_queue
    listing_id: Optional[str] = None
    status: str = "pending"  # pending, generated, posted
    post_package_id: Optional[str] = None


class ContentCalendar(BaseModel):
    """Weekly content calendar"""
    id: str = Field(default_factory=lambda: f"calendar_{datetime.now().strftime('%Y%m%d')}_{str(uuid4())[:8]}")
    week_start: date
    week_end: date
    posts: List[CalendarDay] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=datetime.now)
    notes: str = ""

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
            date: lambda v: v.isoformat() if v else None
        }


class FlowState(BaseModel):
    """Main flow state for CrewAI Instagram Content Flow"""
    id: str = Field(default_factory=lambda: f"flow_{datetime.now().strftime('%Y%m%d')}_{str(uuid4())[:8]}")

    # Input data
    listings: List[Listing] = Field(default_factory=list)
    market_data: Optional[MarketData] = None

    # Content planning
    selected_post_type: Optional[PostType] = None
    selected_format: Optional[ContentFormat] = None
    recent_post_types: List[PostType] = Field(default_factory=list)  # Last 7 posts for variety

    # Generated content
    research_summary: str = ""
    listing_narrative: str = ""
    draft_caption: str = ""
    final_caption: str = ""
    hashtags: List[str] = Field(default_factory=list)
    image_prompts: List[str] = Field(default_factory=list)
    image_urls: List[str] = Field(default_factory=list)

    # Output
    post_package: Optional[PostPackage] = None
    calendar: Optional[ContentCalendar] = None

    # Workflow tracking
    current_step: str = "initialized"
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None,
            date: lambda v: v.isoformat() if v else None
        }


class CalendarState(BaseModel):
    """State for Weekly Calendar Flow"""
    id: str = Field(default_factory=lambda: f"calstate_{datetime.now().strftime('%Y%m%d')}_{str(uuid4())[:8]}")
    week_start: date
    listings: List[Listing] = Field(default_factory=list)
    evergreen_available: int = 0
    recent_posts: List[Dict[str, Any]] = Field(default_factory=list)
    calendar: Optional[ContentCalendar] = None

    class Config:
        json_encoders = {
            date: lambda v: v.isoformat() if v else None
        }


# Voice guide for Sam's brand
class VoiceGuide(BaseModel):
    """Sam Notte's brand voice guidelines"""
    name: str = "Sam Notte"
    company: str = "The Gardner Group"
    phone: str = "(850) 502-7891"
    email: str = "samnotte30a@gmail.com"
    license_number: str = "SL3476334"
    address: str = "78 C N. Barrett Square, Rosemary Beach, FL 32461"

    # Background for authentic content
    background: Dict[str, str] = Field(default_factory=lambda: {
        "origin": "Born and raised in Atlanta",
        "childhood": "Spent every summer at grandparents' house in Inlet Beach",
        "military": "4 years active duty U.S. Navy as NCO on USS Gerald R. Ford",
        "education": "Georgia State University Business Administration grad",
        "values": "Hardworking, honest, detail-oriented, service-first mindset"
    })

    # Voice characteristics
    tone: List[str] = Field(default_factory=lambda: [
        "Warm and approachable",
        "Professional but not stuffy",
        "Authentic and genuine",
        "Zero sleaze - never pushy",
        "Luxury coastal vibe",
        "Knowledgeable local expert"
    ])

    # Writing guidelines
    guidelines: Dict[str, str] = Field(default_factory=lambda: {
        "perspective": "Always first person (I, my, me)",
        "emoji_usage": "Natural placement, 2-4 per caption, never excessive",
        "cta_style": "Soft invitation, never hard sell (DM me, Let's chat)",
        "hashtag_count": "15-25 per post, mix of volume levels"
    })

    # Neighborhoods Sam specializes in
    neighborhoods: List[str] = Field(default_factory=lambda: [
        "Rosemary Beach",
        "Alys Beach",
        "Seacrest",
        "Inlet Beach",
        "Seagrove Beach",
        "WaterColor",
        "Seaside",
        "Grayton Beach",
        "Santa Rosa Beach"
    ])
