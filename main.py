#!/usr/bin/env python3
"""
Sam Notte Instagram Agent - Main Entry Point
Autonomous Instagram content creation for 30A luxury real estate

Usage:
    python main.py                    # Run daily content generation
    python main.py --mode daily       # Same as above
    python main.py --mode calendar    # Generate weekly calendar
    python main.py --mode test        # Test configuration
    python main.py --mode refresh     # Refresh Instagram token
    python main.py --mode example     # Generate 7-day example output
"""

import os
import sys
import json
import logging
import argparse
from datetime import datetime, date, timedelta
from pathlib import Path

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Setup logging
def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """Configure logging for the agent"""
    log_dir = Path("output/logs")
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / f"agent_{datetime.now().strftime('%Y%m%d')}.log"

    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout)
        ]
    )

    return logging.getLogger("SamNotteAgent")


logger = setup_logging(os.getenv("LOG_LEVEL", "INFO"))


def print_banner():
    """Print startup banner"""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   🏠 SAM NOTTE INSTAGRAM AGENT 🌊                             ║
║   Autonomous Content Creation for 30A Luxury Real Estate      ║
║                                                               ║
║   The Gardner Group | Rosemary Beach, FL                      ║
║   Contact: (850) 502-7891 | samnotte30a@gmail.com            ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
"""
    print(banner)


def validate_environment() -> bool:
    """Validate all required environment variables"""
    required = {
        "OPENAI_API_KEY": "OpenAI API for image generation and LLM"
    }

    optional = {
        "INSTAGRAM_ACCESS_TOKEN": "Instagram Graph API posting",
        "INSTAGRAM_ACCOUNT_ID": "Instagram Business Account ID",
        "GOOGLE_SHEET_ID": "Google Sheets listing management",
        "GOOGLE_CREDENTIALS_PATH": "Google service account credentials"
    }

    print("\n🔧 Checking Configuration...\n")

    all_valid = True

    # Check required
    print("REQUIRED:")
    for var, desc in required.items():
        value = os.getenv(var)
        if value:
            print(f"  ✅ {var}: Configured")
        else:
            print(f"  ❌ {var}: MISSING - {desc}")
            all_valid = False

    # Check optional
    print("\nOPTIONAL:")
    for var, desc in optional.items():
        value = os.getenv(var)
        if value:
            print(f"  ✅ {var}: Configured")
        else:
            print(f"  ⚠️  {var}: Not set - {desc}")

    # Check data directories
    print("\nDIRECTORIES:")
    dirs_to_check = ["data", "output/posts", "output/calendar", "output/logs"]
    for dir_path in dirs_to_check:
        path = Path(dir_path)
        if path.exists():
            print(f"  ✅ {dir_path}/")
        else:
            path.mkdir(parents=True, exist_ok=True)
            print(f"  📁 {dir_path}/ (created)")

    print()
    return all_valid


def run_daily_content():
    """Generate one post for today"""
    logger.info("Starting daily content generation")
    print("\n🚀 Running Daily Content Generation...\n")

    try:
        from flows import InstagramContentFlow
        flow = InstagramContentFlow()
        result = flow.kickoff()

        logger.info(f"Daily content complete: {result}")
        print(f"\n✅ Daily content generation complete!")
        print(f"   Post ID: {result.get('post_id', 'N/A')}")
        print(f"   Status: {result.get('status', 'N/A')}")
        print(f"   Check: output/posts/ for the generated content")

        return result

    except Exception as e:
        logger.error(f"Daily content generation failed: {str(e)}", exc_info=True)
        print(f"\n❌ Error: {str(e)}")
        raise


def run_weekly_calendar():
    """Generate weekly content calendar"""
    logger.info("Starting weekly calendar generation")
    print("\n📅 Generating Weekly Content Calendar...\n")

    try:
        from flows import run_weekly_calendar
        result = run_weekly_calendar()

        logger.info(f"Weekly calendar complete: {result}")
        print(f"\n✅ Weekly calendar generated!")
        print(f"   Check: output/calendar/ for the calendar")

        return result

    except Exception as e:
        logger.error(f"Weekly calendar generation failed: {str(e)}", exc_info=True)
        print(f"\n❌ Error: {str(e)}")
        raise


def refresh_instagram_token():
    """Refresh Instagram access token"""
    logger.info("Refreshing Instagram token")
    print("\n🔄 Refreshing Instagram Access Token...\n")

    try:
        from tools import InstagramTool
        tool = InstagramTool()
        result = tool.refresh_token()

        logger.info(f"Token refresh: {result}")
        print(f"\n{result}")

    except Exception as e:
        logger.error(f"Token refresh failed: {str(e)}")
        print(f"\n❌ Error: {str(e)}")


def generate_example_output():
    """Generate 7 days of example posts"""
    print("\n📝 Generating 7-Day Example Output...\n")

    examples_dir = Path("output/examples")
    examples_dir.mkdir(parents=True, exist_ok=True)

    # Define 7 days of varied content
    example_posts = [
        {
            "day": "Monday",
            "post_type": "market_update",
            "caption": """30A Market Update 📊

The numbers are in, and here's what you need to know about our luxury coastal market this month...

📈 Median list price on 30A: $2.1M (up 8% YoY)
🏠 Active inventory: 245 homes (down 12% from last year)
⏱️ Average days on market: 58 days

What does this mean for you?

BUYERS: Limited inventory means competition is real. If you find your dream 30A home, be ready to move. I'm seeing multiple offers on well-priced properties.

SELLERS: It's still a strong seller's market, especially for move-in ready homes in prime locations. Now is an excellent time to list.

The 30A lifestyle continues to attract discerning buyers from across the country. Our combination of pristine beaches, world-class dining, and unique communities is simply unmatched.

Questions about buying or selling on 30A? I'm always happy to chat. DM me or call/text (850) 502-7891 📱

#30ARealEstate #MarketUpdate #FloridaRealEstate #LuxuryHomes #RosemaryBeach #AlysBeach #GulfCoast #BeachLife #RealEstateMarket #30A #CoastalLiving #InletBeach #Seacrest #SamNotte30A #TheGardnerGroup #RealEstateAgent #FloridaHomes #BeachHouse #LuxuryLifestyle #WaltonCounty""",
            "image_prompt": "Clean modern infographic background with subtle coastal theme, soft blue gradient reminiscent of ocean waves, minimalist design with negative space for text overlay, professional trustworthy aesthetic, no text or numbers in image, light airy feel"
        },
        {
            "day": "Tuesday",
            "post_type": "just_listed",
            "caption": """Just listed in Rosemary Beach! 🏠✨

This is the one you've been waiting for.

Steps from the sugar-white sand, this stunning 4-bedroom coastal retreat offers everything that makes 30A living special. Wake up to Gulf views from the primary suite, enjoy your morning coffee on the private balcony, and walk to world-class dining at The Pearl or Pescado.

What I love about this home:
🌊 Gulf views from main living area
🏊 Private heated pool
🚶 3-minute walk to the beach
👨‍🍳 Chef's kitchen with top-tier appliances
🏛️ Classic Rosemary Beach architecture

📍 123 Rosemary Way, Rosemary Beach
💰 $2,450,000
🛏️ 4 Beds | 4.5 Baths | 3,200 SF

This home also has proven vacation rental history for investors, or it's ready to be your forever 30A retreat.

Want to see it? DM me or call/text (850) 502-7891. I'd love to show you what makes this one special 🌅

#JustListed #RosemaryBeach #30ARealEstate #LuxuryHomes #FloridaRealEstate #GulfCoast #BeachHouse #CoastalLiving #30A #BeachLife #LuxuryRealEstate #FloridaHomes #VacationHome #InvestmentProperty #NewListing #SamNotte30A #TheGardnerGroup #WaltonCounty #DestinFL #GulfViews""",
            "image_prompt": "Professional real estate photography of a luxury coastal home exterior in Rosemary Beach Florida, New Urbanism architecture, pastel colored building with white trim, palm trees, blue sky, golden hour lighting, editorial quality, no people"
        },
        {
            "day": "Wednesday",
            "post_type": "lifestyle",
            "caption": """This is why people move to 30A 🌅

Caught this sunset from Rosemary Beach last night, and it stopped me in my tracks. After all my summers here as a kid at my grandparents' place in Inlet Beach, these moments still take my breath away.

There's something about watching the sun dip below the Gulf, the sky turning shades of coral and gold, the sound of gentle waves... it never gets old.

I get to help people find their own version of this. Their own sunset spot. Their own beach they can walk to barefoot. Their own piece of 30A magic.

If you've been dreaming about making 30A home – even just for a few weeks a year – I'd love to help make it happen.

What's your favorite 30A sunset spot? Drop it below 👇

#30ALife #GulfCoastSunset #CoastalLiving #RosemaryBeach #30A #BeachLife #FloridaSunset #GulfCoast #BeachHouse #30ARealEstate #SamNotte30A #TheGardnerGroup #FloridaLiving #LuxuryLifestyle #BeachVibes #SunsetLovers #30ALifestyle #WaltonCounty""",
            "image_prompt": "Stunning sunset over the Gulf of Mexico from 30A Florida beach, turquoise water transitioning to coral and gold sky, sugar white sand in foreground, silhouette of sea oats, no people, professional landscape photography, golden hour, dramatic sky colors"
        },
        {
            "day": "Thursday",
            "post_type": "sold",
            "caption": """SOLD! 🎉🔑

Another beautiful home finds its new owners!

Congratulations to my amazing buyers on closing this stunning Alys Beach property. From our first conversation about what they were looking for, to walking through this home and seeing their faces light up, to handing over the keys today – this is why I do what I do.

Alys Beach is such a special community. The architecture, the privacy, the pristine beaches... there's truly nothing else like it on 30A.

To my clients: Thank you for trusting me with this journey. Welcome to 30A! 🌊

If you're thinking about buying or selling on 30A, let's talk. Whether you're searching for your dream home or ready to make a move, I'm here to help.

DM me or call/text (850) 502-7891

#JustSold #AlysBeach #30ARealEstate #ClosingDay #NewHomeowners #LuxuryRealEstate #FloridaRealEstate #30A #GulfCoast #BeachLife #Sold #RealEstateAgent #SamNotte30A #TheGardnerGroup #DreamHome #CoastalLiving #WaltonCounty""",
            "image_prompt": "Elegant Alys Beach Florida home exterior, white Bermuda-style architecture, pristine white building with green shutters, manicured landscaping, blue sky, professional real estate photography, no people, luxury coastal community"
        },
        {
            "day": "Friday",
            "post_type": "personal",
            "caption": """A little Friday reflection 🇺🇸

Four years on the USS Gerald R. Ford taught me a lot about service, discipline, and taking care of people.

As a Navy NCO, I learned that leadership isn't about titles – it's about showing up for your team, communicating clearly, and doing what you say you're going to do. Every single time.

I bring that same approach to real estate.

When I tell you I'll research every comparable sale, I do it. When I say I'll be there for the inspection, I'm there. When I commit to getting you the best deal possible, that's not just talk.

The military taught me that trust is earned through actions, not words. That's how I run my business, and it's why my clients know they can count on me.

Grateful for those years of service, and grateful to serve my clients on 30A every day.

Happy Friday, everyone! What lessons from your past shape how you work today? 👇

#VeteranOwned #NavyVeteran #USSGeraldRFord #ServiceFirst #30ARealEstate #RealEstateAgent #GratitudeFriday #SamNotte30A #TheGardnerGroup #VeteranRealtor #FloridaRealEstate #30A""",
            "image_prompt": "Peaceful morning scene at 30A Florida beach, calm turquoise Gulf waters, empty beach at sunrise, soft golden light, reflective mood, professional photography, no people, serene coastal atmosphere"
        },
        {
            "day": "Saturday",
            "post_type": "neighborhood_spotlight",
            "caption": """Neighborhood Spotlight: Seacrest Beach 🏖️

If you're looking for the perfect blend of family-friendly vibes and luxury coastal living, let me introduce you to Seacrest.

What makes Seacrest special:

🏊 THREE incredible community pools (including the famous lagoon pool)
🚴 Bike-friendly streets throughout
🏖️ Private beach access with seasonal service
🍽️ Great dining at Café Thirty-A nearby
💰 Strong vacation rental potential
🏗️ Mix of architectural styles to suit every taste

Seacrest has grown significantly over the past few years, but it still maintains that neighborhood feel. Kids playing in the streets, neighbors waving hello, golf carts heading to the beach...

Price point? You'll find homes ranging from $1.2M to $3M+, depending on proximity to the beach and size.

I love showing Seacrest to buyers who want the 30A lifestyle without the Rosemary Beach price tag. It's honestly one of the best values on the corridor right now.

Want a tour? Let's go! DM me or call/text (850) 502-7891

#SeacrestBeach #30A #NeighborhoodSpotlight #30ARealEstate #FloridaRealEstate #CoastalLiving #BeachLife #GulfCoast #FamilyFriendly #VacationRental #SamNotte30A #TheGardnerGroup #BeachHouse #WaltonCounty""",
            "image_prompt": "Scenic view of Seacrest Beach Florida community, coastal contemporary homes, palm trees, community pool area, blue sky, inviting neighborhood atmosphere, professional real estate photography, no people"
        },
        {
            "day": "Sunday",
            "post_type": "buyer_tips",
            "caption": """Sunday real estate tip: 5 questions to ask before buying on 30A 📋

Thinking about making 30A your next home (or vacation home)? Here's what every smart buyer should know:

1️⃣ What's the flood zone?
30A has various zones. This affects insurance costs AND peace of mind. Always check the FEMA map.

2️⃣ What are the HOA fees and rules?
They vary wildly. Some communities are $500/month, others $3,000+. Know what you're getting into.

3️⃣ What's the rental potential?
If you plan to rent, ask about rental history, management options, and any community restrictions.

4️⃣ How far is the beach access?
"Near the beach" can mean different things. I always walk it with my buyers.

5️⃣ What's included?
Furniture? Golf cart? Kayaks? In vacation markets, this matters more than you'd think.

Buying on 30A is different from buying anywhere else. You need someone who knows these communities inside and out.

Save this post for when you're ready to start your search! And DM me anytime with questions 💬

#BuyerTips #30ARealEstate #RealEstateTips #FirstTimeBuyer #FloridaRealEstate #30A #CoastalLiving #BeachHouse #LuxuryHomes #VacationHome #InvestmentProperty #SamNotte30A #TheGardnerGroup #HomeBuying""",
            "image_prompt": "Clean, bright image of a luxury beach house entrance on 30A Florida, welcoming front door with coastal decor, palm plants, professional real estate photography, no people, inviting atmosphere"
        }
    ]

    # Save examples
    for i, post in enumerate(example_posts, 1):
        filename = examples_dir / f"day_{i}_{post['day'].lower()}_{post['post_type']}.json"

        example_data = {
            "day": post["day"],
            "post_type": post["post_type"],
            "caption": post["caption"],
            "image_prompt": post["image_prompt"],
            "location_tag": "30A, Florida",
            "generated_at": datetime.now().isoformat()
        }

        with open(filename, "w") as f:
            json.dump(example_data, f, indent=2)

        print(f"  ✅ Day {i} ({post['day']}): {post['post_type']}")

    print(f"\n✅ 7-day example output saved to: {examples_dir}/")
    print("\nThese examples demonstrate the variety and voice of Sam Notte's Instagram content.")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Sam Notte Instagram Agent - Autonomous content creation for 30A luxury real estate",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    python main.py                    Run daily content generation
    python main.py --mode daily       Same as above
    python main.py --mode calendar    Generate weekly calendar
    python main.py --mode test        Test configuration
    python main.py --mode example     Generate 7-day example output

Environment Variables:
    OPENAI_API_KEY              Required for LLM and image generation
    INSTAGRAM_ACCESS_TOKEN      Optional for direct posting
    INSTAGRAM_ACCOUNT_ID        Optional for direct posting
    GOOGLE_SHEET_ID             Optional for Google Sheets integration
    PUBLISH_MODE                draft (default), immediate, or scheduled
    LOG_LEVEL                   DEBUG, INFO (default), WARNING, ERROR
        """
    )

    parser.add_argument(
        "--mode",
        choices=["daily", "calendar", "test", "refresh", "example"],
        default="daily",
        help="Operation mode (default: daily)"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )

    args = parser.parse_args()

    # Print banner
    print_banner()

    # Log startup
    logger.info(f"Starting agent in {args.mode} mode")

    # Execute based on mode
    if args.mode == "test":
        is_valid = validate_environment()
        if is_valid:
            print("✅ Configuration valid! Ready to run.")
        else:
            print("❌ Please configure missing required variables.")
            sys.exit(1)

    elif args.mode == "daily":
        if not validate_environment():
            print("\n⚠️  Some configuration missing. Proceeding anyway...\n")
        run_daily_content()

    elif args.mode == "calendar":
        run_weekly_calendar()

    elif args.mode == "refresh":
        refresh_instagram_token()

    elif args.mode == "example":
        generate_example_output()


if __name__ == "__main__":
    main()
