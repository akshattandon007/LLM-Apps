"""EmergencyPrep Agent — finds nearest 24/7 vets and emergency contacts."""


class EmergencyPrepAgent:
    """Locates emergency veterinary services near a given location."""

    def find_nearest_vet(self, location: str) -> dict:
        """Find regular and emergency vets near a location string."""
        import os
        import sys

        _root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if _root not in sys.path:
            sys.path.insert(0, _root)
        from utils.apis import (
            find_24hour_emergency_vet,
            find_nearby_vets,
            geocode_location,
        )

        geo = geocode_location(location)
        if not geo:
            return {
                "status": "error",
                "message": f"Could not geocode location: '{location}'. Try a different format (city, state).",
            }

        results = {
            "location": geo["display_name"],
            "lat": geo["lat"],
            "lon": geo["lon"],
        }

        # Find nearby vets
        vets = find_nearby_vets(geo["lat"], geo["lon"])
        results["nearby_vets"] = vets or []

        # Find 24/7 emergency vets
        emergency = find_24hour_emergency_vet(geo["lat"], geo["lon"])
        results["emergency_vets"] = emergency or []

        # Compose readable summary
        lines = [f"📍 Location: {geo['display_name']}"]
        if results["emergency_vets"]:
            lines.append("\n🚨 EMERGENCY VETS (24/7):")
            for i, vet in enumerate(results["emergency_vets"][:3], 1):
                lines.append(f"  {i}. {vet['name']}")
                if vet.get("address"):
                    lines.append(f"     📮 {vet['address']}")
                if vet.get("phone"):
                    lines.append(f"     📞 {vet['phone']}")
        else:
            lines.append("\n⚠️ No dedicated 24/7 emergency vets found within 20km.")

        if results["nearby_vets"]:
            lines.append("\n🏥 REGULAR VETS (within 10km):")
            for i, vet in enumerate(results["nearby_vets"][:5], 1):
                lines.append(f"  {i}. {vet['name']}")
                if vet.get("address"):
                    lines.append(f"     📮 {vet['address']}")
        else:
            lines.append("\n⚠️ No nearby vets found within 10km.")

        results["summary"] = "\n".join(lines)
        return results


class EmergencyChecklist:
    """Generates a pet emergency preparedness checklist."""

    @staticmethod
    def generate_checklist() -> list:
        return [
            (
                "🐾 Pet First Aid Kit",
                [
                    "Gauze pads and bandage rolls",
                    "Medical tape",
                    "Antiseptic wipes (pet-safe)",
                    "Digital thermometer",
                    "Muzzle or soft cloth (injured pets may bite)",
                    "Latex/nitrile gloves",
                    "Tweezers for removing debris/splinters",
                    "Saline solution for wound flushing",
                    "Hydrogen peroxide (induce vomiting — vet guidance only)",
                    "Towel or blanket for warmth",
                ],
            ),
            (
                "📋 Documents to Keep Handy",
                [
                    "Vaccination records (rabies, DHPP, etc.)",
                    "Microchip number and registry info",
                    "Vet clinic phone and after-hours number",
                    "Pet insurance policy number",
                    "Current medications list with dosages",
                    "Recent bloodwork/lab results",
                ],
            ),
            (
                "🚗 Evacuation Kit",
                [
                    "7-day supply of pet food and water",
                    "Food/water bowls (collapsible)",
                    "Leash, harness, collar with ID tags",
                    "Crate or carrier labeled with your contact info",
                    "Comfort item (favorite toy, blanket)",
                    "Poop bags and cleanup supplies",
                    "Copies of medical records (waterproof bag)",
                ],
            ),
            (
                "🆘 Emergency Contacts Sheet",
                [
                    "Primary veterinarian",
                    "Nearest 24-hour emergency vet",
                    "Animal poison control (ASPCA: 888-426-4435)",
                    "Pet Poison Helpline (855-764-7661)",
                    "Local animal control / shelter",
                    "Friend/neighbor with pet access (you share keys)",
                ],
            ),
        ]
