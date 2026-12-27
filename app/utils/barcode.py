import io
import logging
import os
import re
import xml.etree.ElementTree as ET

import barcode
from barcode.writer import SVGWriter
from flask import current_app
from PIL import Image, ImageDraw, ImageFont

logger = logging.getLogger(__name__)

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def _load_font(name, size):
    try:
        return ImageFont.truetype(f"{FONT_DIR}/{name}.ttf", size)
    except OSError:
        return ImageFont.load_default()


def _svg_dimensions(svg):
    root = ET.fromstring(svg)
    viewbox = root.get("viewBox", "")
    if viewbox:
        parts = viewbox.split()
        return float(parts[2]), float(parts[3])
    w_str = root.get("width", "100")
    h_str = root.get("height", "100")
    w = float(re.sub(r"[^0-9.]", "", w_str))
    h = float(re.sub(r"[^0-9.]", "", h_str))
    if "mm" in w_str or "mm" in h_str:
        w *= 96 / 25.4
        h *= 96 / 25.4
    return w, h


def _render_barcode(code, width, options=None):
    """Render a Code128 barcode in memory; returns None if it cannot be rasterized."""
    buf = io.BytesIO()
    barcode.get("code128", code, writer=SVGWriter()).write(buf, options)
    svg = buf.getvalue()
    try:
        import cairosvg

        svg_w, svg_h = _svg_dimensions(svg)
        png = cairosvg.svg2png(bytestring=svg, output_width=width, output_height=int(width * svg_h / svg_w))
        return Image.open(io.BytesIO(png)).convert("RGB")
    except Exception:  # cairosvg raises OSError when libcairo is missing
        logger.exception("Could not rasterize barcode %s", code)
        return None


def generate_barcode_image(code: str) -> Image.Image:
    img = _render_barcode(code, 400)
    if img is None:
        img = Image.new("RGB", (400, 100), "white")
        ImageDraw.Draw(img).text((10, 40), code, fill="black", font=_load_font("DejaVuSans", 14))
    return img


def _load_logo(logo_path):
    try:
        logo = Image.open(os.path.join(current_app.static_folder, logo_path)).convert("RGBA")
    except Exception:
        logger.warning("Could not load logo %s", logo_path)
        return None
    logo = logo.resize((28, 28), Image.Resampling.LANCZOS)
    bg = Image.new("RGB", logo.size, "white")
    bg.paste(logo, mask=logo.split()[3])
    return bg


def generate_label_image(codigo_interno: str, description: str, codigo_msp: str, codigo_nacional: str, app_name: str = "", logo_path: str = None) -> Image.Image:
    width, height = 591, 295
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    font_bold = _load_font("DejaVuSans-Bold", 14)
    font_small = _load_font("DejaVuSans-Bold", 12)
    font_brand = _load_font("DejaVuSans-Bold", 13)

    margin = 8
    y = margin

    logo = _load_logo(logo_path) if logo_path else None
    if logo:
        img.paste(logo, (margin, y))
    else:
        draw.rectangle([(margin, y), (margin + 28, y + 28)], fill="#e5e7eb", outline="#9ca3af")
        draw.text((margin + 9, y + 6), "?" if logo_path else "F", fill="#6b7280", font=font_brand)

    draw.text((margin + 34, y + 5), app_name or "Activos Fijos", fill="#1e3a5f", font=font_brand)

    code_x = width - margin - draw.textlength(codigo_interno, font=font_small)
    draw.text((code_x, y + 5), codigo_interno, fill="#1e3a5f", font=font_small)

    y += 34

    barcode_w = width - (margin * 2)
    barcode_h = 100
    barcode_img = _render_barcode(
        codigo_interno, barcode_w, {"module_width": 0.3, "module_height": 10, "quiet_zone": 2}
    )
    if barcode_img:
        barcode_img = barcode_img.resize((barcode_w, barcode_h), Image.Resampling.LANCZOS)
    else:
        barcode_img = Image.new("RGB", (barcode_w, barcode_h), "lightgray")
        ImageDraw.Draw(barcode_img).text((10, 18), codigo_interno, fill="black", font=font_small)

    img.paste(barcode_img, (margin, y))
    y += barcode_h + 4

    draw.line([(margin, y), (width - margin, y)], fill="#d1d5db", width=1)
    y += 4

    desc_text = description if len(description) <= 45 else description[:42] + "..."
    draw.text((margin, y), desc_text, fill="black", font=font_bold)
    y += 18

    codes_line = f"MSP: {codigo_msp or '-'}  |  Nac: {codigo_nacional or '-'}"
    draw.text((margin, y), codes_line, fill="#4b5563", font=font_small)

    draw.rectangle([(0, 0), (width - 1, height - 1)], outline="black", width=1)

    return img
