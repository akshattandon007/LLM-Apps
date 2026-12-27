#!/usr/bin/env python3
"""BarcodeLookup — Look up grocery/consumer product info from barcodes
using the Open Food Facts API. No API key required, completely free.

Usage:
    barcodelookup 5901234123457
    barcodelookup --compare 5901234123457 4001234567890
    barcodelookup --json 5901234123457
    barcodelookup --cache-clear
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

# ── Configuration ──────────────────────────────────────────────────────────

OPENFOODFACTS_API = "https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
USER_AGENT = "BarcodeLookup/1.0 (LLM-Apps utility; contact@example.com)"
CACHE_DIR = os.path.expanduser("~/.cache/barcodelookup")
CACHE_TTL = 86400  # 24 hours

# ── Data Model ──────────────────────────────────────────────────────────────


class Product:
    """Represents a product looked up from Open Food Facts."""

    def __init__(self, barcode: str, data: dict):
        self.barcode = barcode
        product = data.get("product", {}) or {}
        self.product_name = product.get("product_name", "") or ""
        self.brands = product.get("brands", "") or ""
        self.categories = product.get("categories", "") or ""
        self.quantity = product.get("quantity", "") or ""
        self.ingredients_text = product.get("ingredients_text", "") or ""
        self.labels = product.get("labels", "") or ""
        self.nutriscore_grade = product.get("nutriscore_grade", "") or ""
        self.nova_group = product.get("nova_group", "") or ""
        self.ecoscore_grade = product.get("ecoscore_grade", "") or ""
        self.image_url = product.get("image_url", "") or ""
        self.nutriments = product.get("nutriments", {}) or {}

    @property
    def nutriscore_display(self) -> str:
        grade = self.nutriscore_grade.upper()
        if not grade:
            return "Not available"
        emojis = {"A": "🟢 A", "B": "🟡 B", "C": "🟠 C", "D": "🔴 D", "E": "🟤 E"}
        return emojis.get(grade, grade)

    @property
    def has_ingredients(self) -> bool:
        return bool(self.ingredients_text)

    def format_basic(self) -> str:
        lines = []
        lines.extend(
            (
                f"📦 {self.product_name or 'Unknown Product'}",
                f"   Barcode: {self.barcode}",
            )
        )
        if self.brands:
            lines.append(f"   Brand:   {self.brands}")
        if self.quantity:
            lines.append(f"   Size:    {self.quantity}")
        if self.categories:
            lines.append(f"   📂 {self.categories}")
        if self.nutriscore_grade:
            lines.append(f"   🏷 Nutri-Score: {self.nutriscore_display}")
        if self.nova_group:
            nova_labels = {
                "1": "Unprocessed/minimally processed",
                "2": "Processed culinary ingredients",
                "3": "Processed foods",
                "4": "Ultra-processed foods",
            }
            label = nova_labels.get(str(self.nova_group), f"Group {self.nova_group}")
            lines.append(f"   🔬 NOVA: {label}")
        if self.ecoscore_grade:
            lines.append(f"   🌱 Eco-Score: {self.ecoscore_grade.upper()}")
        if self.has_ingredients:
            lines.append("\n   📋 Ingredients:")
            # Wrap ingredients text
            ing = self.ingredients_text
            while ing:
                lines.append(f"      {ing[:80]}")
                ing = ing[80:]
        if self.nutriments:
            lines.append("\n   📊 Nutrition (per 100g/ml):")
            nutri_map = {
                "energy-kcal_100g": "Energy",
                "fat_100g": "Fat",
                "saturated-fat_100g": "  Saturated",
                "carbohydrates_100g": "Carbs",
                "sugars_100g": "  Sugars",
                "fiber_100g": "Fiber",
                "proteins_100g": "Protein",
                "salt_100g": "Salt",
            }
            for key, label in nutri_map.items():
                val = self.nutriments.get(key)
                if val is not None:
                    unit = "kcal" if "energy" in key else "g"
                    lines.append(f"      {label}: {val}{unit}")
        if self.labels:
            lines.append(f"\n   🏅 Labels: {self.labels}")
        if self.image_url:
            lines.append(f"\n   🖼 {self.image_url}")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "barcode": self.barcode,
            "product_name": self.product_name,
            "brands": self.brands,
            "categories": self.categories,
            "quantity": self.quantity,
            "ingredients_text": self.ingredients_text,
            "labels": self.labels,
            "nutriscore_grade": self.nutriscore_grade,
            "nova_group": self.nova_group,
            "ecoscore_grade": self.ecoscore_grade,
            "nutriments": self.nutriments,
            "image_url": self.image_url,
        }


# ── Cache Layer ──────────────────────────────────────────────────────────────


def _ensure_cache_dir():
    os.makedirs(CACHE_DIR, exist_ok=True)


def _cache_path(barcode: str) -> str:
    return os.path.join(CACHE_DIR, f"{barcode}.json")


def cache_get(barcode: str) -> dict | None:
    """Return cached API response for barcode, or None if missing/expired."""
    path = _cache_path(barcode)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            entry = json.load(f)
        age = time.time() - entry.get("cached_at", 0)
        if age > CACHE_TTL:
            os.remove(path)
            return None
        return entry.get("data")
    except (json.JSONDecodeError, OSError):
        return None


def cache_set(barcode: str, data: dict):
    """Store API response in cache."""
    _ensure_cache_dir()
    path = _cache_path(barcode)
    entry = {"cached_at": time.time(), "data": data}
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(entry, f)
    except OSError:
        pass  # Cache failure is non-fatal


def cache_clear():
    """Remove all cached entries."""
    _ensure_cache_dir()
    count = 0
    for fname in os.listdir(CACHE_DIR):
        if fname.endswith(".json"):
            os.remove(os.path.join(CACHE_DIR, fname))
            count += 1
    return count


# ── API Layer ────────────────────────────────────────────────────────────────


def lookup_barcode(barcode: str, use_cache: bool = True) -> dict | None:
    """Look up a barcode via Open Food Facts API.
    Returns parsed JSON on success, None on failure.
    """
    # Normalize barcode: strip whitespace
    barcode = barcode.strip()

    # Check cache first
    if use_cache:
        cached = cache_get(barcode)
        if cached is not None:
            return cached

    # Build request
    url = OPENFOODFACTS_API.format(barcode=barcode)  # nosec
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None  # Product not found
        print(f"⚠ HTTP error {e.code}: {e.reason}", file=sys.stderr)
        return None
    except (urllib.error.URLError, OSError, json.JSONDecodeError) as e:
        print(f"⚠ Network error: {e}", file=sys.stderr)
        return None

    # Validate response
    if data.get("status") != 1:
        return None

    # Cache and return
    if use_cache:
        cache_set(barcode, data)
    return data


def lookup_product(barcode: str, use_cache: bool = True) -> Product | None:
    """Look up a barcode and return a Product object, or None."""
    data = lookup_barcode(barcode, use_cache=use_cache)
    if data is None:
        return None
    return Product(barcode, data)


# ── CLI ──────────────────────────────────────────────────────────────────────


def format_compare(product_a: Product, product_b: Product) -> str:
    """Format a side-by-side comparison of two products."""
    lines = []
    lines.extend(
        (
            "=" * 72,
            f"{'':^35}{'│':^5}{'':^35}",
            f"  {product_a.product_name or 'Product A':<33}│  {product_b.product_name or 'Product B':<33}",
            f"  {'─' * 33}│{'─' * 34}",
        )
    )

    def fmt_val(val, suffix=""):
        return f"{val}{suffix}" if val else "—"

    rows = [
        ("Brand", product_a.brands, product_b.brands),
        ("Size", product_a.quantity, product_b.quantity),
        ("Nutri-Score", product_a.nutriscore_display, product_b.nutriscore_display),
        ("NOVA Group", product_a.nova_group or "—", product_b.nova_group or "—"),
        (
            "Eco-Score",
            product_a.ecoscore_grade.upper() if product_a.ecoscore_grade else "—",
            product_b.ecoscore_grade.upper() if product_b.ecoscore_grade else "—",
        ),
    ]
    for label, val_a, val_b in rows:
        lines.append(f"  {label:<15} {fmt_val(val_a):<17}│ {fmt_val(val_b):<17}")

    # Nutrition comparison
    keys = [
        ("Energy (kcal)", "energy-kcal_100g", "kcal"),
        ("Fat (g)", "fat_100g", "g"),
        ("Saturated (g)", "saturated-fat_100g", "g"),
        ("Carbs (g)", "carbohydrates_100g", "g"),
        ("Sugars (g)", "sugars_100g", "g"),
        ("Fiber (g)", "fiber_100g", "g"),
        ("Protein (g)", "proteins_100g", "g"),
        ("Salt (g)", "salt_100g", "g"),
    ]
    lines.extend((f"  {'─' * 33}│{'─' * 34}", f"  {'Nutrition per 100g':<33}│"))
    for label, key, unit in keys:
        va = product_a.nutriments.get(key)
        vb = product_b.nutriments.get(key)
        a_str = fmt_val(va, unit) if va is not None else "—"
        b_str = fmt_val(vb, unit) if vb is not None else "—"
        lines.append(f"  {label:<20} {a_str:<15}│ {b_str:<15}")

    # Ingredients (first 120 chars each)
    if product_a.has_ingredients or product_b.has_ingredients:
        lines.extend(
            (f"  {'─' * 33}│{'─' * 34}", f"  {'Ingredients (first 120 chars)':<33}│")
        )
        ing_a = (
            product_a.ingredients_text[:120]
            + ("…" if len(product_a.ingredients_text) > 120 else "")
            if product_a.has_ingredients
            else "—"
        )
        ing_b = (
            product_b.ingredients_text[:120]
            + ("…" if len(product_b.ingredients_text) > 120 else "")
            if product_b.has_ingredients
            else "—"
        )
        lines.append(f"  {ing_a:<33}│ {ing_b:<33}")

    lines.append("=" * 72)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Look up grocery/consumer product info from a barcode using Open Food Facts.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  barcodelookup 5901234123457\n"
            "  barcodelookup --compare 5901234123457 4001234567890\n"
            "  barcodelookup --json 5901234123457\n"
            "  barcodelookup --cache-clear\n"
        ),
    )
    parser.add_argument("barcodes", nargs="*", help="Barcode number(s) to look up")
    parser.add_argument(
        "--compare",
        nargs=2,
        metavar=("BARCODE_A", "BARCODE_B"),
        help="Compare two products side by side",
    )
    parser.add_argument(
        "--json", action="store_true", help="Output as JSON instead of formatted text"
    )
    parser.add_argument(
        "--no-cache", action="store_true", help="Skip cache and fetch fresh data"
    )
    parser.add_argument(
        "--cache-clear", action="store_true", help="Clear all cached lookups"
    )

    args = parser.parse_args()

    # Handle cache-clear
    if args.cache_clear:
        count = cache_clear()
        print(f"Cleared {count} cached entr{'y' if count == 1 else 'ies'}.")
        return

    use_cache = not args.no_cache

    # Handle --compare
    if args.compare:
        barcode_a, barcode_b = args.compare
        prod_a = lookup_product(barcode_a, use_cache=use_cache)
        prod_b = lookup_product(barcode_b, use_cache=use_cache)
        if prod_a is None:
            print(f"❌ Product not found for barcode: {barcode_a}", file=sys.stderr)
            sys.exit(1)
        if prod_b is None:
            print(f"❌ Product not found for barcode: {barcode_b}", file=sys.stderr)
            sys.exit(1)

        if args.json:
            result = {"comparison": [prod_a.to_dict(), prod_b.to_dict()]}
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            print(format_compare(prod_a, prod_b))
        return

    # Handle single/multiple barcodes
    if not args.barcodes:
        parser.print_help()
        sys.exit(1)

    results = []
    for barcode in args.barcodes:
        prod = lookup_product(barcode, use_cache=use_cache)
        if prod is None:
            print(f"❌ Product not found for barcode: {barcode}", file=sys.stderr)
            results.append(None)
        else:
            results.append(prod)

    if args.json:
        output = []
        for r in results:
            if r is not None:
                output.append(r.to_dict())
            else:
                output.append(None)
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        for i, prod in enumerate(results):
            if prod is not None:
                if i > 0:
                    print()
                    print("─" * 50)
                    print()
                print(prod.format_basic())


if __name__ == "__main__":
    main()
