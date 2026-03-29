"""
Pixel Specimen Generator / 拼豆像素标本生成器
A Streamlit app to convert images into Perler bead patterns.
"""

import streamlit as st
import numpy as np
from PIL import Image, ImageFilter, ImageOps
from collections import Counter
from scipy import ndimage

from perler_colors import PERLER_COLORS, get_palette_rgb
from pdf_generator import generate_pdf

st.set_page_config(page_title="Pixel Specimen Generator / 拼豆像素标本生成器", layout="wide")

# ---------- Helpers ----------

@st.cache_data
def build_palette_array():
    """Build numpy array of palette RGB values for fast matching."""
    palette = get_palette_rgb()
    rgb_array = np.array([p[3] for p in palette], dtype=np.float64)
    return palette, rgb_array


def remove_background(image: Image.Image, tolerance: int = 30) -> Image.Image:
    """Detect background via flood-fill from corners and replace with white.
    Uses a color-distance tolerance to grow the fill region."""
    img_array = np.array(image, dtype=np.float64)
    h, w, _ = img_array.shape

    # Sample corner colors (top-left, top-right, bottom-left, bottom-right)
    corners = [(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)]
    corner_colors = [img_array[r, c] for r, c in corners]

    # Build a mask: pixel is "background-like" if close to ANY corner color
    bg_mask = np.zeros((h, w), dtype=bool)
    for cc in corner_colors:
        dist = np.sqrt(np.sum((img_array - cc) ** 2, axis=2))
        bg_mask |= dist < tolerance

    # Flood-fill from each corner on the bg_mask to find connected background
    # Only keep background pixels that are reachable from a corner
    structure = ndimage.generate_binary_structure(2, 2)  # 8-connectivity
    labeled, num_features = ndimage.label(bg_mask, structure=structure)

    # Collect labels reachable from corners
    corner_labels = set()
    for r, c in corners:
        if labeled[r, c] > 0:
            corner_labels.add(labeled[r, c])

    # Final background mask: only regions connected to corners
    final_bg = np.isin(labeled, list(corner_labels))

    # Replace background with white
    result = np.array(image)
    result[final_bg] = [255, 255, 255]
    return Image.fromarray(result)


def add_character_outline(matched_array: np.ndarray, bg_color=(255, 255, 255)) -> np.ndarray:
    """Detect outer edge of the character (where background meets non-background)
    and force those border pixels to black for a comic-style outline."""
    h, w, _ = matched_array.shape

    # Create mask of non-background (character) pixels
    is_bg = np.all(matched_array == bg_color, axis=2)
    is_char = ~is_bg

    # Erode the character mask — pixels that are character but adjacent to background
    # are the outline pixels
    structure = ndimage.generate_binary_structure(2, 2)  # 8-connectivity
    eroded = ndimage.binary_erosion(is_char, structure=structure)

    # Outline = character pixels that were removed by erosion (outer edge)
    outline = is_char & ~eroded

    result = matched_array.copy()
    result[outline] = [0, 0, 0]
    return result


def majority_filter(matched_array: np.ndarray, index_grid: np.ndarray,
                    palette_rgb_array: np.ndarray, radius: int = 1) -> tuple:
    """Apply a majority-vote filter to reduce single-pixel color noise.
    Each pixel adopts the most common palette index in its neighborhood."""
    h, w = index_grid.shape
    new_indices = index_grid.copy()

    for r in range(h):
        for c in range(w):
            r_min = max(0, r - radius)
            r_max = min(h, r + radius + 1)
            c_min = max(0, c - radius)
            c_max = min(w, c + radius + 1)
            neighborhood = index_grid[r_min:r_max, c_min:c_max].flatten()
            counts = Counter(neighborhood.tolist())
            new_indices[r, c] = counts.most_common(1)[0][0]

    new_matched = palette_rgb_array[new_indices.flatten()].astype(np.uint8).reshape(h, w, 3)
    return new_matched, new_indices


def match_to_palette(img_array, palette_rgb_array):
    """Match each pixel to the nearest Perler color using Euclidean distance."""
    h, w, _ = img_array.shape
    pixels = img_array.reshape(-1, 3).astype(np.float64)
    # Vectorized distance: (N, 1, 3) - (1, P, 3) -> (N, P)
    diff = pixels[:, np.newaxis, :] - palette_rgb_array[np.newaxis, :, :]
    dists = np.sum(diff ** 2, axis=2)
    indices = np.argmin(dists, axis=1)
    matched = palette_rgb_array[indices].astype(np.uint8)
    return matched.reshape(h, w, 3), indices.reshape(h, w)


def posterize_image(image: Image.Image, levels: int) -> Image.Image:
    """Reduce color levels to create flat color regions (posterization).
    levels: number of distinct values per channel (2-8). Lower = more cartoon-like."""
    bits = max(1, min(8, levels))
    return ImageOps.posterize(image, bits)


def preprocess_for_pixel_art(image: Image.Image, contrast_level: str) -> Image.Image:
    """Apply posterization and edge enhancement before pixelation.
    contrast_level: 'Low', 'Medium', or 'High'."""
    # Posterization bits: fewer bits = stronger effect (flatter colors)
    poster_bits = {"Low": 6, "Medium": 4, "High": 3}[contrast_level]

    # Step 1: Slight bilateral-style smoothing to reduce noise while keeping edges
    # Use a median filter to smooth out noise but preserve edges
    smooth = image.filter(ImageFilter.MedianFilter(size=3))

    # Step 2: Posterize to reduce to flat color regions
    posterized = posterize_image(smooth, poster_bits)

    # Step 3: Sharpen / enhance edges to make outlines crisp
    sharpness_passes = {"Low": 1, "Medium": 2, "High": 3}[contrast_level]
    result = posterized
    for _ in range(sharpness_passes):
        result = result.filter(ImageFilter.EDGE_ENHANCE)

    return result


def add_pixel_outlines(matched_array: np.ndarray, threshold: float) -> np.ndarray:
    """Add black outlines between pixels that differ significantly in color.
    Compares each pixel with its right and bottom neighbors; if the Euclidean
    color distance exceeds `threshold`, the current pixel is darkened to black."""
    h, w, _ = matched_array.shape
    result = matched_array.copy().astype(np.float64)
    arr = matched_array.astype(np.float64)

    # Compute color distance to right neighbor
    diff_right = np.zeros((h, w), dtype=np.float64)
    diff_right[:, :-1] = np.sqrt(np.sum((arr[:, :-1] - arr[:, 1:]) ** 2, axis=2))

    # Compute color distance to bottom neighbor
    diff_down = np.zeros((h, w), dtype=np.float64)
    diff_down[:-1, :] = np.sqrt(np.sum((arr[:-1, :] - arr[1:, :]) ** 2, axis=2))

    # Mark border pixels: where either neighbor differs enough
    border = (diff_right > threshold) | (diff_down > threshold)

    # Also mark the "other side" of the border (right and bottom neighbors)
    border_right = np.zeros_like(border)
    border_right[:, 1:] = diff_right[:, :-1] > threshold
    border_down = np.zeros_like(border)
    border_down[1:, :] = diff_down[:-1, :] > threshold

    all_borders = border | border_right | border_down

    # Darken border pixels to black
    result[all_borders] = [0, 0, 0]
    return result.astype(np.uint8)


def pixelate_image(image: Image.Image, grid_size: int) -> Image.Image:
    """Resize image to grid_size x grid_size with nearest-neighbor for preview."""
    return image.resize((grid_size, grid_size), Image.LANCZOS)


# ---------- UI ----------

st.title("🧩 Pixel Specimen Generator / 拼豆像素标本生成器")

st.markdown("""
**How to use / 使用说明:**
1. Upload an image (insect, fish, plant, etc.) / 上传图片（昆虫、鱼类、植物等）
2. Select grid size / 选择网格大小
3. Preview the pixelated bead pattern / 预览像素化拼豆图案
4. Download as PDF for printing / 下载 PDF 打印

The PDF includes a 1:1 scale color grid (5mm per cell), a numbered B&W grid, and a color legend.

PDF 包含 1:1 比例彩色网格（每格 5mm）、编号黑白网格和颜色图例。
""")

st.divider()

uploaded = st.file_uploader(
    "Upload Image / 上传图片",
    type=["png", "jpg", "jpeg", "webp", "bmp"],
)

col_grid, col_contrast = st.columns(2)
with col_grid:
    grid_size = st.selectbox(
        "Grid Size / 网格大小",
        options=[32, 48, 64],
        index=0,
        format_func=lambda x: f"{x}×{x}",
    )
with col_contrast:
    contrast_level = st.selectbox(
        "Contrast Boost / 对比度增强",
        options=["Low", "Medium", "High"],
        index=1,
        format_func=lambda x: {"Low": "Low / 低", "Medium": "Medium / 中", "High": "High / 高"}[x],
    )

if uploaded is not None:
    image = Image.open(uploaded).convert("RGB")

    # Crop to square (center crop)
    w, h = image.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    image = image.crop((left, top, left + side, top + side))

    # Step 1: Remove background (flood-fill from corners -> white)
    bg_removed = remove_background(image, tolerance=30)

    # Preprocess: posterize + edge enhance for clean pixel art look
    processed = preprocess_for_pixel_art(bg_removed, contrast_level)

    # Pixelate
    small = pixelate_image(processed, grid_size)
    img_array = np.array(small)

    # Match to palette
    palette, palette_rgb = build_palette_array()
    matched_array, index_grid = match_to_palette(img_array, palette_rgb)

    # Step 2: Majority-vote smoothing to reduce single-pixel color noise
    matched_array, index_grid = majority_filter(matched_array, index_grid, palette_rgb, radius=1)

    # Step 3: Add black silhouette outline around character
    outlined_array = add_character_outline(matched_array)

    # Also add black outlines between distinct color regions
    outline_threshold = {"Low": 80, "Medium": 55, "High": 35}[contrast_level]
    outlined_array = add_pixel_outlines(outlined_array, outline_threshold)

    # Build preview image (scaled up) — use outlined version for display
    preview_scale = max(1, 512 // grid_size)
    preview_img = Image.fromarray(outlined_array).resize(
        (grid_size * preview_scale, grid_size * preview_scale),
        Image.NEAREST,
    )

    # Display
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Original / 原图")
        st.image(image, use_container_width=True)
    with col2:
        st.subheader("Bead Pattern / 拼豆图案")
        st.image(preview_img, use_container_width=True)

    # Color legend
    st.subheader("Color Legend / 颜色图例")

    # Count beads
    flat_indices = index_grid.flatten()
    counts = Counter(flat_indices.tolist())

    legend_data = []
    color_map = {}  # (r,g,b) -> (code, en_name, cn_name, count)

    for idx, count in sorted(counts.items(), key=lambda x: -x[1]):
        code, en_name, cn_name, rgb = palette[idx]
        legend_data.append({
            "swatch": f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}",
            "code": code,
            "name_en": en_name,
            "name_cn": cn_name,
            "count": count,
        })
        color_map[rgb] = (code, en_name, cn_name, count)

    # Display legend as HTML table
    total_beads = sum(d["count"] for d in legend_data)

    html = '<table style="border-collapse:collapse;font-size:14px;width:100%">'
    html += '<tr style="background:#f0f0f0;font-weight:bold">'
    html += '<th style="padding:4px 8px">Color</th>'
    html += '<th style="padding:4px 8px">Code / 编号</th>'
    html += '<th style="padding:4px 8px">Name / 名称</th>'
    html += '<th style="padding:4px 8px">中文</th>'
    html += '<th style="padding:4px 8px">Count / 数量</th>'
    html += '</tr>'

    for d in legend_data:
        html += '<tr style="border-bottom:1px solid #ddd">'
        html += f'<td style="padding:4px 8px"><div style="width:24px;height:24px;background:{d["swatch"]};border:1px solid #999;border-radius:50%"></div></td>'
        html += f'<td style="padding:4px 8px">{d["code"]}</td>'
        html += f'<td style="padding:4px 8px">{d["name_en"]}</td>'
        html += f'<td style="padding:4px 8px">{d["name_cn"]}</td>'
        html += f'<td style="padding:4px 8px">{d["count"]}</td>'
        html += '</tr>'

    html += f'<tr style="font-weight:bold;border-top:2px solid #333"><td colspan="4" style="padding:4px 8px">Total / 总计</td><td style="padding:4px 8px">{total_beads}</td></tr>'
    html += '</table>'

    st.markdown(html, unsafe_allow_html=True)

    # PDF export
    st.subheader("Export PDF / 导出 PDF")

    pixel_grid = [
        [tuple(matched_array[r, c]) for c in range(grid_size)]
        for r in range(grid_size)
    ]

    pdf_buf = generate_pdf(pixel_grid, color_map, grid_size)

    st.download_button(
        label="📥 Download PDF / 下载 PDF",
        data=pdf_buf,
        file_name="perler_pattern.pdf",
        mime="application/pdf",
    )
else:
    st.info("👆 Please upload an image to get started. / 请上传图片开始。")
