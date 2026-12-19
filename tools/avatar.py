"""Draws avatar.png, the winking Y.Y face, for GitHub's profile picture. Needs Pillow. Run: python tools/avatar.py"""
from pathlib import Path
from PIL import Image

FACE = {"#FFF2E6": [(0, 0), (4, 0), (1, 1), (3, 1), (2, 2), (2, 3), (2, 4), (11, 2), (12, 2), (13, 2), (10, 3), (14, 3)],
        "#FF8A3D": [(5, 6), (9, 6), (6, 7), (7, 7), (8, 7)]}
SIZE = 25  # room around the face, because GitHub crops avatars to a circle
img = Image.new("RGB", (SIZE, SIZE), "#1C0F16")
for dx, dy, shade in ((1, 1, "#6E1E36"), (0, 0, None)):
    for colour, dots in FACE.items():
        for x, y in dots:
            img.putpixel((x + 5 + dx, y + 8 + dy), tuple(bytes.fromhex((shade or colour)[1:])))
img.resize((SIZE * 20, SIZE * 20), Image.NEAREST).save(Path(__file__).resolve().parent.parent / "assets" / "avatar.png")
