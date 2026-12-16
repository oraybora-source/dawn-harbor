"""Render BEFORE/AFTER scene assets from the code generator (no AI raster).
Run: python3 tools/render_assets.py  (needs Pillow)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_designA import render, DELTAS
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game", "assets")
os.makedirs(OUT, exist_ok=True)
for name, deltas in [("before.jpg", frozenset()), ("after.jpg", frozenset(DELTAS))]:
    img = render(deltas).finish().convert("RGB").resize((1600, 1000))
    p = os.path.join(OUT, name)
    img.save(p, quality=86)
    print(p, img.size, os.path.getsize(p))
