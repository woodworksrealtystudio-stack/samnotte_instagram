"""
Image Generation Tool using OpenAI DALL-E 3
Creates professional, Instagram-ready images for 30A real estate content
"""

from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import List, Literal, Optional
import openai
import os
import requests
from datetime import datetime
from pathlib import Path


class ImageGenerationInput(BaseModel):
    """Input schema for image generation"""
    prompt: str = Field(description="Detailed image generation prompt")
    size: Literal["1024x1024", "1792x1024", "1024x1792"] = Field(
        default="1024x1024",
        description="Image size. 1024x1024 for square (feed), 1792x1024 for landscape, 1024x1792 for portrait/reels"
    )
    quality: Literal["standard", "hd"] = Field(
        default="hd",
        description="Image quality - hd for more detailed images"
    )
    style: Literal["natural", "vivid"] = Field(
        default="natural",
        description="Style - natural for realistic, vivid for more dramatic"
    )


class ImageGenerationTool(BaseTool):
    """
    Tool for generating images using OpenAI's DALL-E 3.
    Creates professional, Instagram-ready images optimized for 30A real estate content.
    """
    name: str = "DALL-E Image Generator"
    description: str = """Generates high-quality images using OpenAI DALL-E 3.
    Creates professional, Instagram-ready images for real estate and lifestyle content.
    Optimized for 30A coastal aesthetic - turquoise waters, white sand, luxury architecture.
    Returns URL to generated image and saves locally."""
    args_schema: type[BaseModel] = ImageGenerationInput

    def __init__(self):
        super().__init__()
        self.client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        self.output_dir = Path("output/images")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _run(
        self,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "hd",
        style: str = "natural"
    ) -> str:
        """Generate an image from the provided prompt"""
        if not os.getenv("OPENAI_API_KEY"):
            return "Error: OPENAI_API_KEY not configured"

        # Enhance prompt with 30A aesthetic guidelines
        enhanced_prompt = self._enhance_prompt(prompt)

        try:
            response = self.client.images.generate(
                model="dall-e-3",
                prompt=enhanced_prompt,
                size=size,
                quality=quality,
                style=style,
                n=1
            )

            image_url = response.data[0].url
            revised_prompt = response.data[0].revised_prompt

            # Download and save the image locally
            saved_path = self._save_image(image_url)

            return f"""Image generated successfully!

URL: {image_url}
Local Path: {saved_path}

Original Prompt: {prompt[:200]}...
DALL-E Revised Prompt: {revised_prompt[:300]}...

Note: URL expires in ~1 hour. Use local path for permanent storage."""

        except openai.BadRequestError as e:
            return f"Image generation failed - content policy violation: {str(e)}"
        except openai.RateLimitError as e:
            return f"Rate limit reached. Please wait and try again: {str(e)}"
        except Exception as e:
            return f"Image generation failed: {str(e)}"

    def _enhance_prompt(self, prompt: str) -> str:
        """
        Enhance the prompt with 30A aesthetic guidelines.
        Ensures consistent brand imagery.
        """
        aesthetic_suffix = """
Style: Professional real estate photography, editorial quality.
Aesthetic: 30A Florida coastal luxury - turquoise Gulf waters, sugar-white sand,
New Urbanism architecture, warm golden hour lighting.
Mood: Aspirational, inviting, sophisticated yet relaxed.
Technical: High resolution, sharp focus, natural lighting, no text or watermarks.
"""
        return f"{prompt}\n\n{aesthetic_suffix}"

    def _save_image(self, url: str) -> str:
        """Download and save the generated image locally"""
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"generated_{timestamp}.png"
            filepath = self.output_dir / filename

            with open(filepath, "wb") as f:
                f.write(response.content)

            return str(filepath)

        except Exception as e:
            return f"Failed to save image: {str(e)}"

    def generate_batch(self, prompts: List[str], **kwargs) -> List[str]:
        """
        Generate multiple images from a list of prompts.
        Useful for carousel posts.
        """
        results = []
        for prompt in prompts:
            result = self._run(prompt, **kwargs)
            results.append(result)
        return results


class ImagePromptBuilder:
    """
    Helper class for building detailed image prompts.
    Ensures consistency with 30A brand aesthetic.
    """

    @staticmethod
    def listing_exterior(
        property_type: str,
        architectural_style: str,
        neighborhood: str,
        features: List[str]
    ) -> str:
        """Build prompt for property exterior shot"""
        features_str = ", ".join(features[:5]) if features else "beautiful landscaping"
        return f"""Professional real estate photography of a {property_type} in {neighborhood}, Florida.
Architectural style: {architectural_style}.
Key features: {features_str}.
Shot from street level showing full facade, manicured lawn, blue sky with soft clouds.
Golden hour lighting, warm tones. Editorial quality photography."""

    @staticmethod
    def listing_interior(room_type: str, style: str, features: List[str]) -> str:
        """Build prompt for interior shot"""
        features_str = ", ".join(features[:5]) if features else "elegant furnishings"
        return f"""Professional interior photography of a {room_type}.
Design style: {style} coastal elegance.
Features: {features_str}.
Natural light streaming through windows, staged with tasteful decor.
Wide angle lens, sharp focus throughout. Magazine-quality editorial shot."""

    @staticmethod
    def lifestyle_beach() -> str:
        """Build prompt for 30A beach lifestyle shot"""
        return """Stunning 30A Florida beach scene at golden hour.
Turquoise Gulf of Mexico waters, sugar-white sand, gentle waves.
Empty beach chairs facing the sunset, sea oats in foreground.
Warm, inviting atmosphere. No people. Professional landscape photography.
Colors: turquoise, gold, white, coral sunset tones."""

    @staticmethod
    def lifestyle_town(neighborhood: str) -> str:
        """Build prompt for 30A town/community shot"""
        styles = {
            "Rosemary Beach": "New Urbanism architecture, pastel buildings, cobblestone streets",
            "Alys Beach": "White Bermuda-style architecture, pristine white buildings, green shutters",
            "Seaside": "Colorful beach cottages, white picket fences, iconic pavilion",
            "WaterColor": "Modern coastal homes, pine trees, natural boardwalks"
        }
        style = styles.get(neighborhood, "charming coastal architecture, palm trees")

        return f"""Scenic view of {neighborhood}, Florida town center.
{style}.
Beautiful sunny day, blue sky, well-manicured landscaping.
Inviting streetscape that captures the community's charm.
Professional architectural photography, editorial quality."""

    @staticmethod
    def market_update_graphic() -> str:
        """Build prompt for market update visual"""
        return """Clean, modern infographic background for real estate market data.
Subtle coastal theme - soft blue gradient reminiscent of ocean.
Minimalist design with space for text overlay.
Professional, trustworthy aesthetic. No text or numbers in image.
Light, airy feel with subtle wave or sand texture."""

    @staticmethod
    def testimonial_background() -> str:
        """Build prompt for testimonial/quote card background"""
        return """Elegant background for testimonial quote card.
Soft, blurred 30A beach scene - turquoise water, white sand.
Dreamy, ethereal quality with gentle bokeh effect.
Plenty of negative space for text overlay.
Warm, golden undertones. Professional and inviting."""
