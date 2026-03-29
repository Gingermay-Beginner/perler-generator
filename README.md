# 🧩 Pixel Specimen Generator / 拼豆像素标本生成器

Convert any image into a Perler bead pattern with color matching, grid preview, and printable PDF export.

将任意图片转换为拼豆图案，支持颜色匹配、网格预览和可打印 PDF 导出。

## Features / 功能

- Upload any image (insect, fish, plant, etc.) / 上传任意图片
- Auto-pixelate to 32×32, 48×48, or 64×64 grid / 自动像素化
- Match to 50 official Perler bead colors / 匹配 50 种拼豆颜色
- Color legend with bead counts / 颜色图例及珠数统计
- PDF export with color grid, B&W numbered grid, and legend / PDF 导出

## Quick Start / 快速开始

```bash
pip install -r requirements.txt
streamlit run app.py
```

## PDF Output / PDF 输出

The exported PDF contains:
- **Color Grid** (5mm per cell, 1:1 scale) / 彩色网格（每格 5mm，1:1 比例）
- **B&W Numbered Grid** for easy assembly / 黑白编号网格
- **Color Legend** with Perler codes and bead counts / 颜色图例
