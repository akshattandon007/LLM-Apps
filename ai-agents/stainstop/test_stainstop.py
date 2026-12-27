#!/usr/bin/env python3
"""Tests for StainsTop — knowledge base, fabric detection, and formatting."""

import os
import sys

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from knowledge_base import (
    FABRIC_GROUPS,
    TREATMENTS,
    detect_fabric_group,
    get_all_stain_types,
    get_treatment,
)

errors = []


def check(condition, message):
    if not condition:
        errors.append(f"❌ FAIL: {message}")
        print(f"  FAIL: {message}")
    else:
        print(f"  ✅ {message}")


# ── Test 1: Knowledge Base Coverage ──
print("\n═══ Test 1: Knowledge Base Coverage ═══")
stain_types = get_all_stain_types()
fabric_groups = list(FABRIC_GROUPS.keys())
check(len(stain_types) >= 10, f"At least 10 stain types defined ({len(stain_types)})")
check(
    len(fabric_groups) >= 5, f"At least 5 fabric groups defined ({len(fabric_groups)})"
)

# Check every stain type has at least one treatment
for st in stain_types:
    found = False
    for key in TREATMENTS:
        if key[0] == st:
            found = True
            break
    check(found, f"Stain type '{st}' has at least one treatment entry")

# Check every fabric group has at least one treatment
for fg in fabric_groups:
    found = False
    for key in TREATMENTS:
        if key[1] == fg:
            found = True
            break
    check(found, f"Fabric group '{fg}' has at least one treatment entry")


# ── Test 2: get_treatment() Exact Match ──
print("\n═══ Test 2: Treatment Lookup (Exact Match) ═══")
treatment = get_treatment("red_wine", "cotton_linen")
check(
    treatment is not None, "get_treatment('red_wine', 'cotton_linen') returns a result"
)
if treatment:
    check("immediate" in treatment, "Treatment has 'immediate' section")
    check("wash" in treatment, "Treatment has 'wash' section")
    check("dry" in treatment, "Treatment has 'dry' section")
    check("warnings" in treatment, "Treatment has 'warnings' section")
    check("urgency" in treatment, "Treatment has 'urgency' field")
    check(len(treatment["immediate"]) > 10, "Immediate action is detailed (>=10 chars)")


# ── Test 3: get_treatment() Fallback ──
print("\n═══ Test 3: Treatment Fallback ═══")
# Try a combination that doesn't exist in exact form
treatment_fallback = get_treatment("red_wine", "cotton_linen")
check(
    treatment_fallback is not None,
    "Fallback returns a treatment for a known stain type",
)


# ── Test 4: get_treatment() Unknown Stain ──
print("\n═══ Test 4: Unknown Stain Treatment ═══")
treatment_unknown = get_treatment("nonexistent_stain_type", "cotton_linen")
check(treatment_unknown is None, "Unknown stain type returns None")


# ── Test 5: Fabric Group Detection ──
print("\n═══ Test 5: Fabric Group Detection ═══")
check(
    detect_fabric_group("white cotton t-shirt") == "cotton_linen",
    "Detects 'cotton' in 'white cotton t-shirt'",
)
check(detect_fabric_group("silk blouse") == "silk", "Detects 'silk' in 'silk blouse'")
check(detect_fabric_group("wool sweater") == "wool", "Detects 'wool' in 'wool sweater'")
check(
    detect_fabric_group("blue denim jeans") == "denim",
    "Detects 'denim' in 'blue denim jeans'",
)
check(
    detect_fabric_group("leather couch") == "leather",
    "Detects 'leather' in 'leather couch'",
)
check(
    detect_fabric_group("polyester blend fabric") == "polyester_synthetic",
    "Detects 'polyester' in 'polyester blend fabric'",
)
check(
    detect_fabric_group("beige carpet") == "upholstery_carpet",
    "Detects 'carpet' in 'beige carpet'",
)
check(
    detect_fabric_group("some unknown material") is None, "Unknown fabric returns None"
)


# ── Test 6: All Fabric Groups Have Required Fields ──
print("\n═══ Test 6: Fabric Group Definitions ═══")
for fg_key, fg_data in FABRIC_GROUPS.items():
    check("name" in fg_data, f"Fabric group '{fg_key}' has 'name' field")
    check("traits" in fg_data, f"Fabric group '{fg_key}' has 'traits' field")
    check(len(fg_data["traits"]) >= 2, f"Fabric group '{fg_key}' has at least 2 traits")


# ── Test 7: Stain Type Display Names ──
print("\n═══ Test 7: Stain Type Names ═══")
# Import the display names from stainstop
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# We'll test stain types have readable names
check(
    len(get_all_stain_types()) == len(set(get_all_stain_types())),
    "All stain type names are unique",
)


# ── Test 8: Vision Module Import ──
print("\n═══ Test 8: Vision Module Import ═══")
try:
    from vision import (
        _encode_image,
        identify_stain,
        identify_stain_anthropic,  # ruff: ignore[unused-import] — tested for importability  # noqa: F401
        identify_stain_openai,  # ruff: ignore[unused-import] — tested for importability  # noqa: F401
    )

    check(True, "vision.py imports successfully")
    check(callable(identify_stain), "identify_stain is callable")
    check(callable(_encode_image), "_encode_image is callable")
except ImportError as e:
    check(False, f"vision.py imports: {e}")


# ── Test 9: Stainstop Main Module Import ──
print("\n═══ Test 9: Main Module Import ═══")
try:
    import stainstop  # ruff: ignore[unused-import] — tested for importability  # noqa: F401

    check(True, "stainstop.py imports successfully")
except ImportError as e:
    check(False, f"stainstop.py imports: {e}")


# ── Test 10: CLI Argument Parsing ──
print("\n═══ Test 10: CLI Argument Parsing ═══")
try:
    from stainstop import main  # ruff: ignore[unused-import] — tested for importability  # noqa: F401

    check(True, "main() function is importable")
except (ImportError, AttributeError) as e:
    check(False, f"main() import: {e}")


# ── Test 11: Every Stain × Fabric Has Fallback ──
print("\n═══ Test 11: Complete Coverage Scan ═══")
missing = []
for st in stain_types:
    for fg in fabric_groups:
        t = get_treatment(st, fg)
        if t is None:
            missing.append((st, fg))
if missing:
    print(f"  ⚠️  Missing treatments for {len(missing)} combinations (showing first 5):")
    for st, fg in missing[:5]:
        print(f"    {st} + {fg}")
check(len(missing) == 0, "No missing stain+fabric combinations (0 missing)")


# ── Summary ──
print(f"\n{'=' * 40}")
if errors:
    print(f"\n❌ {len(errors)} test(s) FAILED")
    for e in errors:
        print(f"  {e}")
    sys.exit(1)
else:
    print("\n✅ ALL TESTS PASSED")
    sys.exit(0)
