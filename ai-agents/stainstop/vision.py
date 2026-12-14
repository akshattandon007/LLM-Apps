"""
Vision module for stainstop.
Uses an LLM with vision to identify stain type and fabric from a photo.
Supports OpenAI (GPT-4o) and Anthropic (Claude) APIs.
"""

import os
import base64
from pathlib import Path


def _encode_image(image_path: str) -> str:
    """Read an image file and return a base64-encoded string."""
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    
    # Determine MIME type
    ext = path.suffix.lower()
    mime_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }
    mime = mime_map.get(ext, "image/jpeg")
    
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    
    return f"data:{mime};base64,{data}"


def identify_stain_openai(image_path: str, api_key: str | None = None) -> dict:
    """Use OpenAI GPT-4o to identify stain and fabric from an image.
    
    Returns:
        dict with keys: stain_type, fabric_type, stain_description, fabric_description, confidence
    """
    api_key = api_key or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OpenAI API key required. Set OPENAI_API_KEY environment variable.")
    
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("openai package not installed. Run: pip install openai")
    
    client = OpenAI(api_key=api_key)
    image_data_url = _encode_image(image_path)
    
    prompt = """You are a stain-removal expert analyzing a photo of a stained fabric.
Look at the image carefully and identify:

1. STAIN_TYPE — What caused the stain? Choose the best match from:
   red_wine, coffee_tea, grease_oil, blood, ink, grass, chocolate, 
   tomato_sauce, sweat, urine, mud_dirt, berry_juice, lipstick, wax, 
   paint_water, paint_oil, glue, unknown

2. FABRIC_TYPE — What fabric is the stain on? Describe the material (e.g., 
   "white cotton t-shirt", "blue denim jeans", "wool sweater", "silk blouse", 
   "polyester blend", "leather couch", "beige carpet", "unknown")

Respond ONLY in this JSON format (no other text):
{
  "stain_type": "one_of_the_above",
  "stain_description": "brief description of what you see (color, size, shape, freshness)",
  "fabric_description": "detailed description of the fabric",
  "confidence": "high/medium/low",
  "reasoning": "one sentence explaining your identification"
}
"""
    
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": image_data_url, "detail": "high"},
                    },
                ],
            }
        ],
        max_tokens=500,
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    
    import json
    result = json.loads(response.choices[0].message.content)
    result["model"] = "gpt-4o"
    return result


def identify_stain_anthropic(image_path: str, api_key: str | None = None) -> dict:
    """Use Anthropic Claude to identify stain and fabric from an image.
    
    Returns:
        dict with keys: stain_type, fabric_type, stain_description, fabric_description, confidence
    """
    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("Anthropic API key required. Set ANTHROPIC_API_KEY environment variable.")
    
    try:
        import anthropic
    except ImportError:
        raise ImportError("anthropic package not installed. Run: pip install anthropic")
    
    client = anthropic.Anthropic(api_key=api_key)
    
    path = Path(image_path)
    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    
    # Read image as base64 for Anthropic
    with open(path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode("utf-8")
    
    ext = path.suffix.lower()
    media_type_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }
    media_type = media_type_map.get(ext, "image/jpeg")
    
    prompt = """You are a stain-removal expert analyzing a photo of a stained fabric.
Look at the image carefully and identify:

1. STAIN_TYPE — What caused the stain? Choose the best match from:
   red_wine, coffee_tea, grease_oil, blood, ink, grass, chocolate, 
   tomato_sauce, sweat, urine, mud_dirt, berry_juice, lipstick, wax, 
   paint_water, paint_oil, glue, unknown

2. FABRIC_TYPE — What fabric is the stain on? Describe the material.

Respond ONLY in this JSON format (no other text):
{
  "stain_type": "one_of_the_above",
  "stain_description": "brief description of what you see (color, size, shape, freshness)",
  "fabric_description": "detailed description of the fabric",
  "confidence": "high/medium/low",
  "reasoning": "one sentence explaining your identification"
}"""
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=500,
        temperature=0.2,
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": media_type,
                            "data": image_data,
                        },
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    )
    
    import json
    # Claude returns text content blocks
    text_content = ""
    for block in response.content:
        if hasattr(block, "text"):
            text_content = block.text
            break
        elif hasattr(block, "type") and block.type == "text":
            text_content = block.text
            break
    
    result = json.loads(text_content)
    result["model"] = "claude-sonnet-4-20250514"
    return result


def identify_stain(image_path: str, provider: str = "auto") -> dict:
    """Identify stain from an image using the best available provider.
    
    Args:
        image_path: Path to the image file
        provider: 'openai', 'anthropic', or 'auto' (try openai first, fallback to anthropic)
    
    Returns:
        dict with stain_type, fabric_description, etc.
    """
    if provider == "openai":
        return identify_stain_openai(image_path)
    elif provider == "anthropic":
        return identify_stain_anthropic(image_path)
    else:
        # Auto: try OpenAI first
        if os.environ.get("OPENAI_API_KEY"):
            try:
                return identify_stain_openai(image_path)
            except Exception as e:
                print(f"OpenAI failed ({e}), trying Anthropic...")
                if os.environ.get("ANTHROPIC_API_KEY"):
                    return identify_stain_anthropic(image_path)
                raise
        elif os.environ.get("ANTHROPIC_API_KEY"):
            return identify_stain_anthropic(image_path)
        else:
            raise ValueError(
                "No API key found. Set OPENAI_API_KEY or ANTHROPIC_API_KEY environment variable."
            )
