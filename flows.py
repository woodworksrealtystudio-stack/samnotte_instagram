"""
Sam Notte Instagram Agent - CrewAI Flow Orchestration
Main workflow orchestration using CrewAI Flows
"""

import os
import json
import random
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any

from crewai import Crew, Process
from crewai.flow.flow import Flow, listen, start, router, or_

from models import (
    FlowState, CalendarState, PostType, ContentFormat, PostStatus,
    PostPackage, Listing, ContentCalendar, CalendarDay
)
from agents import (
    create_researcher_agent, create_listing_agent, create_creative_director_agent,
    create_copywriter_agent, create_hashtag_agent, create_image_prompt_agent,
    create_scheduler_agent
)
from tasks import (
    create_market_research_task, create_fetch_listings_task, create_content_plan_task,
    create_just_listed_caption_task, create_sold_caption_task, create_market_update_caption_task,
    create_lifestyle_caption_task, create_personal_caption_task, create_tips_caption_task,
    create_hashtag_task, create_image_prompt_task, create_package_post_task,
    create_weekly_calendar_task
)


# =============================================================================
# MAIN CONTENT GENERATION FLOW
# =============================================================================

class InstagramContentFlow(Flow[FlowState]):
    """
    Main flow for generating Instagram content.
    Orchestrates the 7-agent system to create complete post packages.

    Flow Structure:
    1. Initialize → Load history, set date
    2. Research → Market data + Listings
    3. Plan → Creative Director decides content
    4. Route → Direct to appropriate content creation
    5. Write → Copywriter creates caption
    6. Enhance → Hashtags + Image prompts
    7. Generate → Create images if needed
    8. Package → Finalize post bundle
    9. Output → Save or publish
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.output_dir = Path("output/posts")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir = Path("data")

    @start()
    def initialize_flow(self) -> Dict[str, Any]:
        """Initialize the flow with current date and load history"""
        print(f"\n{'='*60}")
        print(f"🚀 Starting Instagram Content Flow - {datetime.now()}")
        print(f"{'='*60}\n")

        # Initialize state
        if self.state is None:
            self.state = FlowState()

        # Load recent post history to avoid repetition
        self.state.recent_post_types = self._load_recent_post_types()

        # Load any pending listings
        self.state.listings = self._load_pending_listings()

        self.state.current_step = "initialized"

        return {
            "initialized": True,
            "date": str(date.today()),
            "recent_posts": len(self.state.recent_post_types),
            "pending_listings": len(self.state.listings)
        }

    @listen(initialize_flow)
    def research_phase(self, init_result: Dict) -> Dict[str, Any]:
        """Run research to gather market data"""
        print("\n📊 Starting Research Phase...")
        self.state.current_step = "research"

        # Create research crew
        researcher = create_researcher_agent()
        research_task = create_market_research_task(researcher, "30A")

        research_crew = Crew(
            agents=[researcher],
            tasks=[research_task],
            process=Process.sequential,
            verbose=True
        )

        try:
            result = research_crew.kickoff()
            self.state.research_summary = str(result.raw) if hasattr(result, 'raw') else str(result)

            # Try to extract structured data if available
            if hasattr(result, 'pydantic') and result.pydantic:
                self.state.market_data = result.pydantic

            print("✅ Research complete")
            return {"research_complete": True, "summary_length": len(self.state.research_summary)}

        except Exception as e:
            print(f"⚠️ Research failed: {e}")
            self.state.errors.append(f"Research error: {str(e)}")
            self.state.research_summary = "Market data unavailable"
            return {"research_complete": False, "error": str(e)}

    @listen(research_phase)
    def planning_phase(self, research_result: Dict) -> Dict[str, Any]:
        """Creative Director plans what content to create"""
        print("\n🎨 Starting Planning Phase...")
        self.state.current_step = "planning"

        creative_director = create_creative_director_agent()
        plan_task = create_content_plan_task(
            creative_director,
            recent_posts=[pt.value for pt in self.state.recent_post_types],
            pending_listings=self.state.listings
        )

        planning_crew = Crew(
            agents=[creative_director],
            tasks=[plan_task],
            process=Process.sequential,
            verbose=True
        )

        try:
            result = planning_crew.kickoff()

            # Parse the planning result
            if hasattr(result, 'pydantic') and result.pydantic:
                plan = result.pydantic
                self.state.selected_post_type = PostType(plan.selected_post_type)
                self.state.selected_format = ContentFormat(plan.content_format)
            else:
                # Fallback: parse from raw output
                self.state.selected_post_type, self.state.selected_format = self._parse_plan_from_raw(str(result))

            print(f"✅ Content plan: {self.state.selected_post_type.value} ({self.state.selected_format.value})")

            return {
                "post_type": self.state.selected_post_type.value,
                "content_format": self.state.selected_format.value
            }

        except Exception as e:
            print(f"⚠️ Planning failed: {e}")
            # Fallback to lifestyle post
            self.state.selected_post_type = PostType.LIFESTYLE
            self.state.selected_format = ContentFormat.SINGLE_IMAGE
            return {"post_type": "lifestyle", "content_format": "single_image", "error": str(e)}

    @router(planning_phase)
    def route_to_content_creation(self, planning_result: Dict) -> str:
        """Route to appropriate content creation based on post type"""
        post_type = self.state.selected_post_type

        if post_type in [PostType.JUST_LISTED, PostType.COMING_SOON, PostType.PRICE_IMPROVEMENT]:
            return "listing_content"
        elif post_type in [PostType.SOLD, PostType.UNDER_CONTRACT]:
            return "transaction_content"
        elif post_type == PostType.MARKET_UPDATE:
            return "market_content"
        elif post_type in [PostType.LIFESTYLE, PostType.NEIGHBORHOOD_SPOTLIGHT, PostType.SEASONAL]:
            return "lifestyle_content"
        elif post_type in [PostType.PERSONAL, PostType.TESTIMONIAL, PostType.THROWBACK]:
            return "personal_content"
        elif post_type in [PostType.BUYER_SELLER_TIPS, PostType.OPEN_HOUSE]:
            return "educational_content"
        else:
            return "lifestyle_content"

    @listen("listing_content")
    def create_listing_content(self) -> Dict[str, Any]:
        """Create content for listing posts (Just Listed, Coming Soon)"""
        print("\n🏠 Creating Listing Content...")
        self.state.current_step = "writing_listing"

        # Get listing data
        listing = self.state.listings[0] if self.state.listings else None
        listing_data = listing.model_dump() if listing else self._get_sample_listing()

        copywriter = create_copywriter_agent()
        caption_task = create_just_listed_caption_task(copywriter, listing_data)

        caption_crew = Crew(
            agents=[copywriter],
            tasks=[caption_task],
            process=Process.sequential,
            verbose=True
        )

        result = caption_crew.kickoff()
        self.state.draft_caption = self._extract_caption(result)

        print(f"✅ Caption created ({len(self.state.draft_caption)} chars)")
        return {"caption_created": True, "type": "listing"}

    @listen("transaction_content")
    def create_transaction_content(self) -> Dict[str, Any]:
        """Create content for sold/pending posts"""
        print("\n🎉 Creating Transaction Content...")
        self.state.current_step = "writing_transaction"

        listing = self.state.listings[0] if self.state.listings else None
        listing_data = listing.model_dump() if listing else self._get_sample_sold_listing()

        copywriter = create_copywriter_agent()
        caption_task = create_sold_caption_task(copywriter, listing_data)

        caption_crew = Crew(
            agents=[copywriter],
            tasks=[caption_task],
            process=Process.sequential,
            verbose=True
        )

        result = caption_crew.kickoff()
        self.state.draft_caption = self._extract_caption(result)

        print(f"✅ Caption created ({len(self.state.draft_caption)} chars)")
        return {"caption_created": True, "type": "transaction"}

    @listen("market_content")
    def create_market_content(self) -> Dict[str, Any]:
        """Create market update content"""
        print("\n📈 Creating Market Update Content...")
        self.state.current_step = "writing_market"

        copywriter = create_copywriter_agent()
        caption_task = create_market_update_caption_task(
            copywriter,
            {"summary": self.state.research_summary}
        )

        caption_crew = Crew(
            agents=[copywriter],
            tasks=[caption_task],
            process=Process.sequential,
            verbose=True
        )

        result = caption_crew.kickoff()
        self.state.draft_caption = self._extract_caption(result)

        print(f"✅ Caption created ({len(self.state.draft_caption)} chars)")
        return {"caption_created": True, "type": "market"}

    @listen("lifestyle_content")
    def create_lifestyle_content(self) -> Dict[str, Any]:
        """Create lifestyle/neighborhood content"""
        print("\n🌅 Creating Lifestyle Content...")
        self.state.current_step = "writing_lifestyle"

        topic = self._get_lifestyle_topic()
        neighborhood = self._get_random_neighborhood()

        copywriter = create_copywriter_agent()
        caption_task = create_lifestyle_caption_task(copywriter, topic, neighborhood)

        caption_crew = Crew(
            agents=[copywriter],
            tasks=[caption_task],
            process=Process.sequential,
            verbose=True
        )

        result = caption_crew.kickoff()
        self.state.draft_caption = self._extract_caption(result)

        print(f"✅ Caption created ({len(self.state.draft_caption)} chars)")
        return {"caption_created": True, "type": "lifestyle"}

    @listen("personal_content")
    def create_personal_content(self) -> Dict[str, Any]:
        """Create personal/behind-the-scenes content"""
        print("\n👤 Creating Personal Content...")
        self.state.current_step = "writing_personal"

        topic = self._get_personal_topic()

        copywriter = create_copywriter_agent()
        caption_task = create_personal_caption_task(copywriter, topic)

        caption_crew = Crew(
            agents=[copywriter],
            tasks=[caption_task],
            process=Process.sequential,
            verbose=True
        )

        result = caption_crew.kickoff()
        self.state.draft_caption = self._extract_caption(result)

        print(f"✅ Caption created ({len(self.state.draft_caption)} chars)")
        return {"caption_created": True, "type": "personal"}

    @listen("educational_content")
    def create_educational_content(self) -> Dict[str, Any]:
        """Create tips/educational content"""
        print("\n📚 Creating Educational Content...")
        self.state.current_step = "writing_educational"

        tip_type = random.choice(["buyer", "seller"])
        topic = self._get_tips_topic(tip_type)

        copywriter = create_copywriter_agent()
        caption_task = create_tips_caption_task(copywriter, tip_type, topic)

        caption_crew = Crew(
            agents=[copywriter],
            tasks=[caption_task],
            process=Process.sequential,
            verbose=True
        )

        result = caption_crew.kickoff()
        self.state.draft_caption = self._extract_caption(result)

        print(f"✅ Caption created ({len(self.state.draft_caption)} chars)")
        return {"caption_created": True, "type": "educational"}

    @listen(or_("listing_content", "transaction_content", "market_content",
                "lifestyle_content", "personal_content", "educational_content"))
    def enhance_content(self, content_result: Dict) -> Dict[str, Any]:
        """Add hashtags and create image prompts"""
        print("\n✨ Enhancing Content...")
        self.state.current_step = "enhancing"

        # Generate hashtags
        hashtag_agent = create_hashtag_agent()
        hashtag_task = create_hashtag_task(
            hashtag_agent,
            post_type=self.state.selected_post_type.value,
            content_format=self.state.selected_format.value,
            neighborhood=self._get_random_neighborhood(),
            caption_summary=self.state.draft_caption[:200]
        )

        hashtag_crew = Crew(
            agents=[hashtag_agent],
            tasks=[hashtag_task],
            process=Process.sequential,
            verbose=True
        )

        hashtag_result = hashtag_crew.kickoff()
        self.state.hashtags = self._extract_hashtags(hashtag_result)

        print(f"✅ Generated {len(self.state.hashtags)} hashtags")

        # Generate image prompts
        image_agent = create_image_prompt_agent()
        listing_data = self.state.listings[0].model_dump() if self.state.listings else None

        image_task = create_image_prompt_task(
            image_agent,
            post_type=self.state.selected_post_type.value,
            content_format=self.state.selected_format.value,
            theme=self.state.selected_post_type.value,
            listing_data=listing_data
        )

        image_crew = Crew(
            agents=[image_agent],
            tasks=[image_task],
            process=Process.sequential,
            verbose=True
        )

        image_result = image_crew.kickoff()
        self.state.image_prompts = self._extract_image_prompts(image_result)

        print(f"✅ Generated {len(self.state.image_prompts)} image prompts")

        return {"enhanced": True, "hashtags": len(self.state.hashtags)}

    @listen(enhance_content)
    def generate_visuals(self, enhance_result: Dict) -> Dict[str, Any]:
        """Generate images if needed"""
        print("\n🖼️ Generating Visual Content...")
        self.state.current_step = "generating_images"

        # Check if we should use listing photos instead
        if self.state.selected_post_type in [PostType.JUST_LISTED, PostType.SOLD, PostType.UNDER_CONTRACT]:
            listing = self.state.listings[0] if self.state.listings else None
            if listing and listing.photos:
                self.state.image_urls = listing.photos
                print(f"✅ Using {len(self.state.image_urls)} listing photos")
                return {"images_ready": True, "source": "listing_photos"}

        # Generate images using DALL-E
        if self.state.image_prompts:
            from tools import ImageGenerationTool
            image_tool = ImageGenerationTool()

            generated_urls = []
            for i, prompt in enumerate(self.state.image_prompts[:3]):  # Max 3 images
                print(f"  Generating image {i+1}...")
                try:
                    result = image_tool._run(prompt, size="1024x1024", quality="hd")
                    # Extract URL from result
                    if "URL:" in result:
                        url = result.split("URL:")[1].split("\n")[0].strip()
                        generated_urls.append(url)
                except Exception as e:
                    print(f"  ⚠️ Image generation failed: {e}")

            self.state.image_urls = generated_urls
            print(f"✅ Generated {len(self.state.image_urls)} images")
        else:
            # Use placeholder
            self.state.image_urls = ["placeholder_image_url"]
            print("⚠️ No images generated - using placeholder")

        return {"images_ready": True, "source": "generated", "count": len(self.state.image_urls)}

    @listen(generate_visuals)
    def finalize_post(self, visual_result: Dict) -> Dict[str, Any]:
        """Package everything into final post"""
        print("\n📦 Finalizing Post Package...")
        self.state.current_step = "finalizing"

        # Create hashtag string
        hashtag_string = " ".join(self.state.hashtags)

        # Create final post package
        post_package = PostPackage(
            post_type=self.state.selected_post_type,
            content_format=self.state.selected_format,
            caption=self.state.draft_caption,
            hashtags=self.state.hashtags,
            hashtag_string=hashtag_string,
            image_urls=self.state.image_urls,
            image_prompts=self.state.image_prompts,
            location_tag=self._get_location_tag(),
            call_to_action="DM me or call/text (850) 502-7891",
            listing=self.state.listings[0] if self.state.listings else None,
            status=PostStatus.READY
        )

        self.state.post_package = post_package

        # Save to file
        self._save_post_package(post_package)

        print(f"✅ Post package ready: {post_package.id}")
        return {"post_ready": True, "post_id": post_package.id}

    @listen(finalize_post)
    def output_results(self, finalize_result: Dict) -> Dict[str, Any]:
        """Save results and update history"""
        print("\n💾 Saving Results...")
        self.state.current_step = "complete"

        # Update post history
        self._update_post_history()

        # Determine publish mode
        publish_mode = os.getenv("PUBLISH_MODE", "draft")

        if publish_mode == "immediate":
            # Post via Instagram API
            from tools import InstagramTool
            ig_tool = InstagramTool()
            result = ig_tool._run(
                image_urls=self.state.image_urls,
                caption=self.state.post_package.full_caption
            )
            self.state.post_package.status = PostStatus.POSTED
            print(f"✅ Posted to Instagram: {result}")
        else:
            print(f"✅ Post saved as draft. Review at: output/posts/{self.state.post_package.id}.json")

        print(f"\n{'='*60}")
        print(f"🎉 Flow Complete!")
        print(f"{'='*60}\n")

        return {
            "complete": True,
            "post_id": self.state.post_package.id,
            "status": self.state.post_package.status.value
        }

    # ==========================================================================
    # HELPER METHODS
    # ==========================================================================

    def _load_recent_post_types(self) -> List[PostType]:
        """Load recent post types from history"""
        history_file = self.data_dir / "post_history.json"
        try:
            if history_file.exists():
                with open(history_file, "r") as f:
                    history = json.load(f)
                    return [PostType(p["post_type"]) for p in history[-7:]]
        except Exception:
            pass
        return []

    def _load_pending_listings(self) -> List[Listing]:
        """Load pending listings from JSON file"""
        listings_file = self.data_dir / "listings_input.json"
        try:
            if listings_file.exists():
                with open(listings_file, "r") as f:
                    data = json.load(f)
                    listings = data.get("listings", [])
                    pending = [l for l in listings if l.get("content_status") in ["pending", "new", ""]]
                    return [Listing(**l) for l in pending[:3]]  # Max 3
        except Exception:
            pass
        return []

    def _parse_plan_from_raw(self, raw: str) -> tuple:
        """Parse post type and format from raw output"""
        raw_lower = raw.lower()

        # Determine post type
        for pt in PostType:
            if pt.value in raw_lower:
                post_type = pt
                break
        else:
            post_type = PostType.LIFESTYLE

        # Determine format
        if "carousel" in raw_lower:
            content_format = ContentFormat.CAROUSEL
        elif "reel" in raw_lower:
            content_format = ContentFormat.REEL
        else:
            content_format = ContentFormat.SINGLE_IMAGE

        return post_type, content_format

    def _extract_caption(self, result) -> str:
        """Extract caption text from crew result"""
        if hasattr(result, 'pydantic') and result.pydantic:
            return result.pydantic.caption
        return str(result.raw) if hasattr(result, 'raw') else str(result)

    def _extract_hashtags(self, result) -> List[str]:
        """Extract hashtags from crew result"""
        if hasattr(result, 'pydantic') and result.pydantic:
            return result.pydantic.hashtags

        # Parse from raw
        raw = str(result.raw) if hasattr(result, 'raw') else str(result)
        hashtags = [word for word in raw.split() if word.startswith('#')]
        return hashtags[:25]  # Max 25

    def _extract_image_prompts(self, result) -> List[str]:
        """Extract image prompts from crew result"""
        if hasattr(result, 'pydantic') and result.pydantic:
            return result.pydantic.prompts

        # Return raw as single prompt
        raw = str(result.raw) if hasattr(result, 'raw') else str(result)
        return [raw[:500]]

    def _get_lifestyle_topic(self) -> str:
        """Get a random lifestyle topic"""
        topics = [
            "Golden hour sunset from Rosemary Beach",
            "Morning coffee on the Gulf",
            "Bike riding through Alys Beach architecture",
            "Fresh Gulf seafood at a local 30A restaurant",
            "The sound of waves at dawn on 30A",
            "Hidden beach access paths",
            "Coastal gardens and landscaping",
            "30A sunset from the dunes"
        ]
        return random.choice(topics)

    def _get_personal_topic(self) -> str:
        """Get a random personal topic"""
        topics = [
            "Why Sam chose 30A - childhood summers in Inlet Beach",
            "Lessons from Navy service that apply to real estate",
            "Gratitude for amazing 30A clients",
            "A day in the life of a 30A realtor",
            "What the USS Gerald R. Ford taught me about service",
            "Family traditions on the Gulf Coast"
        ]
        return random.choice(topics)

    def _get_tips_topic(self, tip_type: str) -> str:
        """Get a tips topic"""
        buyer_topics = [
            "What to look for in 30A construction quality",
            "Understanding flood zones on 30A",
            "HOA fees and what they cover",
            "Best neighborhoods for vacation rental income",
            "Questions to ask before buying beachfront"
        ]
        seller_topics = [
            "Staging your 30A home for coastal buyers",
            "Timing the market - when to list",
            "Photography tips that sell luxury homes",
            "Pricing strategy in the 30A market"
        ]
        return random.choice(buyer_topics if tip_type == "buyer" else seller_topics)

    def _get_random_neighborhood(self) -> str:
        """Get a random 30A neighborhood"""
        neighborhoods = [
            "Rosemary Beach", "Alys Beach", "Seacrest", "Inlet Beach",
            "Seagrove Beach", "WaterColor", "Seaside", "Grayton Beach"
        ]
        return random.choice(neighborhoods)

    def _get_location_tag(self) -> str:
        """Get appropriate location tag"""
        if self.state.listings:
            return f"{self.state.listings[0].city}, Florida"
        return "30A, Florida"

    def _get_sample_listing(self) -> dict:
        """Get sample listing data for testing"""
        return {
            "mls_number": "MLS123456",
            "address": "123 Rosemary Way",
            "city": "Rosemary Beach",
            "price": 2450000,
            "bedrooms": 4,
            "bathrooms": 4.5,
            "square_feet": 3200,
            "property_type": "Single Family",
            "description": "Stunning coastal retreat steps from the beach",
            "features": ["Gulf views", "Private pool", "Gourmet kitchen", "Deeded beach access"]
        }

    def _get_sample_sold_listing(self) -> dict:
        """Get sample sold listing data"""
        return {
            "mls_number": "MLS789012",
            "address": "456 Gulf Lane",
            "city": "Alys Beach",
            "price": 3200000,
            "bedrooms": 5,
            "bathrooms": 5.5,
            "square_feet": 4100,
            "property_type": "Single Family",
            "listing_status": "sold"
        }

    def _save_post_package(self, post: PostPackage):
        """Save post package to JSON file"""
        filename = self.output_dir / f"{post.id}.json"
        with open(filename, "w") as f:
            f.write(post.model_dump_json(indent=2))

    def _update_post_history(self):
        """Update post history file"""
        history_file = self.data_dir / "post_history.json"

        try:
            if history_file.exists():
                with open(history_file, "r") as f:
                    history = json.load(f)
            else:
                history = []

            history.append({
                "post_type": self.state.selected_post_type.value,
                "date": str(date.today()),
                "post_id": self.state.post_package.id
            })

            # Keep last 30 posts
            history = history[-30:]

            with open(history_file, "w") as f:
                json.dump(history, f, indent=2)

        except Exception as e:
            print(f"Warning: Could not update history: {e}")


# =============================================================================
# WEEKLY CALENDAR FLOW
# =============================================================================

class WeeklyCalendarFlow(Flow[CalendarState]):
    """
    Generate a weekly content calendar.
    Runs every Sunday to plan the upcoming week.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.output_dir = Path("output/calendar")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    @start()
    def plan_week(self) -> Dict[str, Any]:
        """Start weekly planning"""
        print(f"\n{'='*60}")
        print(f"📅 Planning Week Starting {self.state.week_start}")
        print(f"{'='*60}\n")

        # Load available content
        self.state.listings = self._load_available_listings()
        self.state.evergreen_available = self._count_evergreen()
        self.state.recent_posts = self._load_recent_posts()

        return {
            "listings": len(self.state.listings),
            "evergreen": self.state.evergreen_available,
            "recent_posts": len(self.state.recent_posts)
        }

    @listen(plan_week)
    def generate_calendar(self, prep_result: Dict) -> Dict[str, Any]:
        """Generate the content calendar"""
        print("\n🗓️ Generating Calendar...")

        creative_director = create_creative_director_agent()
        calendar_task = create_weekly_calendar_task(
            creative_director,
            week_start=self.state.week_start,
            listings=self.state.listings,
            evergreen_count=self.state.evergreen_available,
            recent_posts=self.state.recent_posts
        )

        calendar_crew = Crew(
            agents=[creative_director],
            tasks=[calendar_task],
            process=Process.sequential,
            verbose=True
        )

        result = calendar_crew.kickoff()

        # Build calendar
        calendar = self._build_calendar(result)
        self.state.calendar = calendar

        # Save calendar
        self._save_calendar(calendar)

        print(f"✅ Calendar generated: {len(calendar.posts)} posts planned")

        return {"calendar_created": True, "posts_planned": len(calendar.posts)}

    def _load_available_listings(self) -> List[dict]:
        """Load listings available for content"""
        listings_file = Path("data/listings_input.json")
        try:
            if listings_file.exists():
                with open(listings_file, "r") as f:
                    data = json.load(f)
                    return data.get("listings", [])
        except Exception:
            pass
        return []

    def _count_evergreen(self) -> int:
        """Count available evergreen posts"""
        evergreen_file = Path("data/evergreen_bank.json")
        try:
            if evergreen_file.exists():
                with open(evergreen_file, "r") as f:
                    data = json.load(f)
                    return len(data.get("posts", []))
        except Exception:
            pass
        return 0

    def _load_recent_posts(self) -> List[dict]:
        """Load recent post history"""
        history_file = Path("data/post_history.json")
        try:
            if history_file.exists():
                with open(history_file, "r") as f:
                    return json.load(f)[-14:]
        except Exception:
            pass
        return []

    def _build_calendar(self, result) -> ContentCalendar:
        """Build calendar from crew result"""
        # Create calendar structure
        week_start = self.state.week_start
        week_end = week_start + timedelta(days=6)

        # Default weekly structure
        default_schedule = [
            ("Monday", PostType.MARKET_UPDATE, "Weekly market insights"),
            ("Tuesday", PostType.JUST_LISTED, "Feature listing"),
            ("Wednesday", PostType.LIFESTYLE, "30A lifestyle"),
            ("Thursday", PostType.TESTIMONIAL, "Client testimonial"),
            ("Friday", PostType.PERSONAL, "Behind the scenes"),
            ("Saturday", PostType.NEIGHBORHOOD_SPOTLIGHT, "Community feature"),
            ("Sunday", PostType.SEASONAL, "Weekend content")
        ]

        posts = []
        current_date = week_start

        for day_name, post_type, theme in default_schedule:
            posts.append(CalendarDay(
                day_name=day_name,
                date=current_date,
                post_type=post_type,
                theme=theme,
                source="new_content",
                status="pending"
            ))
            current_date += timedelta(days=1)

        return ContentCalendar(
            week_start=week_start,
            week_end=week_end,
            posts=posts,
            notes="Auto-generated calendar. Adjust as needed based on listings and events."
        )

    def _save_calendar(self, calendar: ContentCalendar):
        """Save calendar to file"""
        filename = self.output_dir / f"week_{calendar.week_start}.json"
        with open(filename, "w") as f:
            f.write(calendar.model_dump_json(indent=2))


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def run_daily_content() -> Dict[str, Any]:
    """Run the daily content generation flow"""
    flow = InstagramContentFlow()
    return flow.kickoff()


def run_weekly_calendar(week_start: date = None) -> Dict[str, Any]:
    """Run the weekly calendar generation flow"""
    if week_start is None:
        # Default to next Monday
        today = date.today()
        days_until_monday = (7 - today.weekday()) % 7
        if days_until_monday == 0:
            days_until_monday = 7
        week_start = today + timedelta(days=days_until_monday)

    flow = WeeklyCalendarFlow()
    flow.state = CalendarState(week_start=week_start)
    return flow.kickoff()
