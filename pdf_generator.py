"""
PDF Generator for Pixel Specimen Generator.
Generates color grid, B&W numbered grid, and color legend.
"""

import io
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color, black, white


CELL_SIZE = 5 * mm  # 1:1 scale for Perler beads


def _color_from_rgb(r, g, b):
    return Color(r / 255, g / 255, b / 255)


def _brightness(r, g, b):
    return 0.299 * r + 0.587 * g + 0.114 * b


def generate_pdf(pixel_grid, color_map, grid_size):
    """
    Generate a PDF with color grid, B&W grid, and legend.

    Args:
        pixel_grid: 2D list of (r, g, b) tuples
        color_map: dict mapping (r,g,b) -> (code, en_name, cn_name, count)
        grid_size: int (e.g. 32, 48, 64)

    Returns:
        BytesIO buffer containing the PDF
    """
    buf = io.BytesIO()
    page_w, page_h = A4

    # Build a code lookup: (r,g,b) -> index (1-based) for B&W grid
    unique_colors = sorted(color_map.keys(), key=lambda c: color_map[c][0])
    color_to_index = {}
    for i, rgb in enumerate(unique_colors):
        color_to_index[rgb] = i + 1

    c = canvas.Canvas(buf, pagesize=A4)

    # --- Page 1+: Color Grid ---
    _draw_grid_pages(c, pixel_grid, grid_size, page_w, page_h, color_mode=True,
                     color_to_index=color_to_index)

    # --- Next pages: B&W Grid ---
    _draw_grid_pages(c, pixel_grid, grid_size, page_w, page_h, color_mode=False,
                     color_to_index=color_to_index)

    # --- Legend page(s) ---
    _draw_legend(c, color_map, unique_colors, page_w, page_h)

    c.save()
    buf.seek(0)
    return buf


def _draw_grid_pages(c, pixel_grid, grid_size, page_w, page_h, color_mode, color_to_index):
    """Draw the grid across one or more pages, handling pagination."""
    total_w = grid_size * CELL_SIZE
    total_h = grid_size * CELL_SIZE

    margin = 15 * mm
    usable_w = page_w - 2 * margin
    usable_h = page_h - 2 * margin - 15 * mm  # extra space for title

    cols_per_page = max(1, int(usable_w / CELL_SIZE))
    rows_per_page = max(1, int(usable_h / CELL_SIZE))

    title = "Color Grid 彩色网格" if color_mode else "B&W Grid 黑白编号网格"

    for row_start in range(0, grid_size, rows_per_page):
        for col_start in range(0, grid_size, cols_per_page):
            row_end = min(row_start + rows_per_page, grid_size)
            col_end = min(col_start + cols_per_page, grid_size)

            # Title
            c.setFont("Helvetica-Bold", 12)
            c.setFillColor(black)
            c.drawString(margin, page_h - margin, title)

            if grid_size > cols_per_page or grid_size > rows_per_page:
                c.setFont("Helvetica", 8)
                c.drawString(margin, page_h - margin - 12,
                             f"Rows {row_start+1}-{row_end}, Cols {col_start+1}-{col_end}")

            origin_x = margin
            origin_y = page_h - margin - 20 * mm

            for r_idx in range(row_start, row_end):
                for c_idx in range(col_start, col_end):
                    x = origin_x + (c_idx - col_start) * CELL_SIZE
                    y = origin_y - (r_idx - row_start) * CELL_SIZE - CELL_SIZE

                    rgb = pixel_grid[r_idx][c_idx]

                    if color_mode:
                        c.setFillColor(_color_from_rgb(*rgb))
                        c.rect(x, y, CELL_SIZE, CELL_SIZE, fill=1, stroke=1)
                    else:
                        c.setFillColor(white)
                        c.setStrokeColor(black)
                        c.rect(x, y, CELL_SIZE, CELL_SIZE, fill=1, stroke=1)

                        idx = color_to_index.get(rgb, 0)
                        text_color = black
                        c.setFillColor(text_color)
                        font_size = min(3.5, CELL_SIZE / mm * 0.7)
                        c.setFont("Helvetica", font_size)
                        c.drawCentredString(
                            x + CELL_SIZE / 2,
                            y + CELL_SIZE / 2 - font_size * 0.35,
                            str(idx)
                        )

            c.showPage()


def _draw_legend(c, color_map, unique_colors, page_w, page_h):
    """Draw the color legend with swatches, names, codes, and counts."""
    margin = 15 * mm
    y = page_h - margin

    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(black)
    c.drawString(margin, y, "Color Legend 颜色图例")
    y -= 8 * mm

    # Table header
    c.setFont("Helvetica-Bold", 9)
    col_positions = [margin, margin + 12*mm, margin + 28*mm, margin + 70*mm, margin + 110*mm, margin + 140*mm]
    headers = ["#", "Color", "Code / 编号", "Name / 名称", "CN / 中文", "Count / 数量"]
    for i, h in enumerate(headers):
        c.drawString(col_positions[i], y, h)
    y -= 5 * mm

    c.setFont("Helvetica", 8)
    row_h = 5.5 * mm

    # Build index
    color_to_index = {}
    for i, rgb in enumerate(unique_colors):
        color_to_index[rgb] = i + 1

    total_beads = 0

    for rgb in unique_colors:
        if y < margin + 10 * mm:
            c.showPage()
            y = page_h - margin
            c.setFont("Helvetica-Bold", 14)
            c.setFillColor(black)
            c.drawString(margin, y, "Color Legend 颜色图例 (cont.)")
            y -= 8 * mm
            c.setFont("Helvetica-Bold", 9)
            for i, h in enumerate(headers):
                c.drawString(col_positions[i], y, h)
            y -= 5 * mm
            c.setFont("Helvetica", 8)

        code, en_name, cn_name, count = color_map[rgb]
        idx = color_to_index[rgb]
        total_beads += count

        # Swatch
        c.setFillColor(_color_from_rgb(*rgb))
        c.rect(col_positions[1], y - 1 * mm, 4 * mm, 4 * mm, fill=1, stroke=1)

        c.setFillColor(black)
        c.drawString(col_positions[0], y, str(idx))
        c.drawString(col_positions[2], y, code)
        c.drawString(col_positions[3], y, en_name)
        c.drawString(col_positions[4], y, cn_name)
        c.drawString(col_positions[5], y, str(count))

        y -= row_h

    # Total
    y -= 3 * mm
    c.setFont("Helvetica-Bold", 10)
    c.drawString(col_positions[3], y, f"Total beads / 总珠数: {total_beads}")

    c.showPage()
