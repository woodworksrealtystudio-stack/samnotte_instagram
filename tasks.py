"""
Sam Notte Instagram Agent - Task Definitions
CrewAI tasks for content generation workflow
"""

from crewai import Task
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date

from models import PostType, ContentFormat


# =============================================================================
# OUTPUT MODELS (Pydantic schemas for structured task outputs)
# =============================================================================

class MarketResearchOutput(BaseModel):
    """Structured output for market research"""
    summary: str = Field(description="Market summary suitable for social media")
    median_price: Optional[float] = Field(description="Median listing price")
    avg_days_on_market: Optional[int] = Field(description="Average days on market")
    inventory_level: str = Field(description="Low/Medium/High inventory assessment")
    trends: List[str] = Field(description="Key market trends to highlight")
    neighborhood_highlights: dict = Field(description="Neighborhood-specific insights")
    talking_points: List[str] = Field(description="3-5 points for social content")
    data_source: str = Field(description="Source of market data")


class ContentPlanOutput(BaseModel):
    """Structured output for content planning"""
    selected_post_type: str = Field(description="The post type to create")
    content_format: str = Field(description="single_image, carousel, or reel")
    rationale: str = Field(description="Why this content was chosen")
    listing_mls: Optional[str] = Field(description="MLS number if featuring a listing")
    theme: str = Field(description="Creative theme/angle for the post")
    priority: str = Field(description="urgent, high, normal")


class CaptionOutput(BaseModel):
    """Structured output for caption writing"""
    caption: str = Field(description="The full Instagram caption")
    hook: str = Field(description="The opening hook (first line)")
    call_to_action: str = Field(description="The CTA used in caption")
    location_tag: str = Field(description="Suggested Instagram location tag")
    word_count: int = Field(description="Word count of caption")


class HashtagOutput(BaseModel):
    """Structured output for hashtag generation"""
    hashtags: List[str] = Field(description="List of hashtags")
    hashtag_string: str = Field(description="Hashtags as space-separated string")
    strategy: str = Field(description="Hashtag strategy explanation")
    high_volume_count: int = Field(description="Number of high-volume tags")
    niche_count: int = Field(description="Number of niche tags")


class ImagePromptOutput(BaseModel):
    """Structured output for image prompt creation"""
    prompts: List[str] = Field(description="DALL-E prompts for each image")
    use_listing_photos: bool = Field(description="Whether to use actual listing photos")
    recommended_count: int = Field(description="Recommended number of images")
    style_notes: str = Field(description="Visual style guidance")


class PostPackageOutput(BaseModel):
    """Structured output for final post package"""
    post_id: str = Field(description="Unique post identifier")
    caption: str = Field(description="Full caption text")
    hashtag_string: str = Field(description="All hashtags as string")
    image_urls: List[str] = Field(description="URLs of images to post")
    location_tag: str = Field(description="Instagram location tag")
    content_format: str = Field(description="single_image, carousel, or reel")
    scheduled_time: Optional[str] = Field(description="ISO format scheduled time")
    status: str = Field(description="draft, ready, scheduled, posted")


class WeeklyCalendarOutput(BaseModel):
    """Structured output for weekly content calendar"""
    week_start: str = Field(description="Start date of the week")
    posts: List[dict] = Field(description="List of planned posts")
    content_mix: dict = Field(description="Breakdown by content type")
    notes: str = Field(description="Calendar notes and recommendations")


# =============================================================================
# RESEARCH TASKS
# =============================================================================

def create_market_research_task(agent, neighborhood: str = "30A") -> Task:
    """Task for researching market data"""
    return Task(
        description=f"""Research current 30A real estate market conditions, focusing on {neighborhood}.

        Gather the following data:
        1. Median listing and recently sold prices
        2. Average days on market for active listings
        3. Current inventory levels (active listing count)
        4. Recent sales volume (last 30 days)
        5. Price trends (increasing, stable, decreasing)
        6. Any notable market news or shifts

        Focus on the LUXURY segment ($1M+) which is Sam's specialty.
        Today's date: {date.today()}

        Format insights in a way that can be easily turned into social media content.
        Include 3-5 talking points Sam could use in a Market Update post.""",
        expected_output="""Comprehensive market summary with:
        - Key statistics (median price, DOM, inventory)
        - 3-5 social media-ready talking points
        - Neighborhood-specific highlights
        - Data source attribution""",
        agent=agent,
        output_pydantic=MarketResearchOutput
    )


def create_fetch_listings_task(agent) -> Task:
    """Task for fetching new listings from Google Sheet"""
    return Task(
        description="""Check for new or updated listings that need Instagram content.

        Review the listings database and identify:
        1. NEW LISTINGS: Status = 'active', content_status = 'pending'
        2. STATUS CHANGES: Listings that went pending or sold
        3. PRICE IMPROVEMENTS: Any price reductions

        For each listing needing content, extract:
        - MLS number and address
        - Price, beds, baths, square footage
        - Property type and key features
        - Available photos (URLs)
        - Current listing status

        Prioritize listings by:
        1. URGENT: New listings (post within 24-48 hours)
        2. HIGH: Status changes (pending/sold - time sensitive)
        3. NORMAL: Price improvements

        Return structured data ready for content creation.""",
        expected_output="""List of listings requiring content, with:
        - Complete property details for each
        - Priority level (urgent/high/normal)
        - Recommended post type for each
        - Photo URLs if available""",
        agent=agent
    )


# =============================================================================
# CONTENT PLANNING TASKS
# =============================================================================

def create_content_plan_task(agent, recent_posts: List[str], pending_listings: list) -> Task:
    """Task for Creative Director to plan content"""
    recent_str = ", ".join(recent_posts[-7:]) if recent_posts else "None (first posts)"
    listings_str = f"{len(pending_listings)} listings" if pending_listings else "No pending listings"

    return Task(
        description=f"""As Creative Director, decide what content to create next.

        RECENT POSTS (last 7): {recent_str}
        PENDING LISTINGS: {listings_str}
        TODAY: {date.today()} ({date.today().strftime('%A')})

        CONTENT MIX GOALS (weekly):
        - 3-4 listing posts (Just Listed, Sold, Pending, Open House)
        - 1-2 value posts (Market Update, Tips)
        - 1-2 lifestyle/personal (30A Life, Sam's Story)

        RULES:
        - Never post same type twice in a row
        - If new listing exists → prioritize Just Listed
        - If listing went pending/sold → prioritize that announcement
        - Weekend → consider Lifestyle or Open House content
        - No recent Market Update? → consider that

        THE 14 POST TYPES:
        1. just_listed - New property announcement
        2. under_contract - Pending sale celebration
        3. sold - Closed sale celebration
        4. price_improvement - Price reduction opportunity
        5. open_house - Weekend showing announcement
        6. market_update - Stats and insights
        7. neighborhood_spotlight - Feature a 30A community
        8. coming_soon - Tease upcoming listing
        9. buyer_seller_tips - Educational content
        10. lifestyle - 30A beach/sunset/local life
        11. personal - Sam's story, Navy, family
        12. testimonial - Client quote/review
        13. throwback - Past sale memory
        14. seasonal - Holiday/season content

        Select the best post type for today and explain why.""",
        expected_output="""Content plan with:
        - Selected post type
        - Content format (single_image, carousel, reel)
        - Rationale for selection
        - MLS number if featuring a listing
        - Creative theme/angle
        - Priority level""",
        agent=agent,
        output_pydantic=ContentPlanOutput
    )


# =============================================================================
# COPYWRITING TASKS
# =============================================================================

def create_just_listed_caption_task(agent, listing_data: dict) -> Task:
    """Task for writing Just Listed caption"""
    return Task(
        description=f"""Write an Instagram caption for a JUST LISTED post.

        LISTING DETAILS:
        {listing_data}

        VOICE REQUIREMENTS:
        - Write as Sam Notte, first person (I, my, me)
        - Warm, professional, zero sleaze
        - Highlight 2-3 unique features that matter to buyers
        - Paint a LIFESTYLE picture, not just specs
        - Natural emoji usage (2-4 total)
        - End with soft CTA

        STRUCTURE:
        1. HOOK: Attention-grabbing opener
        2. LIFESTYLE: What's it like to live here?
        3. HIGHLIGHTS: 2-3 key features (Gulf views? Pool? Location?)
        4. SPECS: Beds/baths/sqft woven naturally
        5. CTA: "DM me" or "Call/text (850) 502-7891"

        LENGTH: 150-300 words (optimal for engagement)

        EXAMPLES OF GOOD HOOKS:
        - "Just listed in Rosemary Beach! 🏠✨"
        - "This one won't last... 🌊"
        - "The view from this master suite? Unreal."
        - "When I walked into this home, I knew it was special."

        DO NOT:
        - Use generic phrases like "Welcome home!"
        - Over-hype with empty superlatives
        - Sound like a listing description
        - Forget the call-to-action""",
        expected_output="""Complete caption with:
        - Full Instagram-ready caption
        - Identified hook (first line)
        - Call-to-action used
        - Suggested location tag
        - Word count""",
        agent=agent,
        output_pydantic=CaptionOutput
    )


def create_sold_caption_task(agent, listing_data: dict) -> Task:
    """Task for writing SOLD celebration caption"""
    return Task(
        description=f"""Write a celebratory SOLD post caption.

        SOLD LISTING:
        {listing_data}

        TONE: Celebratory but professional, grateful without bragging

        STRUCTURE:
        1. HOOK: Celebration opener ("SOLD! 🎉" or "Another one closed! 🔑")
        2. BRIEF HIGHLIGHT: One standout feature of the property
        3. GRATITUDE: Thank buyers/sellers (keep generic if not your client)
        4. MARKET CONTEXT: Optional - "Still one of the hottest markets..."
        5. CTA: Soft invitation for others looking to buy/sell

        DO:
        - Celebrate the achievement
        - Build credibility subtly
        - Invite others who are considering buying/selling
        - Use appropriate emojis (🔑 🎉 🏠 ✨)

        DO NOT:
        - Reveal sold price (unless specifically told to)
        - Sound arrogant or braggy
        - Make it only about you
        - Forget this is an opportunity to attract new clients""",
        expected_output="""Celebratory caption that builds credibility without being boastful""",
        agent=agent,
        output_pydantic=CaptionOutput
    )


def create_market_update_caption_task(agent, market_data: dict) -> Task:
    """Task for writing Market Update caption"""
    return Task(
        description=f"""Write an educational Market Update caption.

        MARKET DATA:
        {market_data}

        GOAL: Position Sam as the knowledgeable local expert while providing
        genuine value to followers.

        STRUCTURE:
        1. HOOK: "30A Market Update 📊" or "What's happening in our market..."
        2. KEY STAT: Lead with the most interesting/relevant number
        3. CONTEXT: What does this mean for buyers? Sellers?
        4. INSIGHT: Sam's expert take on the trend
        5. CTA: "Questions about the market? Let's chat."

        MAKE DATA DIGESTIBLE:
        - Don't dump numbers - tell a story
        - "Inventory is down 15% → fewer options for buyers"
        - "Median price hit $2.1M → strong seller's market"
        - Use comparisons ("up from last year", "highest since...")

        WHO CARES?
        - Potential buyers: Is now a good time?
        - Potential sellers: What's my home worth?
        - Investors: What's the rental market like?

        LENGTH: 150-250 words
        FORMAT: Works great as carousel (each slide = one stat)""",
        expected_output="""Educational market update caption that establishes expertise""",
        agent=agent,
        output_pydantic=CaptionOutput
    )


def create_lifestyle_caption_task(agent, topic: str, neighborhood: str = "30A") -> Task:
    """Task for writing 30A Lifestyle caption"""
    return Task(
        description=f"""Write a 30A lifestyle post caption.

        TOPIC: {topic}
        NEIGHBORHOOD: {neighborhood}

        This is NOT a direct listing post. Instead, celebrate the 30A lifestyle
        and subtly tie it back to real estate/living here.

        LIFESTYLE ANGLES:
        - Beach sunset → "This is why people move to 30A..."
        - Local restaurant → "One of the perks of living in Rosemary..."
        - Architecture → "The details that make 30A homes special..."
        - Morning coffee → "My favorite part of living on the coast..."
        - Bike riding → "No car needed in Alys Beach..."

        STRUCTURE:
        1. HOOK: Draw them in with the visual/experience
        2. STORY: Brief personal connection or observation
        3. TIE-BACK: Subtle real estate connection
        4. CTA: Soft invitation ("Ever experienced 30A?" "DM me to find your place here")

        KEY: This builds brand affinity, not direct leads.
        Show the LIFESTYLE Sam helps people access.

        AUTHENTICITY CHECK:
        - Would Sam actually post this?
        - Does it feel natural, not forced?
        - Is the real estate tie-in subtle (not salesy)?""",
        expected_output="""Engaging lifestyle caption that builds brand affinity""",
        agent=agent,
        output_pydantic=CaptionOutput
    )


def create_personal_caption_task(agent, topic: str) -> Task:
    """Task for writing personal/behind-the-scenes caption"""
    return Task(
        description=f"""Write a personal/behind-the-scenes caption for Sam.

        TOPIC: {topic}

        PERSONAL CONTENT OPTIONS:
        - Navy stories (USS Gerald R. Ford, leadership lessons)
        - Inlet Beach childhood (summers with grandparents)
        - Why Sam chose real estate
        - Gratitude post (clients, community, family)
        - Day-in-the-life moments
        - Business milestones

        STRUCTURE:
        1. HOOK: Personal moment or reflection
        2. STORY: Authentic, vulnerable but professional
        3. LESSON/INSIGHT: What does this mean to Sam?
        4. CONNECTION: How does this relate to serving clients?
        5. CTA: Optional, soft ("Grateful for this community")

        SAM'S BACKGROUND TO REFERENCE:
        - Born/raised in Atlanta
        - Childhood summers in Inlet Beach with grandparents
        - 4 years U.S. Navy, NCO on USS Gerald R. Ford
        - Georgia State Business grad
        - Chose 30A because it felt like home

        DO:
        - Be genuine and vulnerable
        - Share real moments
        - Connect to values (service, integrity, hard work)
        - Show the person behind the professional

        DO NOT:
        - Overshare
        - Make it too salesy
        - Be inauthentic
        - Forget Sam's voice""",
        expected_output="""Authentic personal caption that builds trust and connection""",
        agent=agent,
        output_pydantic=CaptionOutput
    )


def create_tips_caption_task(agent, tip_type: str, topic: str) -> Task:
    """Task for writing Buyer/Seller Tips caption"""
    return Task(
        description=f"""Write an educational tips caption.

        TIP TYPE: {tip_type} (buyer or seller)
        TOPIC: {topic}

        GOAL: Position Sam as the helpful expert who gives value freely.
        This isn't about selling - it's about being genuinely useful.

        STRUCTURE:
        1. HOOK: Question or problem statement
        2. TIPS: 3-5 actionable points
        3. CONTEXT: Why this matters on 30A specifically
        4. CTA: "Questions? I'm here to help."

        BUYER TIP TOPICS:
        - What to look for in 30A construction
        - Understanding flood zones
        - HOA fees and what they cover
        - Vacation rental potential
        - Best neighborhoods for families vs. investors

        SELLER TIP TOPICS:
        - Staging for coastal buyers
        - Timing the market
        - Photography that sells
        - Pricing strategy in luxury market
        - What 30A buyers are looking for

        FORMAT: Works great as carousel (one tip per slide)

        VOICE: Helpful teacher, not pushy salesman""",
        expected_output="""Educational caption that establishes expertise and provides value""",
        agent=agent,
        output_pydantic=CaptionOutput
    )


# =============================================================================
# HASHTAG TASKS
# =============================================================================

def create_hashtag_task(agent, post_type: str, content_format: str, neighborhood: str, caption_summary: str) -> Task:
    """Task for generating hashtags"""
    return Task(
        description=f"""Generate optimized hashtags for this Instagram post.

        POST TYPE: {post_type}
        FORMAT: {content_format}
        NEIGHBORHOOD: {neighborhood}
        CAPTION SUMMARY: {caption_summary[:200]}

        HASHTAG REQUIREMENTS:
        - TOTAL: 15-25 hashtags
        - For REELS: 10-15 (fewer, broader for discovery)
        - For CAROUSELS: 20-25 (full strategy)

        MIX BREAKDOWN:
        1. HIGH-VOLUME (3-5): #FloridaRealEstate #LuxuryHomes #BeachLife
        2. MID-TIER (5-8): #30A #GulfCoast #CoastalLiving #BeachHouse
        3. NICHE (5-8): #RosemaryBeach #30ARealEstate #{neighborhood.replace(' ', '')}
        4. BRANDED (2-3): #SamNotte30A #TheGardnerGroup

        CONTENT-SPECIFIC TAGS:
        - just_listed: #JustListed #NewOnMarket #ForSale
        - sold: #JustSold #Sold #ClosingDay
        - market_update: #MarketUpdate #RealEstateMarket
        - lifestyle: #30ALife #BeachLifestyle #CoastalVibes
        - personal: #RealEstateAgent #BehindTheScenes

        DO NOT USE:
        - Banned hashtags
        - Overly generic (#love, #instagood)
        - Irrelevant trending tags

        OUTPUT FORMAT:
        List hashtags AND provide as single copy-paste string.""",
        expected_output="""Optimized hashtag set with:
        - List of 15-25 hashtags
        - Copy-paste ready string
        - Strategy explanation
        - Count of high-volume vs niche tags""",
        agent=agent,
        output_pydantic=HashtagOutput
    )


# =============================================================================
# IMAGE TASKS
# =============================================================================

def create_image_prompt_task(agent, post_type: str, content_format: str, theme: str, listing_data: dict = None) -> Task:
    """Task for creating image prompts"""
    listing_str = str(listing_data) if listing_data else "No listing data"

    return Task(
        description=f"""Create image generation prompts for this Instagram post.

        POST TYPE: {post_type}
        FORMAT: {content_format}
        THEME: {theme}
        LISTING DATA: {listing_str}

        DECISION: USE LISTING PHOTOS OR GENERATE?
        - If listing post (just_listed, sold, pending) with photos → USE LISTING PHOTOS
        - If lifestyle/market/personal content → GENERATE IMAGES
        - If no photos available → GENERATE IMAGES

        IF GENERATING, CREATE DETAILED PROMPTS:

        30A AESTHETIC:
        - Colors: Turquoise water, white sand, sea glass greens, sunset corals
        - Architecture: New Urbanism, Bermuda-style, coastal cottages
        - Mood: Luxurious but relaxed, aspirational
        - Lighting: Golden hour preferred

        PROMPT STRUCTURE:
        "Professional [style] photograph of [subject]. [Details]. [Lighting].
        [Mood]. High quality, 4K resolution. No text, no watermarks."

        CONTENT-SPECIFIC PROMPTS:
        - LIFESTYLE: Beach scenes, sunsets, architecture details
        - MARKET UPDATE: Clean infographic background, subtle coastal theme
        - TESTIMONIAL: Soft beach bokeh background for text overlay
        - NEIGHBORHOOD: Streetscapes, town centers

        IMAGE COUNT:
        - Single image: 1 prompt
        - Carousel: 3-5 prompts (tell visual story)
        - Reel: 1 cover image prompt

        SIZE: 1024x1024 for feed, 1024x1792 for reels/stories""",
        expected_output="""Image prompts or recommendation to use listing photos""",
        agent=agent,
        output_pydantic=ImagePromptOutput
    )


# =============================================================================
# SCHEDULING TASKS
# =============================================================================

def create_package_post_task(agent, caption: str, hashtags: str, images: list, location: str, post_type: str, content_format: str) -> Task:
    """Task for packaging final post"""
    return Task(
        description=f"""Package all content into a final, ready-to-post bundle.

        CONTENT TO PACKAGE:
        - Caption: {caption[:500]}...
        - Hashtags: {hashtags}
        - Images: {len(images)} image(s)
        - Location: {location}
        - Post Type: {post_type}
        - Format: {content_format}

        VALIDATION CHECKLIST:
        ✓ Caption under 2,200 characters
        ✓ 15-25 hashtags (proper format)
        ✓ Images meet Instagram specs
        ✓ Location tag is valid
        ✓ All components present

        INSTAGRAM REQUIREMENTS:
        - Caption max: 2,200 characters
        - Hashtag max: 30
        - Carousel max: 10 images
        - Image formats: JPEG, PNG
        - Max file size: 30MB

        OUTPUT OPTIONS:
        1. DRAFT: Save for Sam's review before posting
        2. READY: Validated and ready for immediate posting
        3. SCHEDULED: Queue for specific time

        Create unique post ID and return complete package.""",
        expected_output="""Complete, validated post package with:
        - Unique post ID
        - Full caption and hashtags
        - Image URLs
        - Location tag
        - Status (draft/ready)""",
        agent=agent,
        output_pydantic=PostPackageOutput
    )


def create_schedule_post_task(agent, post_package: dict, publish_mode: str = "draft") -> Task:
    """Task for scheduling/publishing post"""
    return Task(
        description=f"""Schedule or publish the Instagram post.

        POST PACKAGE: {post_package}
        PUBLISH MODE: {publish_mode}

        MODES:
        - draft: Save package for manual review (recommended for first uses)
        - immediate: Post now via Instagram Graph API
        - scheduled: Queue for future time

        IF IMMEDIATE:
        1. Validate all content one more time
        2. Use Instagram Graph API to post
        3. Handle single image vs carousel appropriately
        4. Return Instagram post ID on success

        IF DRAFT:
        1. Save complete package to output/posts/
        2. Mark status as "ready"
        3. Sam can review and post manually

        IF SCHEDULED:
        1. Validate scheduled time is in the future
        2. Save to queue with scheduled time
        3. Mark status as "scheduled"

        ERROR HANDLING:
        - Rate limit → wait and retry
        - Invalid media → report specific error
        - Auth error → remind to refresh token""",
        expected_output="""Confirmation of post action:
        - Status (posted/scheduled/draft)
        - Instagram post ID if posted
        - File path if saved as draft
        - Any errors encountered""",
        agent=agent
    )


# =============================================================================
# CALENDAR TASKS
# =============================================================================

def create_weekly_calendar_task(agent, week_start: date, listings: list, evergreen_count: int, recent_posts: list) -> Task:
    """Task for generating weekly content calendar"""
    return Task(
        description=f"""Generate a content calendar for the week of {week_start}.

        AVAILABLE CONTENT:
        - Pending listings: {len(listings)}
        - Evergreen posts available: {evergreen_count}
        - Recent posts (last 14 days): {len(recent_posts)}

        WEEKLY POSTING SCHEDULE (5-7 posts):

        MONDAY: Market insight or educational content
        - Good for: Market Update, Buyer/Seller Tips
        - Engagement typically lower, so educational is fine

        TUESDAY: Listing content (if available)
        - Peak engagement day
        - Just Listed or Coming Soon if available

        WEDNESDAY: Lifestyle or Neighborhood Spotlight
        - Mid-week engagement boost
        - Showcases 30A lifestyle

        THURSDAY: Listing or Testimonial
        - Strong engagement day
        - Sold/Pending if recent, or testimonial

        FRIDAY: Personal/Behind-the-scenes
        - Weekend mood, personal connection
        - Sam's story, gratitude, day-in-life

        SATURDAY: Weekend lifestyle or Open House
        - Weekend browsers active
        - Lifestyle content performs well

        SUNDAY: Optional - Evergreen or Seasonal
        - Light posting day
        - Can skip or use evergreen content

        CONTENT BALANCE:
        - 60% value content (tips, lifestyle, market)
        - 30% listing/promotional
        - 10% personal/brand building

        FLAG any days that need:
        - New listings to feature
        - Original content creation
        - Evergreen fill-in""",
        expected_output="""Complete weekly calendar with:
        - Post type and theme for each day
        - Content source (new, evergreen, listing)
        - Listing MLS if applicable
        - Notes and recommendations""",
        agent=agent,
        output_pydantic=WeeklyCalendarOutput
    )
