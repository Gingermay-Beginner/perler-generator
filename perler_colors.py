"""
Perler Bead Color Palette Data
Official Perler bead colors with codes and hex values (~50 most common colors).
"""

# Each entry: (code, english_name, chinese_name, hex_color)
PERLER_COLORS = [
    ("P01", "White", "白色", "#FFFFFF"),
    ("P02", "Cream", "奶油色", "#F5E6C8"),
    ("P03", "Yellow", "黄色", "#FFD900"),
    ("P04", "Orange", "橙色", "#FF8C00"),
    ("P05", "Red", "红色", "#E31E24"),
    ("P06", "Bubblegum", "泡泡糖粉", "#FF91A4"),
    ("P07", "Purple", "紫色", "#6B3FA0"),
    ("P08", "Dark Blue", "深蓝色", "#1B3F8B"),
    ("P09", "Blue", "蓝色", "#1E90FF"),
    ("P10", "Light Blue", "浅蓝色", "#87CEEB"),
    ("P11", "Dark Green", "深绿色", "#006633"),
    ("P12", "Green", "绿色", "#2CA03F"),
    ("P13", "Light Green", "浅绿色", "#90EE90"),
    ("P14", "Brown", "棕色", "#8B4513"),
    ("P15", "Tan", "棕褐色", "#D2B48C"),
    ("P16", "Black", "黑色", "#000000"),
    ("P17", "Dark Grey", "深灰色", "#555555"),
    ("P18", "Grey", "灰色", "#999999"),
    ("P19", "Light Grey", "浅灰色", "#CCCCCC"),
    ("P20", "Peach", "桃色", "#FFDAB9"),
    ("P21", "Magenta", "品红色", "#E91E8C"),
    ("P22", "Neon Yellow", "荧光黄", "#F0FF00"),
    ("P23", "Neon Orange", "荧光橙", "#FF6600"),
    ("P24", "Neon Green", "荧光绿", "#39FF14"),
    ("P25", "Neon Pink", "荧光粉", "#FF6EC7"),
    ("P26", "Pastel Yellow", "淡黄色", "#FFFACD"),
    ("P27", "Pastel Lavender", "淡紫色", "#C8A2C8"),
    ("P28", "Pastel Blue", "淡蓝色", "#AEC6CF"),
    ("P29", "Pastel Green", "淡绿色", "#C1E1C1"),
    ("P30", "Pastel Pink", "淡粉色", "#FFD1DC"),
    ("P31", "Rust", "铁锈色", "#B7410E"),
    ("P32", "Kiwi Lime", "猕猴桃绿", "#ADFF2F"),
    ("P33", "Cyan", "青色", "#00BCD4"),
    ("P34", "Turquoise", "绿松石色", "#30D5C8"),
    ("P35", "Toothpaste", "薄荷蓝", "#B2FFFF"),
    ("P36", "Plum", "梅子色", "#8E4585"),
    ("P37", "Sand", "沙色", "#F4D68C"),
    ("P38", "Butterscotch", "焦糖色", "#E89050"),
    ("P39", "Hot Coral", "珊瑚红", "#FF4040"),
    ("P40", "Salmon", "鲑鱼色", "#FA8072"),
    ("P41", "Lavender", "薰衣草色", "#B57EDC"),
    ("P42", "Robin Egg", "知更鸟蛋蓝", "#1FCECB"),
    ("P43", "Periwinkle", "长春花蓝", "#7B68EE"),
    ("P44", "Sky Blue", "天蓝色", "#5BC2E7"),
    ("P45", "Cheddar", "切达黄", "#FFC125"),
    ("P46", "Fern", "蕨绿色", "#4F7942"),
    ("P47", "Evergreen", "常绿色", "#1B4D3E"),
    ("P48", "Cranapple", "蔓越莓红", "#9B1B30"),
    ("P49", "Prickly Pear", "仙人掌绿", "#72B87C"),
    ("P50", "Blush", "腮红色", "#DE5D83"),
]


def get_palette_rgb():
    """Return list of (code, en_name, cn_name, (r, g, b)) tuples."""
    result = []
    for code, en, cn, hex_color in PERLER_COLORS:
        r = int(hex_color[1:3], 16)
        g = int(hex_color[3:5], 16)
        b = int(hex_color[5:7], 16)
        result.append((code, en, cn, (r, g, b)))
    return result
