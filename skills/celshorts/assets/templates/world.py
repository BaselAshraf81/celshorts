"""World: the locked palette (Stage 2) and the approved script (Stage 1).
REPLACE every value. The placeholders exist only so the commands run on day one."""
import sys

sys.path.insert(0, "{{SCRIPTS}}")
from celkit import Palette  # noqa: E402

# Lock 4 or 5 colours from the story's world (style-bible.md section 2):
# one blue (cobalt or periwinkle), one warm skin for the whole cast (hot pink, salmon or orange-red),
# one pale (cream or lilac), and one or two accents (gold, red, green). Say why each one fits:
#   blue    REPLACE
#   skin    REPLACE
#   pale    REPLACE
#   accent  REPLACE
PAL = Palette(blue="#3047b2", skin="#ec706a", pale="#f2e1c4", accents={"gold": "#dca03b"}, name="REPLACE")

# The approved script, word for word. With a voiceover it must match what was said.
SCRIPT = "Replace this script. One clause per shot. Act on the words. Show the contact sheet."
