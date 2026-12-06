#!/usr/bin/env python3
"""The web loader: a custom HTML shell for the Web export (export_presets.cfg html/custom_html_shell = web/shell.html).

Usage: python3 tools/gen_web_shell.py   (after tools/gen_key_art.py and tools/gen_logo3d.py)
Writes web/shell.html from web/shell.template.html, inlining everything it shows (the key art, the display and body
fonts) as data: URIs, so the loader needs no extra files, CDNs or network beyond the game itself. The template keeps
Godot's $GODOT_* placeholders and its engine start code; it draws the key art (image-rendering: pixelated), the logo
(tools/gen_logo3d.py, embedded at 2x: LOGO_W), a forged-iron progress bar with an ember glow and a percentage, rotating tips, and a plain error message on failure.
When the engine is up it waits for the game's first frames, then fades out over the same art the in-game title card
shows, so there is no flash.
"""
import base64
import io
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def b64(path):
    with open(os.path.join(ROOT, path), "rb") as f:
        return base64.b64encode(f.read()).decode("ascii")


## The loader shows the logo at most 549 CSS px wide (#title in the template); tools/gen_logo3d.py renders it at 3x.
## The shell embeds a 2x copy (sharp on 2x screens) instead of the full 3x file, about a third of the bytes.
LOGO_W = 1098


def logo_b64(path):
    im = Image.open(os.path.join(ROOT, path)).convert("RGBA")
    if im.width > LOGO_W:
        im = im.resize((LOGO_W, round(im.height * LOGO_W / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main():
    with open(os.path.join(ROOT, "web", "shell.template.html"), encoding="utf-8") as f:
        t = f.read()
    t = t.replace("%%KEY_ART%%", "data:image/png;base64," + b64("assets/gen/ui/key_art.png"))
    t = t.replace("%%LOGO%%", "data:image/png;base64," + logo_b64("assets/gen/ui/logo.png"))
    t = t.replace("%%FONT_TITLE%%", "data:font/woff2;base64," + b64("assets/fonts/handjet-latin-700-normal.woff2"))
    t = t.replace("%%FONT_BODY%%", "data:font/woff2;base64," + b64("assets/fonts/barlow-semi-condensed-latin-500-normal.woff2"))
    with open(os.path.join(ROOT, "web", "shell.html"), "w", encoding="utf-8") as f:
        f.write(t)
    print("web/shell.html: %d KB" % (len(t) // 1024))


if __name__ == "__main__":
    main()
