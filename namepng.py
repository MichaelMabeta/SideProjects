import os
import re

IMAGE_DIR = "flashCards_png"

def natural_key(filename):
    """
    Split filename into text and number chunks
    so that 2 < 10 numerically, not alphabetically.
    """
    return [
        int(text) if text.isdigit() else text.lower()
        for text in re.split(r"(\d+)", filename)
    ]

# Get PNG files
files = [f for f in os.listdir(IMAGE_DIR) if f.lower().endswith(".png")]

# 1️⃣ Sort by numeric-aware filename order
files.sort(key=natural_key)

# 2️⃣ Two-step rename to avoid collisions
for i, filename in enumerate(files, start=1):
    os.rename(
        os.path.join(IMAGE_DIR, filename),
        os.path.join(IMAGE_DIR, f"__temp_{i}.png")
    )

temp_files = sorted(
    f for f in os.listdir(IMAGE_DIR) if f.startswith("__temp_")
)

for i, filename in enumerate(temp_files, start=1):
    os.rename(
        os.path.join(IMAGE_DIR, filename),
        os.path.join(IMAGE_DIR, f"{i}.png")
    )

print("✅ Renaming complete (numeric order preserved)")
