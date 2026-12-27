#!/usr/bin/env python3
"""Test the geocode module."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from geocode import zip_to_coords
c = zip_to_coords("90210")
print(f"90210 -> {c}")
c2 = zip_to_coords("20500")
print(f"20500 -> {c2}")
c3 = zip_to_coords("10001")
print(f"10001 -> {c3}")
