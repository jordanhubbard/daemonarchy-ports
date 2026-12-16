"""Daemonarchy branding applied to the Omarchy sources while the port builds.

    daemonarchy-branding.py glyph <mark.svg> <omarchy.ttf>
        Replace the Omarchy logo glyph (U+E900, also the "omarchy" ligature)
        in the icon font with the Daemonarchy mark, fitted to the old glyph's
        bounds. The bar's menu button, the menu, fastfetch and the generated
        theme backgrounds all draw the logo from this glyph.

    daemonarchy-branding.py i18n <default/i18n>
        Name Daemonarchy in the desktop's own messages that call the product
        Omarchy, in every locale. Only the keys listed below change; command
        names, paths and upstream (Arch/ISO) references keep Omarchy's name.
"""

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

LOGO = 0xE900

# cli.json messages the FreeBSD desktop shows in which "Omarchy" names the
# product. bar.pendingUpdates is left to the SystemUpdate widget, which puts
# OMARCHY_DISTRIBUTION_NAME in at run time.
CLI_KEYS = (
    "default.chromeOfferBody",
    "firstRun.agentBody",
    "firstRun.keybindingsBody",
    "migrate.pending",
    "ownerSetup.tip.menu",
    "ownerSetup.tip.themes",
    "ownerSetup.tip.update",
    "update.alreadyRunning",
    "update.needsFreeSpace",
)


def glyph(svg_path, font_path):
    from fontTools.pens.areaPen import AreaPen
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.pointInsidePen import PointInsidePen
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.pens.reverseContourPen import ReverseContourPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.svgLib.path import parse_path
    from fontTools.ttLib import TTFont
    from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple

    # Each <path> of the mark, split into contours. A contour inside another of
    # its own path is a counter (mark.svg fills the A even-odd).
    shapes = []
    for element in ET.parse(svg_path).iter():
        if element.tag.rsplit("}", 1)[-1] != "path":
            continue
        if element.get("transform"):
            raise SystemExit("daemonarchy-branding: mark.svg paths must not be transformed")
        recording = RecordingPen()
        parse_path(element.get("d"), recording)
        contours, current = [], []
        for operator, operands in recording.value:
            current.append((operator, operands))
            if operator in ("closePath", "endPath"):
                contours.append(current)
                current = []
        if current:
            raise SystemExit("daemonarchy-branding: mark.svg has an open contour")
        shapes.append(contours)
    if not shapes:
        raise SystemExit("daemonarchy-branding: no paths in " + svg_path)

    def replay(contour, pen):
        for operator, operands in contour:
            getattr(pen, operator)(*operands)

    bounds = BoundsPen(None)
    for contours in shapes:
        for contour in contours:
            replay(contour, bounds)
    left, bottom, right, top = bounds.bounds

    font = TTFont(font_path)
    name = font.getBestCmap()[LOGO]
    glyf = font["glyf"]
    old = glyf[name]
    old.recalcBounds(glyf)
    advance, _ = font["hmtx"][name]

    # Fit the mark into the old glyph's box, centred, keeping its proportions.
    # SVG's y axis points down, the font's up.
    scale = min((old.xMax - old.xMin) / (right - left), (old.yMax - old.yMin) / (top - bottom))
    dx = old.xMin + ((old.xMax - old.xMin) - (right - left) * scale) / 2 - left * scale
    dy = old.yMin + ((old.yMax - old.yMin) - (top - bottom) * scale) / 2 + top * scale
    transform = (scale, 0, 0, -scale, dx, dy)

    ttpen = TTGlyphPen(None)
    for contours in shapes:
        for index, contour in enumerate(contours):
            area = AreaPen()
            replay(contour, TransformPen(area, transform))
            start = contour[0][1][0]
            depth = 0
            for other_index, other in enumerate(contours):
                if other_index == index:
                    continue
                inside = PointInsidePen(None, start)
                replay(other, inside)
                depth += inside.getResult()
            # TrueType fills clockwise outlines (negative area here) and cuts
            # counter-clockwise ones.
            clockwise = depth % 2 == 0
            pen = Cu2QuPen(ttpen, max_err=0.5, reverse_direction=False)
            if (area.value < 0) != clockwise:
                pen = ReverseContourPen(pen)
            replay(contour, TransformPen(pen, transform))
    new = ttpen.glyph()
    # The horns overlap the A's edges.
    new.flags[0] |= flagOverlapSimple
    new.recalcBounds(glyf)
    glyf[name] = new
    font["hmtx"][name] = (advance, new.xMin)
    font.save(font_path)


def i18n(directory):
    directory = Path(directory)
    english = json.loads((directory / "en/cli.json").read_text(encoding="utf-8"))
    for key in CLI_KEYS:
        if "Omarchy" not in english.get(key, ""):
            raise SystemExit("daemonarchy-branding: review upstream message " + key)
    for catalog in sorted(directory.glob("*/cli.json")):
        replace_values(catalog, CLI_KEYS)
    # The bindings call the root menu "Daemonarchy menu" (freebsdize renames
    # it); give that description the translation of "Omarchy menu".
    for catalog in sorted(directory.glob("*/keybindings.json")):
        text = catalog.read_text(encoding="utf-8")
        strings = json.loads(text)
        if "Daemonarchy menu" in strings or "Omarchy menu" not in strings:
            continue
        line = re.compile(r'^(\s*)"Omarchy menu": (".*?")(,?)$', re.M)
        match = line.search(text)
        if not match:
            raise SystemExit("daemonarchy-branding: review " + str(catalog))
        value = json.loads(match.group(2)).replace("Omarchy", "Daemonarchy")
        added = '%s"Daemonarchy menu": %s,\n' % (match.group(1), json.dumps(value, ensure_ascii=False))
        text = text[:match.start()] + added + text[match.start():]
        json.loads(text)
        catalog.write_text(text, encoding="utf-8")


def replace_values(catalog, keys):
    # Edit the lines in place to keep the catalogs' layout.
    lines = catalog.read_text(encoding="utf-8").split("\n")
    for index, line in enumerate(lines):
        match = re.match(r'^\s*("(?:[^"\\]|\\.)*"):', line)
        if match and json.loads(match.group(1)) in keys:
            value = line[match.end():]
            value = value.replace("An Omarchy", "A Daemonarchy").replace("an Omarchy", "a Daemonarchy")
            lines[index] = line[:match.end()] + value.replace("Omarchy", "Daemonarchy")
    text = "\n".join(lines)
    json.loads(text)
    catalog.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "glyph":
        glyph(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == "i18n":
        i18n(sys.argv[2])
    else:
        sys.exit(__doc__)
