"""Generate an editable, zero-based 16:9 bar comparison. Python 3 and Pillow."""
import argparse
import json
from decimal import Decimal
from html import escape
from pathlib import Path
from PIL import ImageFont


def label(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError("Expected a non-empty printable label")
    return value.strip()


def number(n):
    return format(n, "f").replace(".", ",")


def render(data):
    title, unit, source = (label(data[k]) for k in ("title", "unit", "source"))
    rows = data["rows"]
    if not isinstance(rows, list) or not 2 <= len(rows) <= 6:
        raise ValueError("Expected two to six rows")
    chosen = data.get("highlight", len(rows)-1)
    if type(chosen) is not int or not 0 <= chosen < len(rows):
        raise ValueError("Invalid highlight index")
    values = []
    labels = []
    for key, n in rows:
        key = label(key)
        if key in labels or type(n) not in (int, float, Decimal):
            raise ValueError("Duplicate label or non-numeric value")
        n = Decimal(str(n))
        if not n.is_finite() or n < 0 or n.adjusted() > 15 or n.as_tuple().exponent < -8:
            raise ValueError("Expected finite non-negative values with readable precision")
        labels.append(key)
        values.append(n)
    limit = Decimal(100) if unit == "%" else max(values)
    if limit <= 0 or max(values) > limit:
        raise ValueError("Check scale and percentage units")

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080" role="img">',
             f'<title>{escape(title)}</title>', '<rect width="1920" height="1080" fill="#101c29"/>']
    def text(x, y, s, size, room, color="#f4f7f9", bold=False, anchor="start"):
        font = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        while size >= 32:
            length = ImageFont.truetype(font, size).getlength(s)
            if length <= room:
                break
            size -= 2
        else:
            raise ValueError(f"Shorten label or change layout: {s}")
        weight = 700 if bold else 400
        parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="DejaVu Sans, sans-serif" font-weight="{weight}" font-size="{size}" fill="{color}">{escape(s)}</text>')

    text(112, 145, title, 76, 1696, bold=True)
    text(112, 212, f"Шкала от 0 до {number(limit)} {unit}", 36, 1696, "#b0c5d6")
    parts.append('<path d="M112 253H1808 M112 919H1808" stroke="#435467" stroke-width="2"/>')
    for i, (name, value) in enumerate(zip(labels, values)):
        y = round(270 + (i+.5)*630/len(rows))
        height = min(95, int(340/len(rows)))
        color = "#62efc2" if i == chosen else "#a5bed7"
        parts.append(f'<g id="row-{i}">')
        text(112, y+15, name, 44, 400, bold=i == chosen)
        parts.append(f'<rect x="548" y="{y-height//2}" width="940" height="{height}" fill="#24374a"/>')
        w = 940*value/limit
        parts.append(f'<rect id="bar-{i}" x="548" y="{y-height//2}" width="{w:.5f}" height="{height}" fill="{color}"/>')
        text(1808, y+18, f"{number(value)} {unit}", 54, 280, color, True, "end")
        parts.append("</g>")
    text(112, 990, source, 34, 1696, "#b0c5d6")
    return "\n".join(parts+["</svg>"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("data", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    svg = render(json.loads(args.data.read_text(encoding="utf-8"), parse_float=Decimal))
    with args.output.open("x", encoding="utf-8") as output:
        output.write(svg)
