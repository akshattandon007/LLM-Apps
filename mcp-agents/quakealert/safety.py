"""
Earthquake safety information — what to do before, during, and after a quake.

Sources: USGS Earthquake Preparedness, Ready.gov, Red Cross.
"""

# Safety tips organised by scenario
SAFETY_TIPS: dict[str, list[str]] = {
    "before": [
        "**Secure heavy items** — Anchor bookshelves, water heaters, TVs, and furniture to walls.",
        "**Know your risk** — Check if you live in a seismic zone (USGS hazard maps).",
        "**Make a plan** — Agree on a meeting point and out-of-state contact with your household.",
        "**Build a kit** — 3-day supply of water (1 gallon/person/day), food, flashlight, radio, first aid, medications.",
        "**Practice 'Drop, Cover, and Hold On'** — The recommended action during shaking.",
        "**Identify safe spots** — Under sturdy desks/tables, away from windows and exterior walls.",
        "**Learn utility shutoffs** — Know how to turn off gas, water, and electricity at the main valve.",
        "**Check your insurance** — Standard homeowner's policies often don't cover earthquake damage.",
        "**Store critical documents** — Keep IDs, insurance policies, and medical records in a fireproof safe or digitally.",
        "**Keep shoes and a flashlight** — Next to your bed in case of nighttime shaking.",
    ],
    "during_indoors": [
        "**DROP** — Drop down to your hands and knees so the shaking doesn't knock you over.",
        "**COVER** — Cover your head and neck under a sturdy table or desk. If none is nearby, cover your head and neck with your arms and crawl next to an interior wall.",
        "**HOLD ON** — Hold on to your shelter (or your position) until the shaking stops.",
        "**Stay inside** — Do NOT run outside during shaking — falling debris causes the most injuries.",
        "**Stay away from** — Windows, glass, exterior doors, tall furniture, hanging objects, and kitchen cabinets.",
        "**If in bed** — Stay there, cover your head with a pillow. Only move if you're under a heavy light fixture.",
        "**If in a wheelchair** — Lock wheels, cover your head, and protect your neck until shaking stops.",
        "**Do NOT use elevators** — Power may fail, trapping you inside.",
    ],
    "during_outdoors": [
        "**Move away from buildings** — Get into an open area away from structures, power lines, and trees.",
        "**Watch for falling debris** — Brick, glass, and signage can fall from buildings.",
        "**If driving** — Pull over to a clear spot, set the parking brake, and stay in the vehicle. Avoid overpasses, bridges, and power lines.",
        "**If near the coast** — Move to higher ground immediately after shaking stops — a tsunami may follow.",
        "**Stay away from cliffs and slopes** — Earthquakes can trigger landslides.",
    ],
    "after": [
        "**Expect aftershocks** — Smaller quakes can follow minutes, hours, or days after the main shock.",
        "**Check for injuries** — Give first aid but do NOT move seriously injured people unless they're in immediate danger.",
        "**Check utilities** — If you smell gas or hear a hiss, open windows and leave immediately. Turn off gas at the main valve only if you suspect a leak.",
        "**Check your home** — Look for structural damage (cracked foundations, broken chimneys, leaning walls). Evacuate if it looks unsafe.",
        "**Stay informed** — Listen to NOAA Weather Radio or local news for emergency instructions.",
        "**Stay out of damaged buildings** — Aftershocks can cause further collapse.",
        "**If near the coast** — If shaking was strong or lasted more than 20 seconds, move inland to high ground. A tsunami may arrive within minutes.",
        "**Use phones sparingly** — Keep lines open for emergencies. Text instead of calling.",
        "**Check on neighbours** — Especially elderly or disabled people who may need assistance.",
        "**Be prepared for the next 24-72 hours** — Roads may be blocked, stores closed, and emergency services overwhelmed.",
    ],
    "mythbusters": [
        "❌ **Myth: Stand in a doorway** — Doorways are no stronger than other parts of a modern house. They expose you to falling debris. **DROP, COVER, HOLD ON** is safer.",
        "❌ **Myth: 'Triangle of Life'** — The theory that you should crouch next to furniture rather than under it is NOT supported by USGS or FEMA. Under a sturdy table is the safest spot.",
        "❌ **Myth: Earthquakes happen only in California** — 42 US states have moderate-to-high seismic risk. The largest US quake was in Alaska (1964, M9.2).",
        "❌ **Myth: Small quakes relieve pressure** — It takes ~1,000 M3 quakes to equal one M6 — far too few to meaningfully release tectonic stress.",
        "❌ **Myth: Animals always predict quakes** — There's no consistent scientific evidence that animals reliably predict earthquakes before they happen.",
        "❌ **Myth: California will fall into the ocean** — The San Andreas Fault moves laterally (side-to-side), not vertically. The Pacific Plate is moving northwest, not sinking.",
    ],
}


def get_tips(topic: str | None = None) -> str:
    """
    Return safety tips as formatted text.

    Parameters
    ----------
    topic : str, optional
        One of: "before", "during_indoors", "during_outdoors", "after", "mythbusters".
        If omitted, returns all sections.
    """
    lines: list[str] = []

    if topic and topic in SAFETY_TIPS:
        section_title = topic.replace("_", " ").title()
        lines.append(f"## 🛡️ Earthquake Safety — {section_title}\n")
        for tip in SAFETY_TIPS[topic]:
            lines.append(f"- {tip}")
        lines.append("")
        lines.append("*Source: USGS, Ready.gov, Red Cross*")
        return "\n".join(lines)

    # All sections
    for section_key, tips in SAFETY_TIPS.items():
        section_title = section_key.replace("_", " ").title()
        lines.append(f"## 🛡️ {section_title}\n")
        for tip in tips:
            lines.append(f"- {tip}")
        lines.append("")

    lines.append("*Source: USGS, Ready.gov, Red Cross*")
    return "\n".join(lines)
