"""Example story world: "The Bell Seller", an invented 11-second test scene, captions only.
Reference implementation for the API. Never reuse this cast, set or palette in a real story."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))

from celkit import Palette  # noqa: E402

# A night harbour town: cobalt night, salmon lamplight on skin and walls, cream moon, one gold accent.
PAL = Palette(blue="#2e43b5", skin="#ee6a6c", pale="#f3e2c0", accents={"gold": "#e3a63a"}, name="harbour night")

SCRIPT = ("The town bell is gone. The watchman is smiling. He sold it for one coin. "
          "Now fog rolls in. His son's ship is out there.")
