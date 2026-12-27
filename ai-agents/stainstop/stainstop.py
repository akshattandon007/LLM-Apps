#!/usr/bin/env python3
"""stainstop — AI-powered stain removal assistant.

Take a photo of a stain, get fabric-specific, step-by-step removal
instructions before it sets.

Usage:
    python stainstop.py <image_path>
    python stainstop.py --web          # Launch web interface
    python stainstop.py --list-stains  # List all supported stain types
    python stainstop.py --list-fabrics # List all supported fabric groups
"""

import argparse
import json
import os
import sys
from pathlib import Path

from knowledge_base import (
    FABRIC_GROUPS,
    detect_fabric_group,
    get_all_fabric_groups,
    get_all_stain_types,
    get_treatment,
)
from vision import identify_stain

# ── Constants ──────────────────────────────────────────────────────────────────

STAIN_TYPE_DISPLAY = {
    "red_wine": "🍷 Red Wine",
    "coffee_tea": "☕ Coffee / Tea",
    "grease_oil": "🛢️ Grease / Oil",
    "blood": "🩸 Blood",
    "ink": "🖊️ Ink",
    "grass": "🌿 Grass",
    "chocolate": "🍫 Chocolate",
    "tomato_sauce": "🍅 Tomato Sauce",
    "sweat": "💧 Sweat / Deodorant",
    "urine": "🚽 Urine / Pet Stain",
    "mud_dirt": "🏞️ Mud / Dirt",
    "berry_juice": "🫐 Berry / Fruit Juice",
    "lipstick": "💄 Lipstick",
    "wax": "🕯️ Wax",
    "paint_water": "🎨 Paint (Water-based)",
    "paint_oil": "🖌️ Paint (Oil-based)",
    "glue": "🧴 Glue",
    "unknown": "❓ Unknown / Other",
}

URGENCY_EMOJI = {
    "ASAP": "🔴",
    "Immediate": "🔴",
    "Within": "🟡",
    "Treat": "🟡",
    "Pre-treat": "🟢",
    "Cold": "🟡",
    "Professional": "🔵",
}


# ── Output Formatting ──────────────────────────────────────────────────────────


def format_treatment(treatment: dict, stain_display: str, fabric_display: str) -> str:
    """Format a treatment protocol into a readable string."""
    lines = []
    lines.extend(
        (
            "╔═══ StainsTop — Treatment Protocol ═══╗",
            "",
            f"  🧴 Stain:  {stain_display}",
            f"  👕 Fabric: {fabric_display}",
            "",
        )
    )

    urgency = treatment.get("urgency", "Treat before washing")
    # Determine emoji for urgency
    urgency_emoji = "🟡"
    for key, emoji in URGENCY_EMOJI.items():
        if urgency.lower().startswith(key.lower()):
            urgency_emoji = emoji
            break

    lines.extend((f"  ⏰ Urgency: {urgency_emoji} {urgency}", ""))

    sections = [
        ("🚨 Immediate Action", "immediate"),
        ("🧪 Pre-treatment", "pretreatment"),
        ("🧺 Washing", "wash"),
        ("🌬️ Drying", "dry"),
    ]

    for title, key in sections:
        if treatment.get(key):
            lines.append(f"  ── {title} ──")
            # Wrap text at ~70 chars
            text = treatment[key]
            lines.extend((f"  {text}", ""))

    if treatment.get("warnings"):
        lines.extend(("  ⚠️  Warnings", f"  {treatment['warnings']}", ""))

    if treatment.get("alternative"):
        lines.extend(("  💡 Alternative Method", f"  {treatment['alternative']}", ""))

    lines.append(f"╚{'═' * 36}╝")
    return "\n".join(lines)


def format_compact_treatment(
    treatment: dict, stain_display: str, fabric_display: str
) -> str:
    """Compact one-line-per-section format for quick reading."""
    lines = []
    lines.extend(
        (
            f"── {stain_display} on {fabric_display} ──",
            f"⏰ {treatment.get('urgency', '')}",
            f"🚨 {treatment.get('immediate', '')}",
            f"🧪 {treatment.get('pretreatment', '')}",
            f"🧺 {treatment.get('wash', '')}",
            f"🌬️ {treatment.get('dry', '')}",
        )
    )
    if treatment.get("warnings"):
        lines.append(f"⚠️  {treatment['warnings']}")
    if treatment.get("alternative"):
        lines.append(f"💡 Alt: {treatment['alternative']}")
    return "\n".join(lines)


# ── Interactive Mode ───────────────────────────────────────────────────────────


def interactive_mode():
    """Run stainstop in interactive terminal mode."""
    print("🧹 StainsTop — AI Stain Removal Assistant")
    print("=" * 40)
    print()

    image_path = (
        input("📸 Drag & drop a photo of the stain (or path): ")
        .strip()
        .strip("'\"")
        .strip()
    )

    if not image_path:
        print("No image provided. Running in manual mode.")
        return manual_mode()

    if not os.path.isfile(image_path):
        print(f"File not found: {image_path}")
        print("Falling back to manual mode.")
        return manual_mode()

    print("\n🔍 Analyzing stain with AI vision...")
    try:
        result = identify_stain(image_path)
        stain_type = result.get("stain_type", "unknown")
        fabric_desc = result.get("fabric_description", "unknown fabric")
        confidence = result.get("confidence", "low")
        model_used = result.get("model", "unknown")

        print(f"\n  AI Analysis (via {model_used}):")
        print(f"  Stain:  {STAIN_TYPE_DISPLAY.get(stain_type, stain_type)}")
        print(f"  Fabric: {fabric_desc}")
        print(f"  Confidence: {confidence}")
        if result.get("reasoning"):
            print(f"  Why:    {result['reasoning']}")

        # Detect fabric group from the description
        fabric_group = detect_fabric_group(fabric_desc)
        if not fabric_group:
            print("\n⚠️  Could not determine fabric group from description.")
            fabric_group = prompt_fabric_group()

        fabric_name = FABRIC_GROUPS.get(fabric_group, {}).get("name", fabric_group)

        treatment = get_treatment(stain_type, fabric_group)
        if treatment:
            print()
            print(
                format_treatment(
                    treatment,
                    STAIN_TYPE_DISPLAY.get(stain_type, stain_type),
                    fabric_name,
                )
            )
        else:
            print(
                f"\n⚠️  No specific treatment found for {stain_type} on {fabric_name}."
            )
            print("   Try one of the supported stain types with --list-stains.")

    except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
        print(f"\n❌ AI analysis failed: {e}")
        print("Falling back to manual mode.")
        manual_mode()


def manual_mode():
    """Manual stain selection mode."""
    print("\n📋 Manual Stain Selection")
    print("-" * 30)

    # Show stain types
    stain_types = get_all_stain_types()
    print("\nSelect the stain type:")
    for i, st in enumerate(stain_types, 1):
        display = STAIN_TYPE_DISPLAY.get(st, st.replace("_", " ").title())
        print(f"  {i}. {display}")
    print(f"  {len(stain_types) + 1}. Unknown / Other")

    try:
        choice = int(input("\nEnter number: ").strip())
        if 1 <= choice <= len(stain_types):
            stain_type = stain_types[choice - 1]
        else:
            stain_type = "unknown"
    except (ValueError, IndexError):
        stain_type = "unknown"

    stain_display = STAIN_TYPE_DISPLAY.get(
        stain_type, stain_type.replace("_", " ").title()
    )

    # Fabric group
    fabric_group = prompt_fabric_group()
    fabric_name = FABRIC_GROUPS.get(fabric_group, {}).get("name", fabric_group)

    treatment = get_treatment(stain_type, fabric_group)
    if treatment:
        print()
        print(format_treatment(treatment, stain_display, fabric_name))
    else:
        print("\n⚠️  No treatment found for this combination.")


def prompt_fabric_group() -> str:
    """Prompt user to select a fabric group."""
    groups = get_all_fabric_groups()
    group_keys = list(groups.keys())

    print("\nSelect the fabric type:")
    for i, (key, name) in enumerate(groups.items(), 1):
        traits = FABRIC_GROUPS[key]["traits"]
        trait_str = ", ".join(traits[:3])
        print(f"  {i}. {name} ({trait_str})")
    print(f"  {len(groups) + 1}. Not sure / Other")

    try:
        choice = int(input("\nEnter number: ").strip())
        if 1 <= choice <= len(group_keys):
            return group_keys[choice - 1]
    except (ValueError, IndexError):
        pass

    return "cotton_linen"


# ── Web Interface ──────────────────────────────────────────────────────────────


def web_mode():
    """Launch a simple web interface using Gradio."""
    try:
        import gradio as gr
    except ImportError:
        print("Gradio not installed. Install with: pip install gradio")
        print("Falling back to CLI mode.")
        return

    def process_image(image, fabric_override, stain_override):
        """Process an uploaded image and return treatment."""
        if image is None:
            return "Please upload an image.", "", ""

        # Save uploaded image to temp file
        import tempfile

        from PIL import Image

        tmp_dir = Path(tempfile.gettempdir()) / "stainstop"
        tmp_dir.mkdir(exist_ok=True)
        tmp_path = tmp_dir / "upload.jpg"

        if isinstance(image, str):
            # It's a file path
            img = Image.open(image)
            img.save(tmp_path)
        else:
            # It's a numpy array (Gradio image)
            img = Image.fromarray(image)
            img.save(tmp_path)

        # Analyze
        try:
            result = identify_stain(str(tmp_path))
        except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
            return f"❌ Analysis failed: {e}", "", ""

        stain_type = stain_override or result.get("stain_type", "unknown")
        fabric_desc = result.get("fabric_description", "unknown")

        # Override fabric if user specified
        if fabric_override:
            fabric_desc = fabric_override

        fabric_group = detect_fabric_group(fabric_desc)
        if not fabric_group:
            fabric_group = "cotton_linen"

        fabric_name = FABRIC_GROUPS.get(fabric_group, {}).get("name", fabric_group)

        # AI analysis summary
        ai_summary = (
            f"**AI Analysis:**\n"
            f"- Stain: {STAIN_TYPE_DISPLAY.get(stain_type, stain_type)}\n"
            f"- Fabric: {fabric_desc}\n"
            f"- Confidence: {result.get('confidence', 'N/A')}\n"
            f"- Model: {result.get('model', 'N/A')}\n"
            f"- Matched fabric group: {fabric_name}"
        )

        treatment = get_treatment(stain_type, fabric_group)
        if treatment:
            instructions = format_compact_treatment(
                treatment,
                STAIN_TYPE_DISPLAY.get(stain_type, stain_type),
                fabric_name,
            )
        else:
            instructions = "⚠️ No treatment found for this combination."

        return (
            ai_summary,
            instructions,
            f"Stain type: {stain_type} | Fabric group: {fabric_group}",
        )

    # Build the Gradio interface
    [""] + get_all_stain_types()
    stain_display_list = [""] + [
        STAIN_TYPE_DISPLAY.get(st, st) for st in get_all_stain_types()
    ]

    with gr.Blocks(title="StainsTop", theme=gr.themes.Soft()) as demo:
        gr.Markdown("# 🧹 StainsTop")
        gr.Markdown(
            "Upload a photo of a stain and get step-by-step removal instructions."
        )

        with gr.Row():  # nosec
            with gr.Column():
                image_input = gr.Image(
                    label="Upload Stain Photo", type="pil", height=400
                )
                fabric_input = gr.Textbox(
                    label="Fabric Description (optional override)",
                    placeholder="e.g., white cotton t-shirt, leather couch",
                )
                stain_dropdown = gr.Dropdown(
                    choices=stain_display_list,
                    label="Stain Type Override (optional)",
                    info="Let AI auto-detect, or select manually",
                )
                submit_btn = gr.Button("🔍 Analyze Stain", variant="primary", size="lg")

            with gr.Column():
                ai_output = gr.Markdown(label="AI Analysis")
                instructions_output = gr.Textbox(
                    label="Treatment Instructions",
                    lines=15,
                    max_lines=30,
                )
                debug_output = gr.Textbox(label="Debug Info", visible=False)

        submit_btn.click(
            fn=process_image,
            inputs=[image_input, fabric_input, stain_dropdown],
            outputs=[ai_output, instructions_output, debug_output],
        )

    print("🌐 Starting StainsTop web interface...")
    demo.launch(server_name="0.0.0.0", server_port=7860, share=False)


# ── CLI Entry Point ────────────────────────────────────────────────────────────


def list_stains():
    """Print all supported stain types."""
    print("Supported Stain Types:")
    print("-" * 40)
    for st in get_all_stain_types():
        display = STAIN_TYPE_DISPLAY.get(st, st.replace("_", " ").title())
        print(f"  {display}")
    print()
    print("The AI vision system can identify these from a photo.")


def list_fabrics():
    """Print all supported fabric groups."""
    print("Supported Fabric Groups:")
    print("-" * 40)
    for key, name in get_all_fabric_groups().items():
        traits = FABRIC_GROUPS[key]["traits"]
        print(f"  {name}")
        print(f"    Traits: {', '.join(traits)}")
    print()
    print("The AI detects fabric type from the photo description.")


def main():
    parser = argparse.ArgumentParser(
        description="🧹 StainsTop — AI-powered stain removal assistant",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python stainstop.py ~/photos/stain.jpg    # Analyze photo
  python stainstop.py --web                  # Launch web UI
  python stainstop.py --list-stains          # Show all stain types
  python stainstop.py --manual               # Manual selection mode
        """,
    )
    parser.add_argument("image", nargs="?", help="Path to image of the stain")
    parser.add_argument("--web", action="store_true", help="Launch web interface")
    parser.add_argument("--manual", action="store_true", help="Manual stain selection")
    parser.add_argument(
        "--list-stains", action="store_true", help="List supported stain types"
    )
    parser.add_argument(
        "--list-fabrics", action="store_true", help="List supported fabric groups"
    )
    parser.add_argument(
        "--provider",
        choices=["openai", "anthropic", "auto"],
        default="auto",
        help="Vision provider (default: auto)",
    )
    parser.add_argument("--json", action="store_true", help="Output treatment as JSON")
    parser.add_argument("--compact", action="store_true", help="Compact output format")

    args = parser.parse_args()

    if args.list_stains:
        list_stains()
        return

    if args.list_fabrics:
        list_fabrics()
        return

    if args.web:
        web_mode()
        return

    if args.manual:
        manual_mode()
        return

    if args.image:
        # Direct mode — analyze the provided image
        image_path = args.image
        if not os.path.isfile(image_path):
            print(f"❌ File not found: {image_path}")
            sys.exit(1)

        print("🔍 Analyzing stain with AI vision...")
        try:
            result = identify_stain(image_path, provider=args.provider)
        except Exception as e:  # ruff: ignore[catch-exception-or-base-exception]  # noqa: BLE001
            print(f"❌ Analysis failed: {e}")
            print(
                "Tip: Make sure your API keys are set (OPENAI_API_KEY or ANTHROPIC_API_KEY)"
            )
            sys.exit(1)

        stain_type = result.get("stain_type", "unknown")
        fabric_desc = result.get("fabric_description", "unknown")

        fabric_group = detect_fabric_group(fabric_desc)
        if not fabric_group:
            print(
                "\n⚠️  Could not auto-detect fabric group. Using cotton_linen as default."
            )
            fabric_group = "cotton_linen"

        fabric_name = FABRIC_GROUPS.get(fabric_group, {}).get("name", fabric_group)
        stain_display = STAIN_TYPE_DISPLAY.get(
            stain_type, stain_type.replace("_", " ").title()
        )

        treatment = get_treatment(stain_type, fabric_group)

        if args.json:
            output = {
                "stain_type": stain_type,
                "stain_display": stain_display,
                "fabric_description": fabric_desc,
                "fabric_group": fabric_group,
                "fabric_display": fabric_name,
                "ai_analysis": {
                    "confidence": result.get("confidence"),
                    "reasoning": result.get("reasoning"),
                    "model": result.get("model"),
                },
                "treatment": treatment,
            }
            print(json.dumps(output, indent=2))
        elif args.compact:
            print(f"── {stain_display} on {fabric_name} ──")
            print(f"AI: {result.get('reasoning', '')} [{result.get('confidence', '')}]")
            if treatment:
                print(format_compact_treatment(treatment, stain_display, fabric_name))
            else:
                print("⚠️  No treatment found.")
        else:
            # Show AI analysis summary
            print(f"\n  🤖 AI Analysis ({result.get('model', 'vision')}):")
            print(f"  🧴 Stain: {stain_display}")
            print(f"  👕 Fabric: {fabric_desc}")
            print(f"  📊 Confidence: {result.get('confidence', 'N/A')}")
            if result.get("reasoning"):
                print(f"  💬 {result['reasoning']}")
            print()

            if treatment:
                print(format_treatment(treatment, stain_display, fabric_name))
            else:
                print(f"⚠️  No treatment found for {stain_type} on {fabric_group}.")
                print("   Try --list-stains to see supported types.")
    else:
        # No arguments — interactive mode
        interactive_mode()


if __name__ == "__main__":
    main()
