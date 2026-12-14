"""
Stain treatment knowledge base.
Keyed by (stain_type, fabric_group) -> treatment protocol.
"""

# Fabric groups define care constraints
FABRIC_GROUPS = {
    "cotton_linen": {
        "name": "Cotton / Linen",
        "traits": ["durable", "can_bleach", "hot_water_safe", "machine_washable"],
    },
    "polyester_synthetic": {
        "name": "Polyester / Synthetics",
        "traits": ["heat_sensitive", "no_bleach", "warm_water_safe", "machine_washable"],
    },
    "silk": {
        "name": "Silk",
        "traits": ["delicate", "no_bleach", "cold_water_only", "hand_wash"],
    },
    "wool": {
        "name": "Wool",
        "traits": ["delicate", "no_bleach", "cold_water_only", "no_heat", "hand_wash"],
    },
    "denim": {
        "name": "Denim",
        "traits": ["durable", "color_safe_bleach", "warm_water_safe", "machine_washable"],
    },
    "upholstery_carpet": {
        "name": "Upholstery / Carpet",
        "traits": ["no_immersion", "blot_only", "vacuum_aid", "spot_clean"],
    },
    "leather": {
        "name": "Leather",
        "traits": ["no_water_soak", "special_cleaner", "condition_after"],
    },
}

# Fabric group detection rules (simple keyword matching)
FABRIC_KEYWORDS = {
    "cotton": "cotton_linen",
    "linen": "cotton_linen",
    "polyester": "polyester_synthetic",
    "nylon": "polyester_synthetic",
    "spandex": "polyester_synthetic",
    "elastane": "polyester_synthetic",
    "acrylic": "polyester_synthetic",
    "silk": "silk",
    "wool": "wool",
    "cashmere": "wool",
    "denim": "denim",
    "jeans": "denim",
    "leather": "leather",
    "carpet": "upholstery_carpet",
    "upholstery": "upholstery_carpet",
    "rug": "upholstery_carpet",
    "sofa": "upholstery_carpet",
}

TREATMENTS = {
    # ── Red Wine ──────────────────────────────────────────────
    ("red_wine", "cotton_linen"): {
        "urgency": "ASAP — within 5 minutes for best results",
        "immediate": "Blot (don't rub!) with a clean cloth to absorb excess wine. Pour salt generously onto the stain — it draws the wine out. Let salt sit 2-3 minutes.",
        "pretreatment": "Rinse the back of the stain with cold running water. Apply liquid laundry detergent directly to the stain and work in gently.",
        "wash": "Machine wash warm with oxygen bleach (OxiClean or similar). Use the hottest water the fabric allows.",
        "dry": "Air dry first — check stain is completely gone before putting in dryer. Heat sets wine stains permanently.",
        "warnings": "Never use bar soap — it sets the stain. Never hot water before the stain is out. Never dry until stain is gone.",
        "alternative": "White wine poured on red wine can help dilute it. Club soda can also work if salt isn't available.",
    },
    ("red_wine", "polyester_synthetic"): {
        "urgency": "ASAP — within 10 minutes",
        "immediate": "Blot excess. Flush with cold club soda or cold water from the back.",
        "pretreatment": "Apply a paste of baking soda and water. Let dry, brush off. Apply white vinegar if stain remains.",
        "wash": "Machine wash warm with oxygen bleach (non-chlorine).",
        "dry": "Air dry and check. Heat can set the stain.",
        "warnings": "No chlorine bleach — it damages synthetics. Test vinegar on an inconspicuous area first.",
        "alternative": "Hydrogen peroxide (3%) dabbed on can lift stubborn wine stains from white synthetics.",
    },
    ("red_wine", "silk"): {
        "urgency": "Immediate — silk absorbs fast",
        "immediate": "Blot gently with a clean white cloth. Do NOT rub or apply salt (abrasive to silk).",
        "pretreatment": "Dab with a mixture of 1 part white vinegar to 2 parts cold water. Test on a hidden seam first.",
        "wash": "Hand wash in cold water with gentle silk detergent (like Woolite).",
        "dry": "Lay flat on a towel, roll up to absorb moisture, then air dry away from direct sunlight.",
        "warnings": "No bleach of any kind. No twisting or wringing. No dryer. Dry clean if the garment is labeled 'dry clean only'.",
        "alternative": "Take to a dry cleaner immediately for valuable silk items.",
    },
    ("red_wine", "wool"): {
        "urgency": "Immediate",
        "immediate": "Blot gently with a clean cloth. Flush with cold water from the back.",
        "pretreatment": "Apply a solution of 1 part white vinegar to 2 parts cold water. Blot, don't rub.",
        "wash": "Hand wash in cold water with wool-safe detergent (like Eucalan or Woolite).",
        "dry": "Lay flat on a towel, reshape, air dry. No heat.",
        "warnings": "No hot water (felts wool). No bleach. No wringing. No dryer. Vinegar helps neutralize the wine pigments.",
        "alternative": "Dry clean for heirloom or delicate wool items.",
    },
    ("red_wine", "denim"): {
        "urgency": "Within 15 minutes",
        "immediate": "Blot excess. Pour salt on the stain to draw out wine. Let sit 5 minutes, brush off.",
        "pretreatment": "Rinse inside-out under cold water. Apply laundry detergent directly and scrub gently with a soft brush.",
        "wash": "Machine wash cold or warm inside-out with oxygen bleach.",
        "dry": "Air dry and check. Repeat if needed before machine drying.",
        "warnings": "Test bleach alternative on a hidden spot first — denim fades unevenly.",
        "alternative": "Boiling water poured from height (4-5 feet) can flush wine out of denim — stretch the stained area over a bowl and pour from a kettle.",
    },
    ("red_wine", "upholstery_carpet"): {
        "urgency": "Immediate",
        "immediate": "Blot with a clean cloth — don't rub. Apply salt or baking soda to absorb, let sit 5 minutes, vacuum.",
        "pretreatment": "Mix 1 tbsp dish soap + 1 tbsp white vinegar + 2 cups cold water. Dab onto stain with a cloth, then blot with dry cloth.",
        "wash": "Repeat blotting with clean water until no more wine transfers. Cover with baking soda overnight to absorb remaining moisture and odor.",
        "dry": "Vacuum baking soda. Let air dry completely.",
        "warnings": "Don't oversaturate — you'll push the stain deeper into padding. Never scrub carpet — always blot.",
        "alternative": "Commercial carpet cleaner (like Folex) works well for set-in wine stains.",
    },
    ("red_wine", "leather"): {
        "urgency": "Within 30 minutes",
        "immediate": "Blot immediately with a dry cloth. Don't rub — it spreads the stain into the leather grain.",
        "pretreatment": "Mix mild soap (castile or saddle soap) with distilled water. Dab gently with a soft cloth.",
        "wash": "Wipe clean with a barely damp cloth. Dry immediately with a separate cloth.",
        "dry": "Air dry away from heat. Apply leather conditioner after fully dry.",
        "warnings": "No soaking leather. No vinegar on leather (damages finish). No salt (abrasive). For aniline leather, call a professional.",
        "alternative": "Commercial leather stain remover (like Lexol) or saddle soap for tougher spots.",
    },

    # ── Coffee / Tea ──────────────────────────────────────────
    ("coffee_tea", "cotton_linen"): {
        "urgency": "Within 30 minutes — older stains set",
        "immediate": "Blot fresh spill. Flush with cold water from the back of the fabric.",
        "pretreatment": "Apply liquid laundry detergent directly. For set-in stains: make a paste of baking soda and water, let sit 15 min, brush off.",
        "wash": "Machine wash warm with oxygen bleach. For old stains: soak in oxygen bleach solution for 1 hour before washing.",
        "dry": "Air dry to verify stain is gone. Heat sets coffee stains permanently.",
        "warnings": "Never use soap on coffee stains — it can set them. Hot water before treatment also sets the stain.",
        "alternative": "White vinegar dabbed on the stain can help break down coffee tannins.",
    },
    ("coffee_tea", "polyester_synthetic"): {
        "urgency": "Within 1 hour",
        "immediate": "Blot, then flush with cold water.",
        "pretreatment": "Apply dish soap directly, work in gently. Rinse with cold water.",
        "wash": "Machine wash warm with oxygen bleach (non-chlorine).",
        "dry": "Air dry. Repeat if necessary.",
        "warnings": "Avoid hot water which can set tannin stains in synthetics.",
        "alternative": "A dab of rubbing alcohol can help break down set-in coffee on white synthetics.",
    },
    ("coffee_tea", "silk"): {
        "urgency": "ASAP",
        "immediate": "Blot gently. Flush with cold water.",
        "pretreatment": "Dab with diluted white vinegar (1:3 with water). Test first on hidden area.",
        "wash": "Hand wash in cold water with gentle silk detergent.",
        "dry": "Roll in towel, air dry flat.",
        "warnings": "No bleach, no heat, no rubbing. Dry clean for valuable silk.",
        "alternative": "Take to dry cleaner if stain has already dried.",
    },
    ("coffee_tea", "wool"): {
        "urgency": "ASAP",
        "immediate": "Blot, flush with cold water.",
        "pretreatment": "Apply glycerin (available at pharmacies) or diluted white vinegar. Let sit 15 min.",
        "wash": "Hand wash cold with wool-safe detergent.",
        "dry": "Lay flat, reshape, air dry.",
        "warnings": "No hot water, no bleach, no heat. Glycerin is gentler than vinegar on wool.",
        "alternative": "Dry clean for delicate wool items.",
    },
    ("coffee_tea", "denim"): {
        "urgency": "Within 30 minutes",
        "immediate": "Blot, rinse inside-out with cold water.",
        "pretreatment": "Apply laundry detergent, scrub gently with a soft brush.",
        "wash": "Machine wash inside-out with oxygen bleach.",
        "dry": "Air dry to check. Repeat if needed.",
        "warnings": "Coffee on denim can be stubborn — multiple treatments may be needed.",
        "alternative": "A soak in warm water with oxygen bleach for 30 min before washing.",
    },
    ("coffee_tea", "upholstery_carpet"): {
        "urgency": "Within 1 hour",
        "immediate": "Blot thoroughly with paper towels or a clean cloth.",
        "pretreatment": "Mix 1 tbsp dish soap + 1 tbsp white vinegar + 2 cups water. Dab on stain, blot with dry cloth. Repeat.",
        "wash": "Rinse by blotting with plain water. Cover with baking soda for 15 min, vacuum.",
        "dry": "Air dry completely. Vacuum residue.",
        "warnings": "Don't oversaturate carpet padding. Blot, don't scrub.",
        "alternative": "Enzyme cleaner (like Nature's Miracle) works well on set-in coffee stains.",
    },
    ("coffee_tea", "leather"): {
        "urgency": "Within 30 minutes",
        "immediate": "Blot immediately. Don't rub.",
        "pretreatment": "Mix mild soap with distilled water. Dab gently.",
        "wash": "Wipe with barely damp cloth, dry immediately.",
        "dry": "Air dry, then apply leather conditioner.",
        "warnings": "No soaking. No vinegar on leather.",
        "alternative": "Saddle soap for set-in coffee stains on leather.",
    },

    # ── Grease / Oil ──────────────────────────────────────────
    ("grease_oil", "cotton_linen"): {
        "urgency": "Treat before washing — heat sets grease permanently",
        "immediate": "Scrape off excess. Cover the stain with cornstarch, baking soda, or talcum powder to absorb oil. Let sit 15-30 min, brush off.",
        "pretreatment": "Apply dish soap (Dawn works best — it cuts grease) directly to stain. Work in gently. Let sit 5-10 min. Rinse with hot water.",
        "wash": "Machine wash in HOTTEST water the fabric allows with heavy-duty detergent. Add a degreasing booster if possible.",
        "dry": "Air dry and check. If any trace remains, repeat pretreatment. NEVER dry until completely gone.",
        "warnings": "Heat bakes oil into fabric permanently. The stain may look gone when wet but reappear after drying — check carefully.",
        "alternative": "Lestoil or a paste of baking soda + dish soap for stubborn grease. WD-40 can help break down set-in grease (then treat with dish soap).",
    },
    ("grease_oil", "polyester_synthetic"): {
        "urgency": "Before washing",
        "immediate": "Scrape excess. Apply cornstarch or baking soda, let sit 15 min, brush off.",
        "pretreatment": "Dawn dish soap directly on stain. Work in gently. Rinse with warm water (not hot — synthetics are heat-sensitive).",
        "wash": "Machine wash warm with heavy-duty detergent.",
        "dry": "Air dry and verify.",
        "warnings": "Hot water can set oil into synthetics. No dryer until stain is gone.",
        "alternative": "Rubbing alcohol can help cut grease on synthetics. Test first.",
    },
    ("grease_oil", "silk"): {
        "urgency": "Before washing — silk is fragile",
        "immediate": "Scrape off excess. Sprinkle cornstarch or talcum powder, let sit 30 min, brush off gently.",
        "pretreatment": "Dab with a tiny amount of mild dish soap diluted in cold water. Work very gently. Rinse with cold water.",
        "wash": "Hand wash cold with gentle silk detergent. For stubborn spots, dry clean instead.",
        "dry": "Roll in towel, air dry flat.",
        "warnings": "Silk is very delicate with grease — rubbing can damage fibers. Dry clean for valuable items.",
        "alternative": "Take to dry cleaner — they have solvent-based cleaners safe for silk.",
    },
    ("grease_oil", "wool"): {
        "urgency": "Before washing",
        "immediate": "Scrape excess. Apply cornstarch, let sit 30 min, brush off.",
        "pretreatment": "Dab with mild dish soap in cold water. Work gently. Rinse with cold water.",
        "wash": "Hand wash cold with wool-safe detergent.",
        "dry": "Lay flat, reshape, air dry.",
        "warnings": "No hot water. No heat. Wool absorbs oil deeply — repeated treatments may be needed.",
        "alternative": "Dry cleaning solvent (like K2r Spot Lifter) for wool garments.",
    },
    ("grease_oil", "denim"): {
        "urgency": "Before washing — heat sets it",
        "immediate": "Scrape excess. Cover with cornstarch or baking soda, let sit 15-20 min, brush off.",
        "pretreatment": "Apply Dawn dish soap directly, scrub gently with a soft brush. Let sit 10 min. Rinse with warm water.",
        "wash": "Machine wash warm with heavy-duty detergent.",
        "dry": "Air dry and check. Repeat if needed before machine drying.",
        "warnings": "Grease on denim is very visible — be thorough. Heat sets it permanently.",
        "alternative": "A paste of baking soda and hydrogen peroxide for white denim.",
    },
    ("grease_oil", "upholstery_carpet"): {
        "urgency": "ASAP — oil spreads in fibers",
        "immediate": "Scrape off excess. Cover generously with baking soda or cornstarch. Let sit 30-60 min (overnight for heavy stains). Vacuum thoroughly.",
        "pretreatment": "Apply a few drops of dish soap, work in with a damp cloth. Blot with dry cloth. Repeat until no oil transfers.",
        "wash": "Rinse by blotting with clean water. Cover with baking soda again for 15 min, vacuum.",
        "dry": "Air dry completely.",
        "warnings": "Don't rub — it spreads the oil. Don't use steam cleaner — heat sets oil in carpet.",
        "alternative": "Commercial upholstery cleaner or Folex for stubborn spots.",
    },
    ("grease_oil", "leather"): {
        "urgency": "Within 1 hour",
        "immediate": "Blot excess oil. Don't rub.",
        "pretreatment": "Apply cornstarch or baking soda to absorb oil. Let sit 2-3 hours or overnight. Brush off gently.",
        "wash": "Wipe with a damp cloth with mild saddle soap. Dry immediately.",
        "dry": "Air dry, then apply leather conditioner (oil can dry out leather).",
        "warnings": "Don't use dish soap on leather — it strips the finish. Never soak.",
        "alternative": "Commercial leather cleaner (like Lexol) for oil stains.",
    },

    # ── Blood ─────────────────────────────────────────────────
    ("blood", "cotton_linen"): {
        "urgency": "Cold water ONLY — hot water sets blood permanently",
        "immediate": "Flush with COLD running water immediately. Hot water cooks the protein into the fabric.",
        "pretreatment": "Soak in cold salt water (1 tbsp salt per cup water) for 30 min. Apply hydrogen peroxide (3%) to remaining stain — it fizzes and lifts blood. Rinse with cold water.",
        "wash": "Machine wash COLD with heavy-duty detergent. Add oxygen bleach for white fabrics.",
        "dry": "Air dry and check. Repeat before drying if needed.",
        "warnings": "NEVER use hot water on blood — it sets the protein permanently. No dryer until stain is completely gone.",
        "alternative": "Meat tenderizer (contains enzymes that break down blood protein) — make a paste with cold water, apply 30 min. Saliva also works for small fresh spots.",
    },
    ("blood", "polyester_synthetic"): {
        "urgency": "Cold water ASAP",
        "immediate": "Flush with cold running water from the back of the fabric.",
        "pretreatment": "Soak in cold salt water. Apply hydrogen peroxide (3%) if fabric is colorfast. Rinse with cold water.",
        "wash": "Machine wash cold with detergent.",
        "dry": "Air dry and verify.",
        "warnings": "No hot water. Test hydrogen peroxide on a hidden spot first.",
        "alternative": "Enzyme cleaner (like OxiClean or Nature's Miracle) breaks down blood proteins.",
    },
    ("blood", "silk"): {
        "urgency": "Cold water immediately",
        "immediate": "Flush with cold water. Don't rub.",
        "pretreatment": "Soak in cold salt water (mild) for 15 min. Dab with hydrogen peroxide (test first on hidden seam). Rinse with cold water.",
        "wash": "Hand wash cold with gentle silk detergent.",
        "dry": "Roll in towel, air dry flat.",
        "warnings": "No hot water. No bleach. Silk is fragile when wet — handle gently. Dry clean for valuables.",
        "alternative": "Take to dry cleaner immediately for silk blood stains.",
    },
    ("blood", "wool"): {
        "urgency": "Cold water immediately",
        "immediate": "Flush with cold water.",
        "pretreatment": "Soak in cold salt water for 15-20 min. Rinse. Apply diluted hydrogen peroxide if safe (test first).",
        "wash": "Hand wash cold with wool-safe detergent.",
        "dry": "Lay flat, reshape, air dry.",
        "warnings": "No hot water, no heat, no bleach. Enzyme cleaners can damage wool.",
        "alternative": "Dry clean for wool blood stains.",
    },
    ("blood", "denim"): {
        "urgency": "Cold water ASAP",
        "immediate": "Flush with cold running water from the back.",
        "pretreatment": "Soak in cold salt water for 30 min. Apply hydrogen peroxide (test for colorfastness first). Scrub gently.",
        "wash": "Machine wash cold with detergent.",
        "dry": "Air dry and check.",
        "warnings": "No hot water. Test hydrogen peroxide on denim — it can lighten indigo.",
        "alternative": "Enzyme soak (OxiClean) for set-in blood on denim.",
    },
    ("blood", "upholstery_carpet"): {
        "urgency": "Cold water ASAP",
        "immediate": "Blot with cold water on a clean cloth — don't rub.",
        "pretreatment": "Mix 1 tbsp salt + 1 cup cold water. Dab onto stain, blot. Apply hydrogen peroxide (test first), let fizz, blot.",
        "wash": "Blot with cold water repeatedly until no blood transfers.",
        "dry": "Cover with salt or baking soda to draw out remaining moisture. Vacuum when dry.",
        "warnings": "Never use hot water or steam cleaner on blood stains.",
        "alternative": "Enzyme cleaner for set-in blood on carpets.",
    },
    ("blood", "leather"): {
        "urgency": "Cold water ASAP",
        "immediate": "Blot with a cold damp cloth. Don't rub.",
        "pretreatment": "Dab with a cotton ball dipped in hydrogen peroxide (test first). Let fizz, wipe clean with damp cloth.",
        "wash": "Wipe with mild soap solution, dry immediately.",
        "dry": "Air dry, then apply leather conditioner.",
        "warnings": "No hot water. No soaking. Hydrogen peroxide may lighten some leather finishes.",
        "alternative": "Saddle soap for stubborn blood on leather.",
    },

    # ── Ink ────────────────────────────────────────────────────
    ("ink", "cotton_linen"): {
        "urgency": "Treat before drying — ink sets fast",
        "immediate": "Place a paper towel under the stain. Dab with rubbing alcohol (isopropyl 70%+) — the ink should transfer to the towel. Keep moving to a clean area of the towel.",
        "pretreatment": "Apply hairspray (high alcohol content) or hand sanitizer. Let sit 5 min. Blot with alcohol. Rinse with cold water.",
        "wash": "Machine wash warm with oxygen bleach. Check before drying.",
        "dry": "Air dry and verify stain is gone before machine drying.",
        "warnings": "Don't rub ink — it spreads. Use blotting motion only. Test alcohol on a hidden area first.",
        "alternative": "Milk soak — submerge stained area in milk overnight. The proteins help lift ink. Works best on ballpoint ink.",
    },
    ("ink", "polyester_synthetic"): {
        "urgency": "ASAP",
        "immediate": "Blot with rubbing alcohol (test first — alcohol can damage some synthetics).",
        "pretreatment": "Dab with hand sanitizer. Let sit 5 min. Blot with cold water.",
        "wash": "Machine wash warm with detergent.",
        "dry": "Air dry and check.",
        "warnings": "Test alcohol on hidden area first — some synthetics react poorly. No bleach.",
        "alternative": "Hairspray works well on synthetic fabrics for ink.",
    },
    ("ink", "silk"): {
        "urgency": "Professional dry clean recommended",
        "immediate": "Blot with a clean cloth. Do NOT use alcohol on silk — it can damage the fibers.",
        "pretreatment": "Dab with a mixture of 1 part white vinegar to 2 parts water. Test first.",
        "wash": "Hand wash cold with gentle silk detergent if vinegar worked. Otherwise, take to dry cleaner.",
        "dry": "Air dry flat.",
        "warnings": "No alcohol on silk. No rubbing. Dry clean is safest for ink on silk.",
        "alternative": "Dry cleaning solvent (like K2r) or take to professional.",
    },
    ("ink", "wool"): {
        "urgency": "ASAP but gentle",
        "immediate": "Blot excess. Dab with rubbing alcohol (test first on hidden area).",
        "pretreatment": "Apply glycerin (from pharmacy) to loosen ink. Let sit 30 min. Blot with alcohol.",
        "wash": "Hand wash cold with wool-safe detergent.",
        "dry": "Lay flat, air dry.",
        "warnings": "Alcohol can damage some wool. Test first. No heat.",
        "alternative": "Dry clean for valuable wool items with ink stains.",
    },
    ("ink", "denim"): {
        "urgency": "Before drying",
        "immediate": "Blot with rubbing alcohol from the back of the fabric.",
        "pretreatment": "Apply hand sanitizer, let sit 5-10 min. Scrub gently with a soft brush. Rinse with cold water.",
        "wash": "Machine wash warm with detergent.",
        "dry": "Air dry and check.",
        "warnings": "Alcohol may slightly lighten indigo — test on a hidden spot first.",
        "alternative": "Hairspray for ballpoint ink on denim. Nail polish remover (acetone-free) for permanent marker — test first.",
    },
    ("ink", "upholstery_carpet"): {
        "urgency": "ASAP",
        "immediate": "Blot excess. Dab with rubbing alcohol on a clean cloth — don't saturate the padding.",
        "pretreatment": "Apply hand sanitizer, let sit 5 min, blot. Repeat.",
        "wash": "Blot with cold water to rinse. Cover with baking soda for 15 min, vacuum.",
        "dry": "Air dry completely.",
        "warnings": "Don't oversaturate carpet padding with alcohol. Blot, don't rub.",
        "alternative": "Commercial ink remover (like Carbona Stain Devil #2 for ink).",
    },
    ("ink", "leather"): {
        "urgency": "ASAP — ink absorbs into leather",
        "immediate": "Blot with a dry cloth. Don't rub — it spreads the ink into the grain.",
        "pretreatment": "Dab with rubbing alcohol on a cotton swab (test first). The ink should lift onto the swab. Replace swab frequently.",
        "wash": "Wipe with mild soap solution. Dry immediately.",
        "dry": "Air dry, then apply leather conditioner.",
        "warnings": "Alcohol dries leather — condition immediately after. For aniline leather, call a professional.",
        "alternative": "Magic eraser (melamine foam) can lift ink from finished leather — test first.",
    },

    # ── Grass ──────────────────────────────────────────────────
    ("grass", "cotton_linen"): {
        "urgency": "Pre-treat before washing — grass stains set with heat",
        "immediate": "Rinse with cold water to remove loose chlorophyll.",
        "pretreatment": "Apply liquid laundry detergent directly to the stain. Work in gently. For stubborn stains: make a paste of baking soda and white vinegar, apply, let sit 15 min, scrub gently.",
        "wash": "Machine wash warm with oxygen bleach. For heavy stains, soak in oxygen bleach solution for 1 hour before washing.",
        "dry": "Air dry and check. Grass stains often need a second treatment.",
        "warnings": "No hot water before treatment — it sets chlorophyll. No dryer until stain is gone.",
        "alternative": "Rubbing alcohol can break down grass chlorophyll. Apply with a cotton ball, blot, then wash.",
    },
    ("grass", "polyester_synthetic"): {
        "urgency": "Pre-treat before washing",
        "immediate": "Rinse with cold water.",
        "pretreatment": "Apply laundry detergent, work in. Rinse. For set-in stains: apply rubbing alcohol (test first), blot.",
        "wash": "Machine wash warm with oxygen bleach.",
        "dry": "Air dry.",
        "warnings": "Test alcohol on hidden area first.",
        "alternative": "Enzyme pre-treater (like Shout) for grass on synthetics.",
    },
    ("grass", "silk"): {
        "urgency": "Gentle treatment",
        "immediate": "Blot with cold water. Don't rub.",
        "pretreatment": "Dab with diluted white vinegar (1:2 with water). Test first on hidden seam.",
        "wash": "Hand wash cold with gentle silk detergent.",
        "dry": "Roll in towel, air dry flat.",
        "warnings": "No bleach, no alcohol on silk, no rubbing. Dry clean if valuable.",
        "alternative": "Take to dry cleaner for grass on silk.",
    },
    ("grass", "wool"): {
        "urgency": "Before washing",
        "immediate": "Rinse with cold water.",
        "pretreatment": "Apply diluted white vinegar (1:2). Let sit 10 min. Blot. Rinse with cold water.",
        "wash": "Hand wash cold with wool-safe detergent.",
        "dry": "Lay flat, reshape, air dry.",
        "warnings": "No hot water, no bleach, no rubbing.",
        "alternative": "Glycerin dabbed on grass stain, let sit 30 min, then hand wash.",
    },
    ("grass", "denim"): {
        "urgency": "Pre-treat before washing",
        "immediate": "Rinse inside-out with cold water.",
        "pretreatment": "Apply laundry detergent directly, scrub with a soft brush. For stubborn stains: apply rubbing alcohol, blot, rinse.",
        "wash": "Machine wash inside-out with oxygen bleach.",
        "dry": "Air dry and check.",
        "warnings": "Grass on knees/seat of jeans can be stubborn — multiple treatments may be needed.",
        "alternative": "Enzyme pre-treater soak for 30 min before washing.",
    },
    ("grass", "upholstery_carpet"): {
        "urgency": "Before it dries",
        "immediate": "Blot with cold water on a clean cloth.",
        "pretreatment": "Mix 1 tbsp dish soap + 1 tbsp white vinegar + 2 cups water. Dab, blot. Repeat.",
        "wash": "Rinse by blotting with clean water.",
        "dry": "Air dry, vacuum.",
        "warnings": "Don't oversaturate. Blot, don't rub.",
        "alternative": "Enzyme cleaner for set-in grass stains.",
    },
    ("grass", "leather"): {
        "urgency": "ASAP",
        "immediate": "Blot with a damp cloth. Don't rub.",
        "pretreatment": "Mix mild soap with distilled water. Dab gently.",
        "wash": "Wipe clean with damp cloth, dry immediately.",
        "dry": "Air dry, then condition.",
        "warnings": "No soaking. No harsh chemicals.",
        "alternative": "Saddle soap for grass on leather.",
    },

    # ── Chocolate ──────────────────────────────────────────────
    ("chocolate", "cotton_linen"): {
        "urgency": "Pre-treat before washing",
        "immediate": "Scrape off excess chocolate with a dull knife. Flush with cold water.",
        "pretreatment": "Apply liquid laundry detergent or dish soap directly. Work in gently. Let sit 5 min. Rinse.",
        "wash": "Machine wash warm with oxygen bleach.",
        "dry": "Air dry and check before drying.",
        "warnings": "No hot water initially — it melts chocolate deeper into fibers.",
        "alternative": "Coconut oil or butter can help loosen set-in chocolate (then treat with dish soap to remove oil).",
    },
    ("chocolate", "polyester_synthetic"): {
        "urgency": "Pre-treat",
        "immediate": "Scrape excess. Flush with cold water.",
        "pretreatment": "Apply dish soap, work in, rinse with warm water.",
        "wash": "Machine wash warm.",
        "dry": "Air dry.",
        "warnings": "Hot water sets chocolate into synthetics.",
        "alternative": "Apply laundry pre-treater spray.",
    },
    ("chocolate", "silk"): {
        "urgency": "Gentle treatment",
        "immediate": "Scrape off excess gently. Blot with cold water.",
        "pretreatment": "Dab with diluted dish soap in cold water. Work gently. Rinse.",
        "wash": "Hand wash cold with gentle detergent.",
        "dry": "Roll in towel, air dry flat.",
        "warnings": "No rubbing. No bleach. Dry clean for valuable silk.",
        "alternative": "Dry cleaner for chocolate on silk.",
    },
    ("chocolate", "wool"): {
        "urgency": "Pre-treat",
        "immediate": "Scrape excess. Flush with cold water.",
        "pretreatment": "Apply mild dish soap in cold water. Work gently. Rinse.",
        "wash": "Hand wash cold with wool-safe detergent.",
        "dry": "Lay flat, reshape, air dry.",
        "warnings": "No hot water, no heat.",
        "alternative": "Glycerin dab on set-in chocolate, let sit, then wash.",
    },
    ("chocolate", "denim"): {
        "urgency": "Pre-treat",
        "immediate": "Scrape excess. Rinse inside-out with cold water.",
        "pretreatment": "Apply laundry detergent, scrub gently.",
        "wash": "Machine wash warm with detergent.",
        "dry": "Air dry and check.",
        "warnings": "No hot water initially.",
        "alternative": "Oxygen bleach soak for stubborn chocolate on denim.",
    },
    ("chocolate", "upholstery_carpet"): {
        "urgency": "Before it dries",
        "immediate": "Scrape off excess. Blot with cold water.",
        "pretreatment": "Mix dish soap + water. Dab, blot. Repeat.",
        "wash": "Blot with clean water. Cover with baking soda, vacuum.",
        "dry": "Air dry.",
        "warnings": "Don't rub chocolate into carpet fibers.",
        "alternative": "Enzyme cleaner for set-in chocolate.",
    },
    ("chocolate", "leather"): {
        "urgency": "Within 1 hour",
        "immediate": "Scrape excess. Blot with damp cloth.",
        "pretreatment": "Mild soap solution, dab gently.",
        "wash": "Wipe clean, dry immediately.",
        "dry": "Air dry, condition.",
        "warnings": "No soaking. No heat.",
        "alternative": "Saddle soap for chocolate on leather.",
    },

    # ── Tomato Sauce ───────────────────────────────────────────
    ("tomato_sauce", "cotton_linen"): {
        "urgency": "Treat before drying — the red pigment (lycopene) sets",
        "immediate": "Scrape off excess. Flush with COLD water from the back. Don't rub — it pushes pigment deeper.",
        "pretreatment": "Apply liquid laundry detergent directly. Let sit 5 min. Rinse with cold water. For stubborn spots: apply white vinegar, let sit 10 min, rinse.",
        "wash": "Machine wash warm with oxygen bleach. Check before drying.",
        "dry": "Air dry and verify stain is gone. Heat sets tomato stains.",
        "warnings": "No hot water before treatment. No soap and hot water together — that cooks the stain. Never put in dryer until stain is completely gone.",
        "alternative": "Dish soap works well for cutting through the oil in tomato sauce. Hydrogen peroxide (3%) can help on white fabrics.",
    },
    ("tomato_sauce", "polyester_synthetic"): {
        "urgency": "Pre-treat before washing",
        "immediate": "Scrape excess. Flush with cold water.",
        "pretreatment": "Apply dish soap, work in. Rinse with cold water.",
        "wash": "Machine wash warm with detergent.",
        "dry": "Air dry and check.",
        "warnings": "No hot water. No bleach on synthetics.",
        "alternative": "White vinegar dab for set-in tomato on synthetics.",
    },
    ("tomato_sauce", "silk"): {
        "urgency": "ASAP — gentle",
        "immediate": "Scrape gently. Blot with cold water.",
        "pretreatment": "Dab with diluted white vinegar (1:2). Test first on hidden seam.",
        "wash": "Hand wash cold with gentle silk detergent.",
        "dry": "Roll in towel, air dry flat.",
        "warnings": "No rubbing. No bleach. Dry clean for valuable silk.",
        "alternative": "Dry cleaner for tomato on silk.",
    },
    ("tomato_sauce", "wool"): {
        "urgency": "Pre-treat",
        "immediate": "Scrape excess. Blot with cold water.",
        "pretreatment": "Dab with diluted white vinegar (1:2). Let sit 10 min. Rinse with cold water.",
        "wash": "Hand wash cold with wool-safe detergent.",
        "dry": "Lay flat, reshape, air dry.",
        "warnings": "No hot water, no heat, no bleach.",
        "alternative": "Glycerin dab for set-in tomato on wool.",
    },
    ("tomato_sauce", "denim"): {
        "urgency": "Pre-treat",
        "immediate": "Scrape excess. Rinse inside-out with cold water.",
        "pretreatment": "Apply dish soap, scrub gently. Rinse.",
        "wash": "Machine wash warm with oxygen bleach.",
        "dry": "Air dry and check.",
        "warnings": "No hot water initially.",
        "alternative": "White vinegar for stubborn tomato on denim.",
    },
    ("tomato_sauce", "upholstery_carpet"): {
        "urgency": "ASAP",
        "immediate": "Scrape excess. Blot with cold water — don't rub.",
        "pretreatment": "Mix dish soap + cold water. Dab, blot. Repeat. Apply white vinegar, blot.",
        "wash": "Rinse by blotting with clean water.",
        "dry": "Cover with baking soda, vacuum when dry.",
        "warnings": "Don't oversaturate. Blot only.",
        "alternative": "Enzyme cleaner for set-in tomato sauce on carpet.",
    },
    ("tomato_sauce", "leather"): {
        "urgency": "Within 30 minutes",
        "immediate": "Scrape excess. Blot with damp cloth.",
        "pretreatment": "Mild soap solution, dab gently.",
        "wash": "Wipe clean with damp cloth, dry immediately.",
        "dry": "Air dry, then condition.",
        "warnings": "No soaking. No vinegar on leather.",
        "alternative": "Saddle soap for tomato on leather.",
    },

    # ── Sweat / Deodorant ──────────────────────────────────────
    ("sweat", "cotton_linen"): {
        "urgency": "Pre-treat before washing — old sweat stains yellow and set",
        "immediate": "Rinse with cold water.",
        "pretreatment": "Make a paste of baking soda and water (or baking soda + hydrogen peroxide for white fabrics). Apply to stain, let sit 30 min. Scrub gently. For yellowed underarm stains: make a solution of 4 tbsp hydrogen peroxide + 2 tbsp baking soda + 1 tbsp dish soap. Apply, let sit 1 hour, rinse.",
        "wash": "Machine wash warm with oxygen bleach. For white cottons, use chlorine bleach occasionally.",
        "dry": "Air dry in sunlight — UV helps bleach sweat stains naturally.",
        "warnings": "Deodorant buildup requires repeated treatments. Avoid antiperspirants with aluminum on light fabrics — they cause yellowing.",
        "alternative": "White vinegar soak (1 part vinegar to 4 parts water) for 30 min before washing. Aspirin crushed and dissolved in warm water can also help.",
    },
    ("sweat", "polyester_synthetic"): {
        "urgency": "Pre-treat",
        "immediate": "Rinse with cold water.",
        "pretreatment": "Baking soda paste, let sit 30 min. Rinse. For deodorant buildup: rubbing alcohol on a cloth, dab.",
        "wash": "Machine wash warm with enzyme detergent.",
        "dry": "Air dry. Sunlight helps.",
        "warnings": "No chlorine bleach on synthetics. Deodorant buildup on synthetics is common — use a sport detergent periodically.",
        "alternative": "Distilled white vinegar in the rinse cycle helps remove deodorant residue.",
    },
    ("sweat", "silk"): {
        "urgency": "Gentle treatment",
        "immediate": "Blot with cold water.",
        "pretreatment": "Dab with diluted white vinegar (1:3). Test first. Rinse with cold water.",
        "wash": "Hand wash cold with gentle silk detergent.",
        "dry": "Roll in towel, air dry flat.",
        "warnings": "No baking soda on silk (abrasive). No bleach. Sweat damages silk over time — wash promptly.",
        "alternative": "Dry clean silk items with sweat stains.",
    },
    ("sweat", "wool"): {
        "urgency": "Pre-treat",
        "immediate": "Blot with cold water.",
        "pretreatment": "Dab with diluted white vinegar (1:2). Let sit 15 min. Rinse with cold water.",
        "wash": "Hand wash cold with wool-safe detergent.",
        "dry": "Lay flat, reshape, air dry.",
        "warnings": "No hot water, no heat, no bleach.",
        "alternative": "Steam cleaning (garment steamer) can help refresh wool with light sweat.",
    },
    ("sweat", "denim"): {
        "urgency": "Pre-treat",
        "immediate": "Rinse inside-out with cold water.",
        "pretreatment": "Baking soda paste, scrub gently. Rinse.",
        "wash": "Machine wash inside-out with enzyme detergent.",
        "dry": "Air dry.",
        "warnings": "Frequent washing fades denim — spot treat when possible.",
        "alternative": "White vinegar in the wash helps deodorize and remove sweat residue.",
    },
    ("sweat", "upholstery_carpet"): {
        "urgency": "Pre-treat",
        "immediate": "Blot with clean cloth.",
        "pretreatment": "Mix white vinegar + water (1:3). Dab, blot. Repeat with mild dish soap solution.",
        "wash": "Blot with clean water.",
        "dry": "Air dry completely.",
        "warnings": "Don't oversaturate upholstery padding.",
        "alternative": "Enzyme cleaner (like Nature's Miracle) for set-in sweat odors.",
    },
    ("sweat", "leather"): {
        "urgency": "ASAP — salt from sweat damages leather",
        "immediate": "Wipe with a barely damp cloth.",
        "pretreatment": "Mix 1 part white vinegar to 3 parts distilled water. Dab on sweat mark, wipe clean with damp cloth.",
        "wash": "Wipe with saddle soap solution. Dry immediately.",
        "dry": "Air dry, then apply leather conditioner.",
        "warnings": "Don't oversaturate. Vinegar can damage some finishes — test first.",
        "alternative": "Commercial leather cleaner for persistent sweat marks.",
    },

    # ── Urine / Pet Stains ─────────────────────────────────────
    ("urine", "cotton_linen"): {
        "urgency": "ASAP — odor develops as bacteria break down urea",
        "immediate": "Blot up as much as possible with paper towels or a clean cloth.",
        "pretreatment": "Rinse with cold water. Apply white vinegar (full strength) to neutralize ammonia. Let sit 10 min. Blot. Then apply a paste of baking soda and hydrogen peroxide (3%), let sit 30 min.",
        "wash": "Machine wash cold with enzyme detergent (like Tide with Oxi). Add 1 cup white vinegar to the rinse cycle to remove odors.",
        "dry": "Air dry. Check for odor before machine drying — heat sets both stain and smell.",
        "warnings": "No hot water — it cooks the proteins and sets the smell. No ammonia-based cleaners (they react with urine). Enzyme cleaners are best for urine.",
        "alternative": "Commercial enzyme cleaner (Nature's Miracle, Rocco & Roxie) specifically formulated for urine. For old set-in stains: oxygen bleach soak for 2+ hours.",
    },
    ("urine", "polyester_synthetic"): {
        "urgency": "ASAP",
        "immediate": "Blot excess.",
        "pretreatment": "Apply white vinegar, let sit 10 min, blot. Apply enzyme cleaner, let sit 15 min.",
        "wash": "Machine wash cold with enzyme detergent + 1 cup vinegar in rinse cycle.",
        "dry": "Air dry and check.",
        "warnings": "No hot water. No bleach. Enzyme cleaner is essential for breaking down uric acid.",
        "alternative": "Baking soda soak for 30 min before washing.",
    },
    ("urine", "silk"): {
        "urgency": "Professional cleaning recommended",
        "immediate": "Blot gently with cold water. Don't rub.",
        "pretreatment": "Dab with diluted white vinegar (1:4 with water). Test first on hidden seam.",
        "wash": "Hand wash cold with gentle silk detergent.",
        "dry": "Roll in towel, air dry flat.",
        "warnings": "Silk is very difficult to fully clean of urine. Dry clean for valuable items.",
        "alternative": "Take to dry cleaner and explain it's a urine stain so they use appropriate treatment.",
    },
    ("urine", "wool"): {
        "urgency": "ASAP",
        "immediate": "Blot excess. Flush with cold water.",
        "pretreatment": "Apply diluted white vinegar (1:2). Let sit 10 min. Blot. Apply enzyme cleaner safe for wool.",
        "wash": "Hand wash cold with wool-safe detergent.",
        "dry": "Lay flat, reshape, air dry.",
        "warnings": "No hot water. No bleach. Some enzyme cleaners damage wool — check label.",
        "alternative": "Dry clean for wool items with urine stains.",
    },
    ("urine", "denim"): {
        "urgency": "ASAP",
        "immediate": "Blot excess. Rinse inside-out with cold water.",
        "pretreatment": "Apply white vinegar, let sit 10 min, blot. Apply enzyme cleaner.",
        "wash": "Machine wash cold with enzyme detergent.",
        "dry": "Air dry and check for odor.",
        "warnings": "No hot water.",
        "alternative": "Baking soda + hydrogen peroxide paste for stubborn urine on denim.",
    },
    ("urine", "upholstery_carpet"): {
        "urgency": "ASAP — especially for pet urine",
        "immediate": "Blot up as much as possible with paper towels (press with weight if needed).",
        "pretreatment": "Apply white vinegar (1:1 with water), let sit 5-10 min. Blot thoroughly. Then apply enzyme cleaner generously, let sit according to label (usually 15 min - overnight).",
        "wash": "Blot with clean water. Cover with baking soda, let dry completely, vacuum.",
        "dry": "Air dry completely. Use a fan or dehumidifier.",
        "warnings": "Don't use steam cleaners — heat sets urine. Don't use ammonia-based cleaners. UV blacklight helps find all spots. Enzyme cleaner must stay wet to work — don't let it dry out during treatment.",
        "alternative": "Hydrogen peroxide (3%) + baking soda + dish soap mixture for set-in stains on light carpets.",
    },
    ("urine", "leather"): {
        "urgency": "ASAP",
        "immediate": "Blot immediately with dry cloth.",
        "pretreatment": "Mix 1 part white vinegar to 3 parts distilled water. Dab on affected area, wipe clean with damp cloth.",
        "wash": "Wipe with saddle soap solution. Dry immediately.",
        "dry": "Air dry, then condition.",
        "warnings": "Don't oversaturate leather. Enzyme cleaners can damage leather finish.",
        "alternative": "Commercial leather cleaner for urine on leather furniture.",
    },
}


def get_treatment(stain_type: str, fabric_group: str) -> dict | None:
    """Look up treatment for a stain+fabric combination.
    Falls back to a generic treatment for the stain type if exact combination not found.
    """
    key = (stain_type, fabric_group)
    if key in TREATMENTS:
        return TREATMENTS[key]

    # Try to find a generic treatment for this stain type (any fabric)
    # by looking for the first entry with this stain type
    for (s_type, _), treatment in TREATMENTS.items():
        if s_type == stain_type:
            return dict(treatment)  # Return a copy

    return None


def get_all_stain_types() -> list[str]:
    """Return all supported stain types."""
    seen = set()
    for stain_type, _ in TREATMENTS:
        seen.add(stain_type)
    return sorted(seen)


def get_all_fabric_groups() -> dict[str, str]:
    """Return fabric group key -> display name mapping."""
    return {k: v["name"] for k, v in FABRIC_GROUPS.items()}


def detect_fabric_group(fabric_description: str) -> str | None:
    """Try to match a fabric description to a fabric group."""
    fabric_lower = fabric_description.lower()
    for keyword, group in FABRIC_KEYWORDS.items():
        if keyword in fabric_lower:
            return group
    return None
