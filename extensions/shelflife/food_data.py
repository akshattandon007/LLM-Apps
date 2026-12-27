#!/usr/bin/env python3
"""Food storage and shelf-life lookup — curated USDA FoodKeeper dataset.

Sources: USDA FoodKeeper public database, FDA storage guidelines,
USDA FSIS food safety recommendations.

Categories are approximate; each food has storage guidelines for
pantry, fridge, and freezer (where applicable), plus preparation tips.
"""

FOOD_DATABASE = [
    # === DAIRY & EGGS ===
    {
        "name": "milk",
        "aliases": ["whole milk", "skim milk", "2% milk", "dairy milk"],
        "category": "dairy",
        "pantry": {"days": 0, "tip": "Do not store milk at room temperature"},
        "fridge": {
            "days": 7,
            "tip": "Store at 38-40°F on interior shelf, not the door",
        },
        "freezer": {
            "days": 90,
            "tip": "Can be frozen; thaw in fridge — texture may separate slightly",
        },
        "opened_fridge": {"days": 5},
        "tips": [
            "Keep milk on an interior shelf, not the fridge door (door is warmer)",
            "If milk smells sour or has chunks, discard immediately",
            "Ultra-pasteurized milk lasts 30-60 days unopened in fridge",
        ],
    },
    {
        "name": "eggs",
        "aliases": ["egg", "chicken eggs"],
        "category": "dairy",
        "pantry": {
            "days": 0,
            "tip": "Refrigerate eggs — do not leave at room temperature",
        },
        "fridge": {
            "days": 35,
            "tip": "Store in original carton on interior shelf (not door)",
        },
        "freezer": {
            "days": 365,
            "tip": "Beat yolks/whites together first; freeze in ice cube trays",
        },
        "opened_fridge": {"days": 0},
        "tips": [
            "Eggs last 3-5 weeks from carton date (not sell-by date)",
            "Do the float test: if an egg floats in water, it's old but not necessarily bad — crack and smell",
            "Store eggs in their original carton, not the fridge egg holder (warmer)",
            "Hard-boiled eggs last 7 days in the fridge",
        ],
    },
    {
        "name": "butter",
        "aliases": ["unsalted butter", "salted butter"],
        "category": "dairy",
        "pantry": {"days": 2, "tip": "Can sit at room temp for 1-2 days for spreading"},
        "fridge": {
            "days": 90,
            "tip": "Store in original wrapping inside an airtight container",
        },
        "freezer": {
            "days": 365,
            "tip": "Wrap tightly in foil then freezer bag — can freeze for up to a year",
        },
        "opened_fridge": {"days": 60},
        "tips": [
            "Salted butter lasts longer than unsalted",
            "Butter freezes excellently — just wrap tightly",
            "If butter smells rancid or is discolored, discard",
        ],
    },
    {
        "name": "cheese hard",
        "aliases": ["parmesan", "pecorino", "aged cheddar", "gouda", "hard cheese"],
        "category": "dairy",
        "pantry": {"days": 0, "tip": "Always refrigerate hard cheese"},
        "fridge": {
            "days": 180,
            "tip": "Wrap in wax paper then loosely in plastic — let it breathe",
        },
        "freezer": {
            "days": 180,
            "tip": "Grate first, then freeze in a bag; texture changes for cooking only",
        },
        "opened_fridge": {"days": 120},
        "tips": [
            "Mold on hard cheese: cut 1 inch around and below the mold — the rest is safe",
            "Wrap hard cheese in wax or parchment paper, then loosely in plastic wrap",
            "Never store cheese directly in plastic — it suffocates and gets slimy",
        ],
    },
    {
        "name": "cheese soft",
        "aliases": [
            "brie",
            "camembert",
            "mozzarella fresh",
            "ricotta",
            "cottage cheese",
            "cream cheese",
            "soft cheese",
        ],
        "category": "dairy",
        "pantry": {"days": 0, "tip": "Always refrigerate soft cheese"},
        "fridge": {
            "days": 14,
            "tip": "Keep sealed in original container or wrap tightly",
        },
        "freezer": {
            "days": 30,
            "tip": "Texture degrades significantly — best used in cooking after freezing",
        },
        "opened_fridge": {"days": 7},
        "tips": [
            "Soft cheese with mold: DISCARD the entire piece — mold penetrates soft cheese",
            "Cottage cheese and ricotta should be consumed within 5-7 days of opening",
            "If soft cheese smells ammonia-like or is slimy, discard",
        ],
    },
    {
        "name": "yogurt",
        "aliases": ["greek yogurt", "plain yogurt", "flavored yogurt"],
        "category": "dairy",
        "pantry": {"days": 0, "tip": "Always refrigerate yogurt"},
        "fridge": {"days": 14, "tip": "Store in original container, keep lid tight"},
        "freezer": {
            "days": 60,
            "tip": "Texture separates — good for smoothies, not eating with a spoon",
        },
        "opened_fridge": {"days": 7},
        "tips": [
            "A little liquid on top (whey) is normal — just stir it in",
            "If mold appears or it smells yeasty, discard",
            "Greek yogurt lasts slightly longer than regular yogurt",
        ],
    },
    # === MEAT & POULTRY ===
    {
        "name": "chicken raw",
        "aliases": ["raw chicken", "chicken breast", "chicken thighs", "whole chicken"],
        "category": "meat",
        "pantry": {"days": 0, "tip": "Never leave raw chicken at room temperature"},
        "fridge": {
            "days": 2,
            "tip": "Keep in original packaging on the bottom shelf (coldest part)",
        },
        "freezer": {
            "days": 365,
            "tip": "Freeze in original packaging inside freezer bag — squeeze out air",
        },
        "opened_fridge": {"days": 1},
        "tips": [
            "Cook or freeze raw chicken within 1-2 days of purchase",
            "Thaw chicken in the fridge (24 hours for every 5 lbs), never on the counter",
            "Never wash raw chicken — it splashes bacteria around the sink",
            "Cook to internal temp of 165°F",
        ],
    },
    {
        "name": "beef raw",
        "aliases": ["raw beef", "ground beef", "steak", "beef mince", "roast beef"],
        "category": "meat",
        "pantry": {"days": 0, "tip": "Never leave raw beef at room temperature"},
        "fridge": {"days": 3, "tip": "Keep in original packaging on bottom shelf"},
        "freezer": {
            "days": 120,
            "tip": "Wrap tightly in freezer paper or vacuum seal for best quality",
        },
        "opened_fridge": {"days": 2},
        "tips": [
            "Ground beef lasts 1-2 days in the fridge; steaks/roasts last 3-5 days",
            "If ground beef smells sour or is brown/gray (not bright red), it may be spoiling",
            "Cook ground beef to 160°F, steaks to 145°F",
            "Vacuum-sealed beef lasts 1-2 years in the freezer",
        ],
    },
    {
        "name": "pork raw",
        "aliases": ["raw pork", "pork chops", "pork loin", "pork shoulder"],
        "category": "meat",
        "pantry": {"days": 0, "tip": "Never leave raw pork at room temperature"},
        "fridge": {"days": 3, "tip": "Keep on bottom shelf in original packaging"},
        "freezer": {
            "days": 180,
            "tip": "Wrap tightly in freezer paper — pork can freeze for up to 6 months",
        },
        "opened_fridge": {"days": 2},
        "tips": [
            "Fresh pork should be pink with white fat — if it smells ammonia-like, discard",
            "Cook pork to 145°F with a 3-minute rest",
            "Bacon and cured pork products last much longer (see cured meats)",
        ],
    },
    {
        "name": "ground meat",
        "aliases": ["ground beef", "ground pork", "ground turkey", "mince"],
        "category": "meat",
        "pantry": {"days": 0, "tip": "Never leave ground meat at room temperature"},
        "fridge": {"days": 2, "tip": "Cook or freeze within 1-2 days of purchase"},
        "freezer": {
            "days": 120,
            "tip": "Freeze in portion-sized packs — thaw in fridge",
        },
        "opened_fridge": {"days": 1},
        "tips": [
            "Ground meat spoils faster than whole cuts due to more surface area",
            "Cook ground meat to safe internal temperature: 160°F for beef, 165°F for poultry",
            "If ground meat has an off smell or sticky film, discard immediately",
        ],
    },
    # === SEAFOOD ===
    {
        "name": "fish fresh",
        "aliases": ["fresh fish", "salmon", "cod", "tilapia", "trout", "fish fillet"],
        "category": "seafood",
        "pantry": {"days": 0, "tip": "Never leave fresh fish at room temperature"},
        "fridge": {
            "days": 2,
            "tip": "Store in the coldest part of the fridge (32-38°F) on ice if possible",
        },
        "freezer": {
            "days": 90,
            "tip": "Wrap tightly in plastic then foil — fatty fish (salmon) lasts 2-3 months",
        },
        "opened_fridge": {"days": 1},
        "tips": [
            "Fresh fish should smell like the ocean (mild), not fishy or ammonia-like",
            "Cook fresh fish within 1-2 days of purchase",
            "Fish is done when it flakes easily with a fork and is opaque throughout",
            "For best freezer quality, vacuum-seal fish",
        ],
    },
    {
        "name": "shrimp",
        "aliases": ["raw shrimp", "cooked shrimp", "prawns"],
        "category": "seafood",
        "pantry": {"days": 0, "tip": "Never leave shrimp at room temperature"},
        "fridge": {"days": 2, "tip": "Store in coldest part of the fridge"},
        "freezer": {
            "days": 180,
            "tip": "Raw frozen shrimp lasts 6 months; cooked lasts 2-3 months",
        },
        "opened_fridge": {"days": 1},
        "tips": [
            "Raw shrimp should be translucent with no black spots on the shell",
            "If shrimp smells strongly of ammonia, discard",
            "Cooked shrimp lasts 3-4 days in the fridge",
        ],
    },
    # === FRUITS & VEGETABLES ===
    {
        "name": "bananas",
        "aliases": ["banana"],
        "category": "fruit",
        "pantry": {
            "days": 5,
            "tip": "Room temperature on the counter — away from direct sun",
        },
        "fridge": {
            "days": 7,
            "tip": "Skin turns black but fruit stays good — refrigerate ripe bananas",
        },
        "freezer": {
            "days": 90,
            "tip": "Peel first, slice or whole, freeze in a bag — perfect for smoothies",
        },
        "opened_fridge": {"days": 0},
        "tips": [
            "Refrigerating bananas stops ripening — peel will turn black but fruit stays good",
            "Separate bananas from the bunch to slow ripening",
            "Overripe bananas make excellent banana bread",
        ],
    },
    {
        "name": "apples",
        "aliases": ["apple"],
        "category": "fruit",
        "pantry": {
            "days": 7,
            "tip": "Room temperature on counter — they'll last about a week",
        },
        "fridge": {
            "days": 42,
            "tip": "Store in the crisper drawer — apples keep 4-6 weeks refrigerated",
        },
        "freezer": {
            "days": 365,
            "tip": "Slice and toss with lemon juice, freeze in bags — good for baking",
        },
        "opened_fridge": {"days": 0},
        "tips": [
            "One bad apple really does spoil the bunch — ethylene gas speeds ripening",
            "Store apples away from other produce (they emit ethylene)",
            "Waxed apples last longer; wash before eating",
        ],
    },
    {
        "name": "berries",
        "aliases": ["strawberries", "blueberries", "raspberries", "blackberries"],
        "category": "fruit",
        "pantry": {
            "days": 1,
            "tip": "Berries spoil quickly at room temperature — eat same day",
        },
        "fridge": {
            "days": 5,
            "tip": "Don't wash until ready to eat; store in original container with airflow",
        },
        "freezer": {
            "days": 365,
            "tip": "Spread on a tray, freeze, then bag — individually frozen lasts up to a year",
        },
        "opened_fridge": {"days": 0},
        "tips": [
            "Don't wash berries until you're ready to eat them — moisture causes mold",
            "Remove any moldy berries immediately to save the rest",
            "Frozen berries are perfect for smoothies and baking",
        ],
    },
    {
        "name": "lettuce",
        "aliases": ["salad greens", "romaine", "iceberg", "mixed greens", "spinach"],
        "category": "vegetable",
        "pantry": {"days": 0, "tip": "Never store lettuce at room temperature"},
        "fridge": {
            "days": 7,
            "tip": "Wash, dry thoroughly, wrap in paper towel in a sealed bag or container",
        },
        "freezer": {
            "days": 0,
            "tip": "Do not freeze — texture is ruined; use frozen spinach for cooking instead",
        },
        "opened_fridge": {"days": 5},
        "tips": [
            "Store lettuce with a paper towel in the bag to absorb excess moisture",
            "Don't cut lettuce with a knife — tear it to prevent browning at the edges",
            "If lettuce is slimy or has a bad smell, discard immediately",
        ],
    },
    {
        "name": "tomatoes",
        "aliases": ["tomato", "vine tomatoes", "cherry tomatoes"],
        "category": "vegetable",
        "pantry": {
            "days": 5,
            "tip": "Store stem-side up at room temperature — never refrigerate unripe tomatoes",
        },
        "fridge": {
            "days": 7,
            "tip": "Only refrigerate WHOLLY ripe tomatoes; texture becomes mealy",
        },
        "freezer": {
            "days": 90,
            "tip": "Freeze whole — skins slip off when thawed; great for sauces and soups",
        },
        "opened_fridge": {"days": 0},
        "tips": [
            "NEVER refrigerate unripe tomatoes — it kills flavor development",
            "Store tomatoes stem-side up, at room temperature, out of direct sun",
            "Once fully ripe, you can refrigerate but bring to room temp before eating",
            "Tomatoes lose flavor below 50°F — the fridge kills the taste",
        ],
    },
    {
        "name": "potatoes",
        "aliases": ["potato", "russet", "yukon gold", "red potatoes"],
        "category": "vegetable",
        "pantry": {
            "days": 60,
            "tip": "Cool, dark place (45-50°F) — not the fridge, not next to onions",
        },
        "fridge": {
            "days": 0,
            "tip": "Refrigeration turns starch to sugar — potatoes get sweet and gritty",
        },
        "freezer": {
            "days": 180,
            "tip": "Must be cooked/blanched first — raw potatoes don't freeze well",
        },
        "opened_fridge": {"days": 0},
        "tips": [
            "Store potatoes in a paper bag or cardboard box — never plastic (traps moisture)",
            "Keep potatoes AWAY from onions — both release gases that spoil each other",
            "Remove sprouts before cooking; if potato is greenish or soft, discard",
            "Temperature below 40°F (fridge) converts starch to sugar — bad texture",
        ],
    },
    {
        "name": "onions",
        "aliases": ["onion", "yellow onion", "red onion", "white onion", "shallot"],
        "category": "vegetable",
        "pantry": {
            "days": 30,
            "tip": "Cool, dark, well-ventilated place — mesh bag or basket",
        },
        "fridge": {
            "days": 14,
            "tip": "Whole onions get soft in the fridge; store at room temp instead",
        },
        "freezer": {
            "days": 90,
            "tip": "Chop or slice first, then freeze in bags — use for cooking only",
        },
        "opened_fridge": {
            "days": 7,
            "tip": "Once cut, wrap tightly in plastic and refrigerate",
        },
        "tips": [
            "Keep onions AWAY from potatoes — they emit gases that spoil each other",
            "Once cut, a yellow/white onion lasts 7 days in the fridge",
            "Red onions have higher sugar — they're best consumed soon after cutting",
            "If an onion is mushy or smells sour, discard",
        ],
    },
    {
        "name": "garlic",
        "aliases": ["garlic cloves", "garlic bulb"],
        "category": "vegetable",
        "pantry": {
            "days": 90,
            "tip": "Cool, dark, well-ventilated place — never refrigerate whole bulbs",
        },
        "fridge": {
            "days": 0,
            "tip": "Refrigeration makes garlic sprout and turn rubbery",
        },
        "freezer": {
            "days": 180,
            "tip": "Peel cloves, chop or leave whole, freeze in a bag — no thaw needed for cooking",
        },
        "opened_fridge": {
            "days": 14,
            "tip": "Once peeled, cover cloves in oil and refrigerate (use within 2 weeks)",
        },
        "tips": [
            "If garlic sprouts, remove the green germ for milder flavor — it's still fine to eat",
            "Never refrigerate whole garlic bulbs — they sprout and get rubbery",
            "Jarred minced garlic lasts 3-6 months in the fridge after opening",
        ],
    },
    {
        "name": "carrots",
        "aliases": ["carrot", "baby carrots"],
        "category": "vegetable",
        "pantry": {"days": 0, "tip": "Carrots need refrigeration"},
        "fridge": {
            "days": 30,
            "tip": "Store in a sealed bag or container in the crisper — trim greens first",
        },
        "freezer": {"days": 365, "tip": "Blanch first (2 min), then freeze in bags"},
        "opened_fridge": {"days": 0},
        "tips": [
            "Remove green tops before storing — they draw moisture from the root",
            "Limp carrots can be revived in ice water for 15 minutes",
            "Baby carrots last about 2-3 weeks in the fridge",
        ],
    },
    {
        "name": "avocado",
        "aliases": ["avocados", "avo"],
        "category": "fruit",
        "pantry": {"days": 4, "tip": "Ripen at room temperature on the counter"},
        "fridge": {
            "days": 3,
            "tip": "Refrigerate only once ripe to extend by 2-3 days",
        },
        "freezer": {
            "days": 90,
            "tip": "Mash with lemon juice, freeze in a sealed bag or container",
        },
        "opened_fridge": {
            "days": 2,
            "tip": "Rub cut surface with lemon juice, wrap tight, refrigerate",
        },
        "tips": [
            "Ripen in a paper bag with an apple or banana to speed it up",
            "Once cut, rub with lemon/lime to prevent browning",
            "If the flesh is brown with stringy streaks, it's overripe — discard",
            "To check ripeness: gentle pressure near the stem — should yield slightly",
        ],
    },
    # === GRAINS & BAKED GOODS ===
    {
        "name": "bread",
        "aliases": ["white bread", "whole wheat bread", "sourdough", "sandwich bread"],
        "category": "grains",
        "pantry": {
            "days": 7,
            "tip": "Room temperature in a bread box or paper bag — never plastic",
        },
        "fridge": {
            "days": 14,
            "tip": "Staling happens faster in the fridge — only refrigerate in humid climates",
        },
        "freezer": {
            "days": 90,
            "tip": "Slice before freezing — toast directly from frozen (no thaw needed)",
        },
        "opened_fridge": {"days": 0},
        "tips": [
            "NEVER store bread in the fridge — it goes stale 3x faster than room temp",
            "Freeze bread to extend life — slice first so you can take what you need",
            "If bread is moldy, discard the whole loaf (mold roots spread invisibly)",
            "Sourdough lasts longer than commercial white bread due to natural acidity",
        ],
    },
    {
        "name": "rice white",
        "aliases": ["white rice", "jasmine rice", "basmati rice", "long grain rice"],
        "category": "grains",
        "pantry": {
            "days": 730,
            "tip": "Store in an airtight container in a cool, dark pantry — lasts 2+ years",
        },
        "fridge": {"days": 0, "tip": "Not needed for uncooked rice"},
        "freezer": {"days": 730, "tip": "Can freeze but not necessary"},
        "opened_fridge": {"days": 0},
        "tips": [
            "Uncooked white rice keeps indefinitely — best consumed within 2 years",
            "Cooked rice lasts 4-6 days in the fridge",
            "Never leave cooked rice at room temp over 2 hours (Bacillus cereus risk)",
            "Brown rice has oils that go rancid — use within 6 months",
        ],
    },
    {
        "name": "rice brown",
        "aliases": ["brown rice", "wholegrain rice"],
        "category": "grains",
        "pantry": {
            "days": 180,
            "tip": "Airtight container in a cool, dark place — the oils go rancid over time",
        },
        "fridge": {
            "days": 0,
            "tip": "Storing brown rice in the fridge can extend its life to 1 year",
        },
        "freezer": {
            "days": 365,
            "tip": "Freezing prevents rancidity — keeps indefinitely",
        },
        "opened_fridge": {"days": 0},
        "tips": [
            "Brown rice goes rancid faster than white rice due to natural oils",
            "If brown rice smells like play-doh or has a bitter taste, it's rancid — discard",
            "Store in the freezer for longest shelf life",
        ],
    },
    {
        "name": "pasta dry",
        "aliases": ["spaghetti", "penne", "fettuccine", "dried pasta", "noodles"],
        "category": "grains",
        "pantry": {
            "days": 730,
            "tip": "Store in airtight container in cool, dark place — keeps for years",
        },
        "fridge": {"days": 0, "tip": "Not needed for dry pasta"},
        "freezer": {"days": 0, "tip": "Not needed for dry pasta"},
        "opened_fridge": {"days": 0},
        "tips": [
            "Dry pasta keeps indefinitely if stored airtight",
            "Cooked pasta lasts 3-5 days in the fridge",
            "If pasta smells sour or musty, discard",
        ],
    },
    # === CANNED & JARRED ===
    {
        "name": "canned soup",
        "aliases": ["canned soup", "tinned soup", "condensed soup"],
        "category": "canned",
        "pantry": {
            "days": 730,
            "tip": "Cool, dry pantry — check the can for bulging or rust before opening",
        },
        "fridge": {
            "days": 4,
            "tip": "Once opened, transfer to a container and refrigerate",
        },
        "freezer": {
            "days": 90,
            "tip": "Transfer to freezer-safe container (don't freeze in the can)",
        },
        "opened_fridge": {"days": 4},
        "tips": [
            "Don't store opened cans in the fridge — transfer to glass/plastic container",
            "Bulging cans = botulism risk — discard immediately",
            "High-acid canned goods (tomatoes) last 12-18 months; low-acid last 2-5 years",
        ],
    },
    {
        "name": "canned beans",
        "aliases": [
            "canned chickpeas",
            "canned black beans",
            "canned kidney beans",
            "tinned beans",
        ],
        "category": "canned",
        "pantry": {"days": 730, "tip": "Cool, dry pantry — lasts 2-5 years unopened"},
        "fridge": {
            "days": 5,
            "tip": "Once opened, transfer to a container and refrigerate",
        },
        "freezer": {"days": 90, "tip": "Drain, rinse, freeze in a bag"},
        "opened_fridge": {"days": 4},
        "tips": [
            "Rinse canned beans to reduce sodium by 40%",
            "Once opened, transfer to a glass container — don't store in the can",
            "High-acid foods (canned tomatoes) = 18 months; low-acid beans = 2-5 years",
        ],
    },
    {
        "name": "tomato sauce",
        "aliases": ["pasta sauce", "marinara", "canned tomatoes", "tomato paste"],
        "category": "canned",
        "pantry": {"days": 730, "tip": "Unopened jar or can in cool, dark pantry"},
        "fridge": {
            "days": 7,
            "tip": "Transfer opened sauce to a glass jar and refrigerate",
        },
        "freezer": {
            "days": 180,
            "tip": "Freeze in portion-sized containers or ice cube trays",
        },
        "opened_fridge": {"days": 5},
        "tips": [
            "If mold forms on the surface of opened sauce, discard the entire jar",
            "Tomato paste: freeze in tablespoon portions on a baking sheet, then bag",
            "Canned tomatoes: acid eats through the can over time — use within 18 months",
        ],
    },
    # === CONDIMENTS & SAUCES ===
    {
        "name": "ketchup",
        "aliases": ["tomato ketchup", "catsup"],
        "category": "condiment",
        "pantry": {"days": 365, "tip": "Unopened — cool, dark pantry"},
        "fridge": {
            "days": 180,
            "tip": "Once opened, refrigerate — ketchup lasts 6 months in the fridge",
        },
        "freezer": {"days": 0, "tip": "Do not freeze — texture separates"},
        "opened_fridge": {"days": 180},
        "tips": [
            "Ketchup does NOT need refrigeration according to many manufacturers — but it lasts longer in the fridge",
            "If liquid separates on top, just stir it back in",
            "If ketchup smells yeasty or has mold, discard",
        ],
    },
    {
        "name": "mustard",
        "aliases": ["yellow mustard", "dijon mustard", "whole grain mustard"],
        "category": "condiment",
        "pantry": {
            "days": 730,
            "tip": "Unopened — cool, dark pantry (lasts 2-3 years)",
        },
        "fridge": {"days": 365, "tip": "Once opened, refrigerate — lasts 1 year"},
        "freezer": {"days": 0, "tip": "Do not freeze — texture separates"},
        "opened_fridge": {"days": 365},
        "tips": [
            "Mustard is naturally acidic and highly stable — but refrigeration slows flavor loss",
            "Dijon and whole grain mustards have shorter fridge life than yellow (~6 months)",
            "If mustard smells unpleasant or has off-color, discard",
        ],
    },
    {
        "name": "mayonnaise",
        "aliases": ["mayo", "vegan mayo"],
        "category": "condiment",
        "pantry": {"days": 0, "tip": "Mayonnaise MUST be refrigerated once opened"},
        "fridge": {
            "days": 60,
            "tip": "Store in the fridge — never leave at room temp for more than 2 hours",
        },
        "freezer": {"days": 0, "tip": "Do not freeze — emulsion breaks completely"},
        "opened_fridge": {"days": 60},
        "tips": [
            "Mayo is the #1 most common food poisoning culprit at picnics — keep it cold",
            "If mayo separates and won't re-emulsify, it may be spoiled",
            "Homemade mayo lasts 1 week; store-bought lasts 2 months in the fridge",
        ],
    },
    {
        "name": "olive oil",
        "aliases": ["extra virgin olive oil", "evoo", "virgin olive oil"],
        "category": "condiment",
        "pantry": {
            "days": 365,
            "tip": "Cool, dark cupboard (not near the stove) — use within 6-12 months of opening",
        },
        "fridge": {
            "days": 30,
            "tip": "Turns cloudy and thick in the fridge but is still usable — return to room temp",
        },
        "freezer": {"days": 0, "tip": "Do not freeze"},
        "opened_fridge": {"days": 0},
        "tips": [
            "Olive oil lasts 18-24 months from harvest; 6-12 months once opened",
            "Store away from heat and light — both degrade the oil quickly",
            "If olive oil smells like crayons or play-doh, it's rancid",
            "Extra virgin goes rancid faster than refined/light olive oil",
        ],
    },
    # === SPICES & DRIED HERBS ===
    {
        "name": "dried spices",
        "aliases": [
            "ground spices",
            "dried herbs",
            "oregano",
            "basil dried",
            "paprika",
            "cumin",
            "cinnamon",
        ],
        "category": "spices",
        "pantry": {
            "days": 1095,
            "tip": "Cool, dark, dry place — airtight container. Ground: 2-3 yrs. Whole: 3-4 yrs.",
        },
        "fridge": {"days": 0, "tip": "Moisture in the fridge degrades spices faster"},
        "freezer": {
            "days": 0,
            "tip": "Not recommended — moisture on thawing ruins them",
        },
        "opened_fridge": {"days": 0},
        "tips": [
            "Whole spices last 3-4 years; ground spices last 2-3 years",
            "If spices have no aroma when you crush a pinch, they're past their prime",
            "Store away from the stove heat — heat degrades volatile oils",
            "Red spices (paprika, chili powder) lose color fastest — use within 1 year",
        ],
    },
    # === FROZEN FOODS ===
    {
        "name": "frozen vegetables",
        "aliases": [
            "frozen peas",
            "frozen corn",
            "frozen broccoli",
            "frozen mixed veg",
        ],
        "category": "frozen",
        "pantry": {"days": 0, "tip": "Keep frozen"},
        "fridge": {"days": 3, "tip": "Thawed: cook within 3 days; don't refreeze"},
        "freezer": {
            "days": 365,
            "tip": "Keeps 8-12 months at 0°F — best quality within 8 months",
        },
        "opened_fridge": {"days": 3},
        "tips": [
            "Frozen vegetables are often more nutritious than fresh (frozen at peak ripeness)",
            "Don't thaw before cooking — add directly to the pan or pot",
            "If freezer-burned (dry, white patches), the texture is worse but it's still safe",
        ],
    },
    {
        "name": "ice cream",
        "aliases": ["gelato", "sorbet", "frozen yogurt"],
        "category": "frozen",
        "pantry": {"days": 0, "tip": "Must stay frozen"},
        "fridge": {
            "days": 0,
            "tip": "Melted ice cream should NOT be refrozen (bacteria risk)",
        },
        "freezer": {
            "days": 60,
            "tip": "Best consumed within 2 months — ice crystals form over time",
        },
        "opened_fridge": {"days": 0},
        "tips": [
            "If ice cream has ice crystals on top, it's still safe — just scrape them off",
            "Never refreeze melted ice cream — it can cause foodborne illness",
            "Store ice cream at the back of the freezer (not the door) for consistent temp",
        ],
    },
]


def search_food(query: str):
    """Search the food database by name or alias (case-insensitive)."""
    q = query.strip().lower()
    results = []
    for food in FOOD_DATABASE:
        if q == food["name"].lower():
            return [food]  # exact match first
        if q in food["name"].lower():
            results.append(food)
        else:
            for alias in food.get("aliases", []):
                if q == alias.lower():
                    results.insert(0, food)  # exact alias match near top
                    break
                if q in alias.lower():
                    results.append(food)
                    break
    # Deduplicate while preserving order
    seen = set()
    deduped = []
    for r in results:
        if r["name"] not in seen:
            seen.add(r["name"])
            deduped.append(r)
    return deduped


def list_categories():
    """Return all categories."""
    cats = {f["category"] for f in FOOD_DATABASE}
    return sorted(cats)


def list_foods_by_category(category: str):
    """Return food names in a category."""
    q = category.strip().lower()
    return [f["name"] for f in FOOD_DATABASE if f["category"] == q]
