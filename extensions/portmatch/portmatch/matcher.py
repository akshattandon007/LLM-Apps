"""Voltage and plug matching logic for PortMatch."""

from dataclasses import dataclass, field
from typing import Optional

from .database import lookup_country, DEVICE_PRESETS


# Plug type descriptions for user-friendly output
PLUG_DESCRIPTIONS = {
    "A": "Type A (2 flat parallel pins, US/Japan style)",
    "B": "Type B (2 flat pins + round ground, US style)",
    "C": "Type C (2 round pins, Euro style)",
    "D": "Type D (3 round pins in triangle, Old British style)",
    "E": "Type E (2 round pins + hole for ground, French style)",
    "F": "Type F (2 round pins + clips, Schuko style)",
    "G": "Type G (3 rectangular pins in triangle, UK style)",
    "H": "Type H (3 round pins in V-shape, Israeli style)",
    "I": "Type I (2 flat pins in V + optional ground, Australia/China style)",
    "J": "Type J (3 round pins in line, Swiss style)",
    "K": "Type K (2 round pins + hole, Danish style)",
    "L": "Type L (3 round pins in line, Italian style)",
    "M": "Type M (3 round pins in triangle, South African style, large)",
    "N": "Type N (3 round pins in line, Brazilian style)",
    "O": "Type O (2 round pins + hole, Thai style)",
}


@dataclass
class Device:
    """A device the user wants to use abroad."""
    name: str
    plug_type: str          # The plug type the device has (A, B, C, ...)
    voltage_min: int        # Minimum rated voltage (e.g. 100)
    voltage_max: int        # Maximum rated voltage (e.g. 240)
    note: str = ""


@dataclass
class MatchResult:
    """Result of checking one device against a destination country."""
    device_name: str
    needs_adapter: bool
    adapter_description: str
    needs_converter: bool
    converter_description: str
    compatible: bool        # Overall: can this device be used?
    warning: str = ""


@dataclass
class CountryInfo:
    """Electrical info for a destination country."""
    name: str
    plug_types: list[str]
    voltage: int
    frequency: int


def resolve_device(device_ref: str, plug_type: Optional[str] = None,
                   voltage_min: Optional[int] = None,
                   voltage_max: Optional[int] = None) -> Device:
    """Resolve a device reference (preset name or custom).

    If device_ref is a known preset, return that preset's specs.
    Otherwise treat it as a custom device with optional overrides.
    """
    key = device_ref.lower().replace(" ", "-").replace("_", "-")
    if key in DEVICE_PRESETS:
        preset = DEVICE_PRESETS[key]
        return Device(
            name=preset["name"],
            plug_type=plug_type or preset["plug_type"],
            voltage_min=voltage_min or preset["voltage_min"],
            voltage_max=voltage_max or preset["voltage_max"],
            note=preset["note"],
        )
    # Custom device
    return Device(
        name=device_ref,
        plug_type=plug_type or "A",
        voltage_min=voltage_min or 100,
        voltage_max=voltage_max or 240,
        note="Custom device — verify specs on the label",
    )


def match_device(device: Device, country: CountryInfo) -> MatchResult:
    """Check if a device can be used in a destination country.

    Returns a detailed MatchResult covering plug adapter and voltage converter needs.
    """
    # --- Adapter check ---
    device_plug = device.plug_type
    country_plugs = country.plug_types

    if device_plug in country_plugs:
        needs_adapter = False
        adapter_desc = f"✅ No adapter needed — Type {device_plug} is used in {country.name}"
    else:
        needs_adapter = True
        # Suggest which country plug types to get an adapter for
        plug_list = ", ".join(f"Type {p}" for p in country_plugs)
        adapter_desc = f"⚠️  Adapter needed: your Type {device_plug} plug → {plug_list}"

    # --- Voltage check ---
    device_vmin = device.voltage_min
    device_vmax = device.voltage_max
    country_v = country.voltage

    if device_vmin <= country_v <= device_vmax:
        needs_converter = False
        converter_desc = f"✅ Voltage OK — device handles {device_vmin}-{device_vmax}V, {country.name} uses {country_v}V"
    else:
        needs_converter = True
        converter_desc = (
            f"❌ Voltage CONVERTER REQUIRED — device rated {device_vmin}-{device_vmax}V, "
            f"{country.name} uses {country_v}V. Plugging in directly may destroy the device."
        )

    # --- Overall compatibility ---
    compatible = not needs_converter  # Voltage mismatch = device damage risk
    if not needs_adapter and not needs_converter:
        compatible = True

    warning = ""
    if needs_converter and needs_adapter:
        warning = "Buy a combined travel adapter WITH voltage conversion, or two separate pieces."
    elif needs_converter:
        warning = "A plug adapter alone will NOT work — you need a voltage converter (step-down transformer)."
    elif needs_adapter:
        warning = "Just a simple plug adapter — no voltage conversion needed."

    return MatchResult(
        device_name=device.name,
        needs_adapter=needs_adapter,
        adapter_description=adapter_desc,
        needs_converter=needs_converter,
        converter_description=converter_desc,
        compatible=compatible,
        warning=warning,
    )


def get_plug_description(plug_type: str) -> str:
    """Get a human-readable description of a plug type."""
    return PLUG_DESCRIPTIONS.get(plug_type.upper(), f"Type {plug_type.upper()} (unknown)")
