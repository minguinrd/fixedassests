import os
from pathlib import Path

import barcode
from barcode.writer import SVGWriter
from PIL import Image, ImageDraw, ImageFont


def _svg_dimensions(svg_path):
    import re
    import xml.etree.ElementTree as ET
    tree = ET.parse(svg_path)
    root = tree.getroot()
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


def generate_barcode_svg(code: str, output_path: str) -> str:
    code128 = barcode.get("code128", code, writer=SVGWriter())
    saved_path = code128.save(output_path, {"module_width": 0.3, "module_height": 10, "quiet_zone": 2})
    return saved_path


def generate_barcode_image(code: str) -> Image.Image:
    code128 = barcode.get("code128", code, writer=SVGWriter())

    tmp_dir = Path("/tmp/barcodes")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = str(tmp_dir / code)
    saved_svg = code128.save(tmp_path)

    svg_path = Path(saved_svg)
    if not svg_path.suffix:
        svg_path = svg_path.with_suffix(".svg")

    try:
        import cairosvg
        svg_w, svg_h = _svg_dimensions(str(svg_path))
        target_w = 400
        target_h = int(target_w * svg_h / svg_w)
        png_path = str(tmp_dir / f"{code}.png")
        cairosvg.svg2png(url=str(svg_path), write_to=png_path, output_width=target_w, output_height=target_h)
        return Image.open(png_path).convert("RGB")
    except (ImportError, Exception):
        img = Image.new("RGB", (400, 100), "white")
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        except (OSError, IOError):
            font = ImageFont.load_default()
        draw.text((10, 40), code, fill="black", font=font)
        return img


def generate_label_image(codigo_interno: str, description: str, codigo_msp: str, codigo_nacional: str, app_name: str = "", logo_path: str = None) -> Image.Image:
    width, height = 591, 295
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)

    try:
        font_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
        font_normal = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
        font_brand = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
        font_code_header = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
    except (OSError, IOError):
        font_bold = ImageFont.load_default()
        font_normal = ImageFont.load_default()
        font_small = ImageFont.load_default()
        font_brand = ImageFont.load_default()
        font_code_header = ImageFont.load_default()

    margin = 8
    y = margin

    if logo_path:
        import flask
        full_path = os.path.join(flask.current_app.static_folder, logo_path)
        if os.path.exists(full_path):
            try:
                logo_img = Image.open(full_path).convert("RGBA")
                logo_img = logo_img.resize((28, 28), Image.Resampling.LANCZOS)
                if logo_img.mode == "RGBA":
                    bg = Image.new("RGB", logo_img.size, "white")
                    bg.paste(logo_img, mask=logo_img.split()[3])
                    logo_img = bg
                img.paste(logo_img, (margin, y))
            except Exception:
                draw.rectangle([(margin, y), (margin + 28, y + 28)], fill="#e5e7eb", outline="#9ca3af")
                draw.text((margin + 8, y + 6), "?", fill="#6b7280", font=font_brand)
        else:
            draw.rectangle([(margin, y), (margin + 28, y + 28)], fill="#e5e7eb", outline="#9ca3af")
            draw.text((margin + 8, y + 6), "?", fill="#6b7280", font=font_brand)
    else:
        draw.rectangle([(margin, y), (margin + 28, y + 28)], fill="#e5e7eb", outline="#9ca3af")
        draw.text((margin + 9, y + 6), "F", fill="#6b7280", font=font_brand)

    draw.text((margin + 34, y + 5), app_name or "Activos Fijos", fill="#1e3a5f", font=font_brand)

    code_x = width - margin - draw.textlength(codigo_interno, font=font_code_header)
    draw.text((code_x, y + 5), codigo_interno, fill="#1e3a5f", font=font_code_header)

    y += 34

    code128 = barcode.get("code128", codigo_interno, writer=SVGWriter())
    tmp_dir = Path("/tmp/barcodes")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    svg_path = code128.save(str(tmp_dir / codigo_interno), {"module_width": 0.3, "module_height": 10, "quiet_zone": 2})

    barcode_w = width - (margin * 2)
    barcode_h = 100
    try:
        import cairosvg
        svg_w, svg_h = _svg_dimensions(str(svg_path))
        target_w = barcode_w
        target_h = int(target_w * svg_h / svg_w)
        png_path = str(tmp_dir / f"{codigo_interno}.png")
        cairosvg.svg2png(url=str(svg_path), write_to=png_path, output_width=target_w, output_height=target_h)
        barcode_img = Image.open(png_path).convert("RGB")
        barcode_img = barcode_img.resize((barcode_w, barcode_h), Image.Resampling.LANCZOS)
    except (ImportError, Exception):
        barcode_img = Image.new("RGB", (barcode_w, barcode_h), "lightgray")
        draw_temp = ImageDraw.Draw(barcode_img)
        draw_temp.text((10, 18), codigo_interno, fill="black", font=font_small)

    img.paste(barcode_img, (margin, y))
    y += barcode_h + 4

    draw.line([(margin, y), (width - margin, y)], fill="#d1d5db", width=1)
    y += 4

    desc_text = description if len(description) <= 45 else description[:42] + "..."
    draw.text((margin, y), desc_text, fill="black", font=font_bold)
    y += 18

    codes_line = f"MSP: {codigo_msp or '-'}  |  Nac: {codigo_nacional or '-'}"
    draw.text((margin, y), codes_line, fill="#4b5563", font=font_small)
    y += 16

    draw.rectangle([(0, 0), (width - 1, height - 1)], outline="black", width=1)

    return img
