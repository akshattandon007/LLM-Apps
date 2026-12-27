"""LabelLens — Data Sources
Wrappers for Open Food Facts API and USDA FoodData Central API.
"""

import logging

import requests
from config import Config

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────
# Open Food Facts API (free, no auth required)
# ──────────────────────────────────────────────

# Shared headers for Open Food Facts API (User-Agent is required)
_OFF_HEADERS = {
    "User-Agent": "LabelLens/1.0 (RAG food-allergen decoder; github.com/akshattandon007/LLM-Apps)",
}


def search_off_products(query: str, page_size: int = 5) -> list[dict]:
    """Search Open Food Facts for products matching a query."""
    url = f"{Config.OFF_API_BASE}/search"
    params = {
        "search_terms": query,
        "page_size": page_size,
        "json": 1,
    }
    try:
        resp = requests.get(url, params=params, headers=_OFF_HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        return data.get("products", [])
    except requests.RequestException as e:
        logger.warning("Open Food Facts search failed: %s", e)
        return []


def get_off_product(barcode: str) -> dict | None:
    """Get a single product by barcode from Open Food Facts."""
    url = f"{Config.OFF_API_BASE}/product/{barcode}"
    try:
        resp = requests.get(url, headers=_OFF_HEADERS, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") == 1:
            return data.get("product")
        return None
    except requests.RequestException as e:
        logger.warning("Open Food Facts product lookup failed: %s", e)
        return None


def extract_ingredients(product: dict) -> dict:
    """Extract ingredient list and allergen info from a product dict."""
    return {
        "product_name": product.get("product_name", "Unknown"),
        "ingredients_text": product.get("ingredients_text", ""),
        "ingredients_analysis_tags": product.get("ingredients_analysis_tags", []),
        "allergens": product.get("allergens_tags", []),
        "traces_tags": product.get("traces_tags", []),
        "labels_tags": product.get("labels_tags", []),
    }


# ──────────────────────────────────────────────
# USDA FoodData Central API
# ──────────────────────────────────────────────


def search_usda_foods(query: str, page_size: int = 5) -> list[dict]:
    """Search USDA FoodData Central for foods matching a query."""
    url = f"{Config.USDA_API_BASE}/foods/search"
    params = {
        "query": query,
        "pageSize": page_size,
        "api_key": Config.USDA_API_KEY,
        "dataType": "Foundation,SR Legacy",
    }
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        return data.get("foods", [])
    except requests.RequestException as e:
        logger.warning("USDA search failed: %s", e)
        return []


def get_usda_food(fdc_id: int) -> dict | None:
    """Get detailed info on a specific food by FDC ID."""
    url = f"{Config.USDA_API_BASE}/food/{fdc_id}"
    params = {"api_key": Config.USDA_API_KEY}
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException as e:
        logger.warning("USDA food detail lookup failed: %s", e)
        return None


# ──────────────────────────────────────────────
# Built-in allergen knowledge base
# ──────────────────────────────────────────────

# The FDA's "Big 9" allergens (as of 2024, sesame was added)
BIG_9_ALLERGENS = {
    "milk": {
        "common_names": [
            "milk",
            "cream",
            "butter",
            "cheese",
            "yogurt",
            "casein",
            "caseinate",
            "whey",
            "lactalbumin",
            "lactoglobulin",
            "ghee",
            "buttermilk",
            "sour cream",
            "half-and-half",
            "milk protein",
            "nonfat milk",
            "whole milk",
            "evaporated milk",
            "condensed milk",
            "malted milk",
        ],
        "hidden_sources": [
            "casein",
            "caseinate",
            "whey",
            "lactalbumin",
            "lactoglobulin",
            "natural flavors",
            "artificial butter flavor",
            "caramel color",
            "lactic acid starter culture",
            "recaldent",
        ],
        "notes": "Casein (milk protein) can be found in 'non-dairy' products like coffee creamers. "
        "Whey is often in protein powders and processed meats.",
        "fda_labeling": "Milk is a major allergen. FDA requires 'Contains: Milk' on labels.",
    },
    "eggs": {
        "common_names": [
            "eggs",
            "egg whites",
            "egg yolks",
            "dried eggs",
            "powdered eggs",
            "egg substitute",
            "meringue",
            "mayonnaise",
            "albumin",
            "ovalbumin",
            "globulin",
            "livetin",
            "lysozyme",
            "vitellin",
        ],
        "hidden_sources": [
            "albumin",
            "ovalbumin",
            "globulin",
            "livetin",
            "lysozyme",
            "mayonnaise",
            "pasta",
            "baked goods",
            "some wine fining agents",
            "surimi",
            "marshmallows",
            "marzipan",
        ],
        "notes": "Albumin in processed foods is almost always egg albumin. "
        "Some vaccines and medications contain egg protein.",
        "fda_labeling": "Eggs are a major allergen. FDA requires 'Contains: Eggs' on labels.",
    },
    "fish": {
        "common_names": [
            "fish",
            "salmon",
            "tuna",
            "cod",
            "halibut",
            "bass",
            "trout",
            "anchovy",
            "sardine",
            "mackerel",
            "pollock",
            "catfish",
            "fish protein",
            "fish oil",
            "fish sauce",
            "surimi",
        ],
        "hidden_sources": [
            "fish sauce",
            "surimi",
            "Worcestershire sauce (anchovies)",
            "Caesar dressing",
            "fish oil supplements",
            "some soy sauces",
            "bouillabaisse",
            "bottled curry pastes",
        ],
        "notes": "Fish allergens are distinct from shellfish. Some people allergic to one fish "
        "can tolerate others, but cross-contamination is common.",
        "fda_labeling": "Fish is a major allergen. Specific fish type must be declared.",
    },
    "shellfish": {
        "common_names": [
            "shrimp",
            "crab",
            "lobster",
            "crayfish",
            "prawn",
            "scallop",
            "clam",
            "mussel",
            "oyster",
            "cockle",
            "squid",
            "octopus",
            "crustacean",
            "mollusk",
        ],
        "hidden_sources": [
            "shrimp paste",
            "surimi",
            "fish stock",
            "seafood flavoring",
            "glucosamine (from shellfish shells)",
            "some calcium supplements",
            "bottled curry pastes",
            "some kimchi (salted shrimp)",
        ],
        "notes": "Shellfish is divided into crustaceans (shrimp, crab, lobster) and mollusks "
        "(clams, mussels, oysters). Some people react to one group but not the other.",
        "fda_labeling": "Crustacean shellfish is a major allergen. Mollusks are not currently "
        "in the Big 9 but may still cause reactions.",
    },
    "tree nuts": {
        "common_names": [
            "almond",
            "walnut",
            "pecan",
            "cashew",
            "hazelnut",
            "pistachio",
            "brazil nut",
            "macadamia",
            "pine nut",
            "chestnut",
            "shea nut",
            "nut butter",
            "nut meal",
            "nut flour",
            "praline",
            "marzipan",
            "almond paste",
            "pesto (pine nuts)",
            "nut extracts",
        ],
        "hidden_sources": [
            "pesto",
            "marzipan",
            "nut liqueurs (Amaretto, Frangelico)",
            "some spice blends",
            "nut flours in gluten-free baking",
            "shea butter (topical, rarely allergenic)",
        ],
        "notes": "Coconut is a tree nut botanically but rarely allergenic. "
        "Nutmeg and water chestnut are NOT tree nuts. "
        "People are often allergic to multiple tree nuts.",
        "fda_labeling": "Tree nuts are a major allergen. Specific nut type must be declared.",
    },
    "peanuts": {
        "common_names": [
            "peanuts",
            "peanut butter",
            "peanut flour",
            "peanut oil",
            "ground nuts",
            "arachis oil",
            "monkey nuts",
            "beer nuts",
            "mixed nuts (often contain peanuts)",
            "artificial nuts",
        ],
        "hidden_sources": [
            "peanut oil (refined is usually safe; cold-pressed is not)",
            "peanut flour in chili and sauces",
            "African and Asian cuisines",
            "some chocolate candies",
            "some bird seed (cross-contact)",
            "hydrolyzed vegetable protein (HVP)",
        ],
        "notes": "Peanut is a LEGUME (related to beans), not a tree nut. "
        "Peanut allergy is one of the most common and severe food allergies.",
        "fda_labeling": "Peanuts are a major allergen. FDA requires 'Contains: Peanuts' on labels.",
    },
    "wheat": {
        "common_names": [
            "wheat",
            "flour",
            "bread",
            "pasta",
            "couscous",
            "bulgur",
            "semolina",
            "spelt",
            "kamut",
            "farro",
            "einkorn",
            "triticale",
            "seitan",
            "cracked wheat",
            "wheat bran",
            "wheat germ",
            "wheat starch",
            "gluten",
            "vital wheat gluten",
        ],
        "hidden_sources": [
            "soy sauce (contains wheat)",
            "seitan",
            "hydrolyzed vegetable protein",
            "modified food starch (usually corn, but could be wheat)",
            "some spice blends",
            "licorice",
            "some ice cream (cookie pieces)",
            "some hot dogs (as filler)",
            "graham flour",
        ],
        "notes": "Wheat allergy is different from celiac disease (gluten intolerance). "
        "People with wheat allergy can often eat other grains like barley and rye. "
        "Gluten-free ≠ wheat-free in all cases.",
        "fda_labeling": "Wheat is a major allergen. FDA requires 'Contains: Wheat' on labels.",
    },
    "soy": {
        "common_names": [
            "soy",
            "soybean",
            "edamame",
            "tofu",
            "tempeh",
            "miso",
            "soy sauce",
            "tamari",
            "soy milk",
            "soy protein",
            "soy flour",
            "soy lecithin",
            "soybean oil",
            "yuba",
            "natto",
            "textured vegetable protein",
            "hydrolyzed vegetable protein",
        ],
        "hidden_sources": [
            "soy lecithin (used as emulsifier in many processed foods)",
            "soybean oil",
            "hydrolyzed vegetable protein (HVP)",
            "vegetable broth/stock",
            "some canned tuna (in soybean oil)",
            "some chocolate",
            "some baked goods",
            "vegetable gum",
            "vegetable starch",
        ],
        "notes": "Highly refined soybean oil is generally considered safe for soy-allergic "
        "individuals, but soy lecithin may still cause reactions in sensitive people.",
        "fda_labeling": "Soy is a major allergen. FDA requires 'Contains: Soy' on labels.",
    },
    "sesame": {
        "common_names": [
            "sesame",
            "sesame seed",
            "sesame oil",
            "tahini",
            "sesame paste",
            "sesame flour",
            "sesame salt (gomasio)",
            "benne seeds",
        ],
        "hidden_sources": [
            "tahini",
            "hummus",
            "baba ghanoush",
            "halva",
            "some breads and bagels (sesame seeds on top)",
            "some spice blends",
            "some Asian sauces",
            "some salad dressings",
            "some crackers",
            "some vegetarian burgers (as binder)",
        ],
        "notes": "Sesame was added as the 9th major allergen under FASTER Act of 2021 "
        "(effective Jan 1, 2023). Tahini is pure ground sesame.",
        "fda_labeling": "Sesame is a major allergen. FDA requires 'Contains: Sesame' on labels.",
    },
}

# Additional common ingredients that are NOT allergens but often confused
COMMON_INGREDIENTS = {
    "gluten": {
        "description": "A protein found in wheat, barley, and rye. Not a Big 9 allergen "
        "(wheat is), but causes celiac disease and gluten sensitivity.",
        "found_in": [
            "wheat",
            "barley",
            "rye",
            "triticale",
            "malt",
            "brewer's yeast",
            "soy sauce",
            "seitan",
            "some oats (cross-contamination)",
        ],
    },
    "lactose": {
        "description": "A sugar naturally found in milk and dairy products. Lactose intolerance "
        "is NOT an allergy — it's a digestive enzyme deficiency.",
        "found_in": [
            "milk",
            "cream",
            "cheese",
            "yogurt",
            "butter",
            "ice cream",
            "whey",
            "some medications (as filler)",
        ],
    },
    "msg": {
        "description": "Monosodium glutamate — a flavor enhancer. While controversial, "
        "scientific consensus finds it safe for the general population. "
        "Some people report sensitivity (headache, flushing).",
        "found_in": [
            "hydrolyzed vegetable protein",
            "yeast extract",
            "autolyzed yeast",
            "soy sauce",
            "fish sauce",
            "some spice blends",
            "tomato products",
        ],
    },
    "sulfites": {
        "description": "Preservatives used in dried fruits, wine, and some processed foods. "
        "Can trigger asthma symptoms in sensitive individuals.",
        "found_in": [
            "dried fruits (apricots, raisins)",
            "wine",
            "beer",
            "cider",
            "pickled vegetables",
            "some fruit juices",
            "some potato products",
        ],
    },
}


def build_allergen_corpus() -> list[dict]:
    """Build a list of document dicts for the RAG corpus from the built-in knowledge base."""
    documents = []

    # Add Big 9 allergen entries
    for allergen, info in BIG_9_ALLERGENS.items():
        # Main entry
        documents.append(
            {
                "id": f"allergen_{allergen}",
                "content": f"{allergen.title()} is one of the FDA's Big 9 food allergens.\n\n"
                f"Common names: {', '.join(info['common_names'])}.\n\n"
                f"Hidden sources: {', '.join(info['hidden_sources'])}.\n\n"
                f"Notes: {info['notes']}\n\n"
                f"FDA labeling: {info['fda_labeling']}",
                "metadata": {
                    "type": "allergen",
                    "allergen": allergen,
                    "category": "big_9",
                },
            }
        )

        # Individual common name entries for better retrieval
        for i, name in enumerate(info["common_names"][:5]):  # top 5 per allergen
            documents.append(
                {
                    "id": f"name_{allergen}_{i}",
                    "content": f"'{name}' is a form of {allergen}, which is a major food allergen. "
                    f"It appears in ingredient lists as: {name}. "
                    f"People with {allergen} allergy should avoid this ingredient.\n\n"
                    f"Notes: {info['notes']}",
                    "metadata": {
                        "type": "ingredient_name",
                        "allergen": allergen,
                        "ingredient": name,
                    },
                }
            )

    # Add common non-allergen ingredients
    for name, info in COMMON_INGREDIENTS.items():
        documents.append(
            {
                "id": f"common_{name}",
                "content": f"{name.upper()}: {info['description']}\n\n"
                f"Found in: {', '.join(info['found_in'])}.",
                "metadata": {
                    "type": "common_ingredient",
                    "ingredient": name,
                },
            }
        )

    return documents
