"""
map_graphics.py  -  کشیدن شهر: جاده، پیاده‌رو، ساختمان‌ها، درخت، چراغ خیابان
و تصویر پس‌زمینه‌ی کامل (یک بار کشیده می‌شود).
"""
import math
import random
import pygame
from settings import (
    ASPHALT,
    ASPHALT_DARK,
    ASPHALT_EDGE,
    ASPHALT_LIGHT,
    BUILDING_KINDS,
    CELL_SIZE,
    DIRECTIONS,
    FACADE_H,
    GARDEN_ROOF,
    HEIGHT,
    ROOF_COLORS,
    SIDEWALK,
    WALL,
    WALL_COLORS,
    WIDTH,
)
from utils import shade
from grid import is_wall

# رنگ‌ها و اندازه‌های گرافیکی (فقط برای ظاهر)
SIDE = 5                          # عرض پیاده‌رو
CURB_LIGHT = (200, 200, 206)
CURB_DARK = (84, 84, 92)
SIDEWALK_SEAM = (128, 128, 134)
LINE_COLOR = (228, 228, 222)      # خط‌چین وسط جاده
ZEBRA_COLOR = (214, 214, 210)     # خط‌کشی عابر پیاده
BRICK_COLORS = [(176, 98, 76), (158, 86, 68), (190, 120, 92)]
PLANT_GREENS = [(40, 92, 52), (52, 110, 62), (70, 134, 76), (98, 160, 96)]
SHOP_SIGNS = [
    (196, 56, 56), (48, 96, 160), (46, 130, 84), (210, 150, 40), (120, 64, 150)
]
DOOR_COLORS = [(110, 72, 45), (64, 88, 120), (120, 48, 46), (58, 98, 68)]
FRAME_COLOR = (236, 234, 228)


# ---------------------------------------------------------------------
#                            ابزارهای کمکی
# ---------------------------------------------------------------------
def is_road(grid, row, col):
    """آیا خانه داخل ماز است و جاده (غیر دیوار) است؟"""
    return (
        0 <= row < len(grid)
        and 0 <= col < len(grid[0])
        and grid[row][col] != WALL
    )


def road_degree(grid, row, col):
    """تعداد جاده‌های همسایه‌ی یک خانه."""
    return sum(
        1 for dr, dc in DIRECTIONS if is_road(grid, row + dr, col + dc)
    )


def is_junction(grid, row, col):
    """آیا این خانه سه‌راهی یا چهارراه است؟"""
    return is_road(grid, row, col) and road_degree(grid, row, col) >= 3


def vertical_gradient(width, height, top, bottom):
    """تصویر نیمه‌شفاف با گرادیانت عمودی (top و bottom به صورت RGBA)."""
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    for i in range(height):
        t = i / max(1, height - 1)
        col = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(4))
        pygame.draw.line(surf, col, (0, i), (width, i))
    return surf


def horizontal_gradient(width, height, left, right):
    """تصویر نیمه‌شفاف با گرادیانت افقی (left و right به صورت RGBA)."""
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    for i in range(width):
        t = i / max(1, width - 1)
        col = tuple(int(left[k] + (right[k] - left[k]) * t) for k in range(4))
        pygame.draw.line(surf, col, (i, 0), (i, height))
    return surf


def drop_shadow(surf, rect, alpha=55, radius=3, offset=(2, 2)):
    """سایه‌ی نرم کوچک زیر یک شیء روی سقف."""
    shadow = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(
        shadow, (0, 0, 0, alpha), (0, 0, rect.w, rect.h), border_radius=radius
    )
    surf.blit(shadow, (rect.x + offset[0], rect.y + offset[1]))


def weather(surf, x, y, w, h, rng, count):
    """چند لکه‌ی ریز آسفالتی روی یک خط‌کشی می‌گذارد تا فرسوده به نظر برسد."""
    for _ in range(count):
        px = x + rng.randrange(max(1, w))
        py = y + rng.randrange(max(1, h))
        surf.set_at((px, py), ASPHALT)


# ---------------------------------------------------------------------
#                                درخت
# ---------------------------------------------------------------------
_TREE_CACHE = {}


def tree_sprite(variant, radius=7):
    """تصویر یک درخت از بالا (همراه سایه‌ی خودش)."""
    key = (variant, radius)
    if key in _TREE_CACHE:
        return _TREE_CACHE[key]
    r = random.Random(900 + variant * 31 + radius)
    size = radius * 2 + 10
    c = size // 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(surf, (0, 0, 0, 55), (c + 3, c + 4), radius)
    pygame.draw.circle(surf, (34, 82, 46), (c, c), radius)
    for _ in range(8):
        a = r.random() * 6.283
        d = r.random() * radius * 0.55
        bx = c + int(math.cos(a) * d)
        by = c + int(math.sin(a) * d)
        pygame.draw.circle(
            surf, r.choice(PLANT_GREENS), (bx, by), max(2, int(radius * 0.45))
        )
    pygame.draw.circle(
        surf, (124, 180, 110), (c - radius // 3, c - radius // 3),
        max(1, radius // 4)
    )
    pygame.draw.circle(surf, (24, 64, 38), (c, c), radius, 1)
    _TREE_CACHE[key] = surf
    return surf


# ---------------------------------------------------------------------
#                          ساختمان‌ها
# ---------------------------------------------------------------------
def make_building_style(block_id):
    """رنگ سقف، رنگ دیوار، نوع سقف و جنس نمای یک ساختمان را انتخاب می‌کند."""
    rng = random.Random(block_id * 7919 + 17)
    kind = rng.choice(BUILDING_KINDS)
    roof = GARDEN_ROOF if kind == "garden" else rng.choice(ROOF_COLORS)
    wall = rng.choice(WALL_COLORS)
    roof_style = rng.choice(("gable", "gable", "flat"))
    brick = rng.random() < 0.3
    if brick:
        wall = rng.choice(BRICK_COLORS)
    return {
        "kind": kind,
        "roof": roof,
        "wall": wall,
        "roof_style": roof_style,
        "brick": brick,
    }


def find_buildings(grid):
    """
    ساختمان‌ها را پیدا می‌کند:
    هر دسته دیوارِ چسبیده به هم یک ساختمان است.
    خروجی:
    block_of: مشخص می‌کند هر خانه متعلق به کدام ساختمان است.
    styles: ظاهر هر ساختمان را نگهداری می‌کند.
    """
    block_of = {}
    styles = []
    for row in range(len(grid)):
        for col in range(len(grid[0])):
            if grid[row][col] != WALL or (row, col) in block_of:
                continue
            block_id = len(styles)
            block_of[(row, col)] = block_id
            stack = [(row, col)]
            while stack:
                r, c = stack.pop()
                for dr, dc in DIRECTIONS:
                    nr, nc = r + dr, c + dc
                    if is_wall(grid, nr, nc) and (nr, nc) not in block_of:
                        block_of[(nr, nc)] = block_id
                        stack.append((nr, nc))
            styles.append(make_building_style(block_id))
    return block_of, styles


def draw_roof_feature(surf, kind, x, y, roof_h, row, col):
    """وسایل روی بام تخت را می‌کشد: کولر، نورگیر، پنل خورشیدی، درخت یا مخزن آب."""
    cx, cy = x + CELL_SIZE // 2, y + roof_h // 2
    if kind == "ac":
        pick = (row * 3 + col * 5) % 3
        if pick == 0:
            # کولر با پنکه
            unit = pygame.Rect(0, 0, 14, 14)
            unit.center = (cx, cy)
            drop_shadow(surf, unit, 70, 2, (3, 3))
            pygame.draw.rect(surf, (178, 178, 184), unit, border_radius=2)
            pygame.draw.rect(surf, (210, 210, 216), (unit.x + 1, unit.y + 1, 12, 2))
            pygame.draw.rect(surf, (90, 90, 96), unit, 1, border_radius=2)
            pygame.draw.circle(surf, (70, 70, 76), (cx, cy), 5)
            pygame.draw.circle(surf, (125, 125, 132), (cx, cy), 2)
            pygame.draw.line(surf, (96, 96, 102), (cx - 4, cy), (cx + 4, cy), 1)
            pygame.draw.line(surf, (96, 96, 102), (cx, cy - 4), (cx, cy + 4), 1)
        elif pick == 1:
            # نورگیر
            sky = pygame.Rect(0, 0, 16, 10)
            sky.center = (cx, cy)
            drop_shadow(surf, sky, 70, 2, (3, 3))
            pygame.draw.rect(surf, (150, 205, 235), sky, border_radius=2)
            pygame.draw.rect(surf, (190, 228, 246), (sky.x + 1, sky.y + 1, 14, 3))
            pygame.draw.line(surf, (235, 245, 250), sky.midtop, sky.midbottom, 1)
            pygame.draw.rect(surf, (90, 130, 160), sky, 1, border_radius=2)
        else:
            # لوله‌ی تهویه
            pygame.draw.circle(surf, (0, 0, 0), (cx + 2, cy + 2), 3)
            pygame.draw.circle(surf, (120, 120, 126), (cx, cy), 3)
            pygame.draw.circle(surf, (176, 176, 182), (cx, cy), 2)
            pygame.draw.circle(surf, (60, 60, 66), (cx, cy), 1)
    elif kind == "solar":
        # دو پنل خورشیدی کنار هم
        panel_h = max(6, roof_h - 14)
        for px in (x + 5, x + 22):
            panel = pygame.Rect(px, y + 7, 13, panel_h)
            drop_shadow(surf, panel, 70, 1, (2, 2))
            pygame.draw.rect(surf, (38, 62, 112), panel)
            pygame.draw.rect(
                surf, (58, 88, 142),
                (panel.x + 1, panel.y + 1, 11, max(1, panel_h // 3))
            )
            pygame.draw.line(surf, (110, 140, 190), panel.midtop, panel.midbottom, 1)
            pygame.draw.line(
                surf, (110, 140, 190),
                (panel.left, panel.centery), (panel.right, panel.centery), 1
            )
            pygame.draw.rect(surf, (205, 212, 225), panel, 1)
    elif kind == "garden":
        for i, (tx, ty) in enumerate(((x + 12, cy), (x + 28, cy - 1))):
            sprite = tree_sprite((row + col + i) % 3, 7)
            surf.blit(sprite, sprite.get_rect(center=(tx, ty)))
    elif kind == "tank":
        # مخزن آب گرد
        drop_shadow(surf, pygame.Rect(cx - 9, cy - 9, 18, 18), 75, 9, (3, 3))
        pygame.draw.circle(surf, (120, 120, 126), (cx, cy), 9)
        pygame.draw.circle(surf, (175, 175, 182), (cx, cy), 7)
        pygame.draw.circle(surf, (205, 205, 212), (cx - 2, cy - 2), 3)
        pygame.draw.circle(surf, (96, 96, 102), (cx, cy), 9, 1)


def draw_flat_roof(surf, roof, x, y, roof_h, rng):
    """بام تخت: بتن با درز، لکه‌های ریز و گاهی وصله‌ی قیر."""
    C = CELL_SIZE
    pygame.draw.rect(surf, roof, (x, y, C, roof_h))
    seam = shade(roof, 0.93)
    for ly in range(10, roof_h, 10):
        pygame.draw.line(surf, seam, (x, y + ly), (x + C - 1, y + ly))
    for _ in range(18):
        px = x + rng.randrange(C - 1)
        py = y + rng.randrange(max(1, roof_h - 1))
        pygame.draw.rect(
            surf, shade(roof, rng.choice([0.92, 1.08])), (px, py, 2, 2)
        )
    if rng.random() < 0.25:
        pw, ph = rng.randrange(8, 16), rng.randrange(5, 9)
        px = x + rng.randrange(6, C - pw - 5)
        py = y + rng.randrange(5, max(6, roof_h - ph - 4))
        pygame.draw.rect(surf, shade(roof, 0.86), (px, py, pw, ph))
        pygame.draw.rect(surf, shade(roof, 0.74), (px, py, pw, ph), 1)


def draw_gable_roof(surf, roof, x, y, roof_h, rng):
    """بام شیروانی: دو شیب (روشن و تیره)، ردیف‌های سفال و خط‌الراس."""
    C = CELL_SIZE
    ridge = y + roof_h // 2
    light = shade(roof, 1.12)
    dark = shade(roof, 0.8)
    pygame.draw.rect(surf, light, (x, y, C, ridge - y))
    pygame.draw.rect(surf, dark, (x, ridge, C, y + roof_h - ridge))
    for top, bottom, base in ((y, ridge, light), (ridge, y + roof_h, dark)):
        row_line = shade(base, 0.84)
        joint = shade(base, 0.92)
        for i, ty in enumerate(range(top + 3, bottom, 4)):
            pygame.draw.line(surf, row_line, (x, ty), (x + C - 1, ty))
            off = 4 if i % 2 else 0
            for tx in range(x + off, x + C, 8):
                pygame.draw.line(
                    surf, joint, (tx, ty), (tx, min(ty + 3, bottom - 1))
                )
    for _ in range(10):
        px = x + rng.randrange(C - 1)
        py = y + rng.randrange(max(1, roof_h - 1))
        pygame.draw.rect(
            surf, shade(roof, rng.choice([0.9, 1.1])), (px, py, 2, 2)
        )
    pygame.draw.rect(surf, shade(roof, 0.55), (x, ridge - 1, C, 3))
    pygame.draw.line(surf, shade(roof, 1.35), (x, ridge - 1), (x + C - 1, ridge - 1))


def draw_gable_feature(surf, kind, x, y, roof_h, row, col):
    """وسایل روی بام شیروانی: پنل خورشیدی روی شیب یا دودکش آجری."""
    ridge = y + roof_h // 2
    if kind == "solar":
        height = max(6, min(10, y + roof_h - ridge - 5))
        for px in (x + 5, x + 22):
            panel = pygame.Rect(px, ridge + 2, 13, height)
            drop_shadow(surf, panel, 70, 1, (2, 2))
            pygame.draw.rect(surf, (38, 62, 112), panel)
            pygame.draw.rect(
                surf, (58, 88, 142), (panel.x + 1, panel.y + 1, 11, max(1, height // 3))
            )
            pygame.draw.line(surf, (110, 140, 190), panel.midtop, panel.midbottom, 1)
            pygame.draw.rect(surf, (205, 212, 225), panel, 1)
    elif (row * 3 + col * 7) % 5 == 0:
        chim = pygame.Rect(x + 26, y + 4, 8, 8)
        drop_shadow(surf, chim, 80, 1, (3, 3))
        pygame.draw.rect(surf, (156, 80, 64), chim)
        pygame.draw.rect(surf, (110, 56, 46), chim, 1)
        pygame.draw.rect(surf, (48, 40, 40), (chim.x + 2, chim.y + 2, 4, 4))


def draw_lawn(surf, roof, x, y, roof_h, rng):
    """باغ: چمن راه‌راه با لکه‌های ریز."""
    C = CELL_SIZE
    pygame.draw.rect(surf, roof, (x, y, C, roof_h))
    for idx, sx in enumerate(range(0, C, 10)):
        tone = shade(roof, 1.06 if idx % 2 else 0.97)
        pygame.draw.rect(surf, tone, (x + sx, y, 10, roof_h))
    for _ in range(28):
        px = x + rng.randrange(C - 1)
        py = y + rng.randrange(max(1, roof_h - 1))
        pygame.draw.rect(
            surf, shade(roof, rng.choice([0.84, 0.92, 1.1, 1.18])), (px, py, 2, 2)
        )


def draw_garden_feature(surf, x, y, roof_h, row, col, rng):
    """وسایل باغ: استخر، باغچه‌ی گل یا دو درخت."""
    cx, cy = x + CELL_SIZE // 2, y + roof_h // 2
    pick = (row * 7 + col * 13) % 6
    if pick == 0:
        pool = pygame.Rect(0, 0, 22, 12)
        pool.center = (cx, cy)
        pygame.draw.rect(surf, (226, 230, 232), pool.inflate(4, 4), border_radius=4)
        pygame.draw.rect(surf, (58, 150, 198), pool, border_radius=3)
        pygame.draw.rect(
            surf, (112, 204, 230), (pool.x + 2, pool.y + 2, pool.w - 4, 3),
            border_radius=1
        )
        pygame.draw.line(
            surf, (210, 240, 250), (pool.x + 4, pool.bottom - 3),
            (pool.x + 9, pool.bottom - 3), 1
        )
    elif pick == 1:
        bed = pygame.Rect(0, 0, 24, 12)
        bed.center = (cx, cy)
        pygame.draw.rect(surf, (74, 52, 38), bed, border_radius=3)
        pygame.draw.rect(surf, (62, 118, 66), bed.inflate(-4, -4), border_radius=2)
        for _ in range(12):
            fx = bed.x + 3 + rng.randrange(bed.w - 6)
            fy = bed.y + 3 + rng.randrange(bed.h - 6)
            pygame.draw.circle(
                surf,
                rng.choice([(230, 90, 110), (250, 210, 80), (240, 240, 240)]),
                (fx, fy), 1
            )
    else:
        for i, (tx, ty) in enumerate(((x + 12, cy), (x + 28, cy - 1))):
            sprite = tree_sprite((row + col + i) % 3, 7)
            surf.blit(sprite, sprite.get_rect(center=(tx, ty)))


_GLOW = None


def window_glow():
    """هاله‌ی گرم دور پنجره‌ی روشن (یک بار ساخته می‌شود)."""
    global _GLOW
    if _GLOW is None:
        glow = pygame.Surface((25, 17), pygame.SRCALPHA)
        for r, a in ((11, 10), (8, 16), (5, 22)):
            pygame.draw.circle(glow, (255, 214, 120, a), (12, 8), r)
        _GLOW = glow
    return _GLOW


def draw_window(surf, x, wx, fy, wall, lit):
    """یک پنجره با قاب، تیرک وسط، زیرپنجره و شیشه‌ی روشن یا تاریک."""
    C = CELL_SIZE
    if lit:
        surf.set_clip(pygame.Rect(x, fy, C, FACADE_H))
        surf.blit(window_glow(), (wx + 3 - 12, fy + 6 - 8))
        surf.set_clip(None)
        top, bottom = (255, 236, 160), (255, 196, 96)
    else:
        top, bottom = (110, 140, 168), (60, 80, 106)
    pygame.draw.rect(surf, FRAME_COLOR, (wx - 1, fy + 2, 9, 8))
    pygame.draw.rect(surf, top, (wx, fy + 3, 7, 3))
    pygame.draw.rect(surf, bottom, (wx, fy + 6, 7, 3))
    if lit:
        pygame.draw.rect(surf, (214, 130, 74), (wx, fy + 3, 2, 6))
        pygame.draw.rect(surf, (214, 130, 74), (wx + 5, fy + 3, 2, 6))
    else:
        pygame.draw.line(surf, (190, 214, 232), (wx + 1, fy + 7), (wx + 3, fy + 4))
    pygame.draw.line(surf, FRAME_COLOR, (wx + 3, fy + 3), (wx + 3, fy + 8))
    pygame.draw.line(surf, FRAME_COLOR, (wx, fy + 6), (wx + 6, fy + 6))
    pygame.draw.rect(surf, shade(wall, 1.15), (wx - 2, fy + 10, 11, 1))
    pygame.draw.rect(surf, shade(wall, 0.7), (wx - 2, fy + 11, 11, 1))


def draw_door(surf, x, fy, rng):
    """در ورودی با قاب قوسی، پانل، دستگیره و سایبان راه‌راه."""
    door = rng.choice(DOOR_COLORS)
    pygame.draw.rect(
        surf, FRAME_COLOR, (x + 15, fy + 2, 10, 10),
        border_top_left_radius=4, border_top_right_radius=4
    )
    pygame.draw.rect(
        surf, door, (x + 16, fy + 3, 8, 9),
        border_top_left_radius=3, border_top_right_radius=3
    )
    pygame.draw.rect(surf, shade(door, 0.7), (x + 17, fy + 5, 6, 3), 1)
    pygame.draw.rect(surf, shade(door, 0.7), (x + 17, fy + 8, 6, 3), 1)
    pygame.draw.circle(surf, (235, 205, 95), (x + 22, fy + 8), 1)
    for k in range(5):
        awn = (200, 62, 62) if k % 2 == 0 else (244, 244, 240)
        pygame.draw.rect(surf, awn, (x + 13 + k * 3, fy + 1, 3, 3))


def draw_shop(surf, x, fy, rng, lit):
    """مغازه: تابلوی رنگی و ویترین بزرگ."""
    C = CELL_SIZE
    sign = rng.choice(SHOP_SIGNS)
    pygame.draw.rect(surf, shade(sign, 0.55), (x + 3, fy + 1, C - 6, 4))
    pygame.draw.rect(surf, sign, (x + 4, fy + 2, C - 8, 2))
    for lx in range(x + 8, x + C - 10, 5):
        pygame.draw.rect(surf, (255, 255, 255), (lx, fy + 2, 3, 2))
    if lit:
        top, bottom = (255, 232, 150), (244, 184, 90)
    else:
        top, bottom = (126, 164, 196), (70, 100, 130)
    pygame.draw.rect(surf, FRAME_COLOR, (x + 3, fy + 5, C - 6, 7))
    pygame.draw.rect(surf, top, (x + 4, fy + 6, C - 8, 3))
    pygame.draw.rect(surf, bottom, (x + 4, fy + 9, C - 8, 2))
    pygame.draw.rect(surf, shade(FRAME_COLOR, 0.8), (x + 18, fy + 6, 4, 5))
    pygame.draw.line(surf, FRAME_COLOR, (x + 11, fy + 6), (x + 11, fy + 10))
    pygame.draw.line(surf, FRAME_COLOR, (x + 29, fy + 6), (x + 29, fy + 10))
    pygame.draw.line(surf, (236, 246, 252), (x + 6, fy + 10), (x + 9, fy + 7))


def draw_facade(surf, grid, style, row, col, x, y, roof_h, rng):
    """نمای جلوی ساختمان: دیوار، پنجره‌ها، در یا مغازه."""
    C = CELL_SIZE
    wall = style["wall"]
    roof = style["roof"]
    fy = y + roof_h

    # لبه‌ی بام روی نما
    pygame.draw.rect(surf, shade(roof, 0.62), (x, fy - 3, C, 3))
    pygame.draw.rect(surf, wall, (x, fy, C, FACADE_H))

    if style["brick"]:
        brick_line = shade(wall, 0.86)
        for i, ly in enumerate(range(fy + 2, fy + FACADE_H - 1, 3)):
            pygame.draw.line(surf, brick_line, (x, ly), (x + C - 1, ly))
            off = 3 if i % 2 else 0
            for bx in range(x + off, x + C, 6):
                pygame.draw.line(
                    surf, brick_line, (bx, ly),
                    (bx, min(ly + 2, fy + FACADE_H - 1))
                )

    # سایه‌ی زیر بام
    surf.blit(vertical_gradient(C, 5, (0, 0, 0, 95), (0, 0, 0, 0)), (x, fy))

    # پاشنه‌ی ساختمان
    pygame.draw.rect(surf, shade(wall, 0.72), (x, fy + FACADE_H - 2, C, 2))
    pygame.draw.rect(surf, shade(wall, 0.5), (x, fy + FACADE_H - 1, C, 1))

    if not is_wall(grid, row, col - 1):
        pygame.draw.rect(surf, shade(wall, 0.7), (x, fy, 2, FACADE_H))
    if not is_wall(grid, row, col + 1):
        pygame.draw.rect(surf, shade(wall, 0.7), (x + C - 2, fy, 2, FACADE_H))

    door = (row * 5 + col * 3) % 3 == 0
    shop = (
        (not door)
        and style["kind"] in ("ac", "tank")
        and (row * 11 + col * 7) % 4 == 0
    )

    if shop:
        draw_shop(surf, x, fy, rng, rng.random() < 0.5)
        return

    if door:
        xs = [x + 5, x + 28]
    else:
        xs = [x + 5, x + 17, x + 29]
    for wx in xs:
        draw_window(surf, x, wx, fy, wall, rng.random() < 0.4)
    if door:
        draw_door(surf, x, fy, rng)


def draw_building(surf, grid, block_of, styles, row, col, x, y):
    """
    یک خانه از ساختمان را می‌کشد.
    خانه‌های چسبیده یک سقف پیوسته دارند و فقط لبه‌ی بیرونی ساختمان خط می‌خورد.
    """
    style = styles[block_of[(row, col)]]
    roof = style["roof"]
    kind = style["kind"]
    roof_style = style["roof_style"]
    rng = random.Random(row * 1000 + col)
    C = CELL_SIZE

    # اگر خانه‌ی پایینی دیوار نباشد، جلوی ساختمان دیده می‌شود
    has_front = not is_wall(grid, row + 1, col)
    roof_h = C - FACADE_H if has_front else C

    # بام
    if kind == "garden":
        draw_lawn(surf, roof, x, y, roof_h, rng)
    elif roof_style == "gable":
        draw_gable_roof(surf, roof, x, y, roof_h, rng)
    else:
        draw_flat_roof(surf, roof, x, y, roof_h, rng)

    # لبه‌ی بام (برای باغ مثل پرچین)
    dark = shade(roof, 0.5)
    light = shade(roof, 1.22)
    if not is_wall(grid, row - 1, col):
        pygame.draw.rect(surf, dark, (x, y, C, 2))
        pygame.draw.rect(surf, light, (x, y + 2, C, 2))
    if not is_wall(grid, row, col - 1):
        pygame.draw.rect(surf, dark, (x, y, 2, roof_h))
        pygame.draw.rect(surf, light, (x + 2, y, 2, roof_h))
    if not is_wall(grid, row, col + 1):
        pygame.draw.rect(surf, dark, (x + C - 2, y, 2, roof_h))
        pygame.draw.rect(surf, light, (x + C - 4, y, 2, roof_h))

    # وسایل روی بام
    if kind == "garden":
        draw_garden_feature(surf, x, y, roof_h, row, col, rng)
    elif roof_style == "gable":
        draw_gable_feature(surf, kind, x, y, roof_h, row, col)
    else:
        draw_roof_feature(surf, kind, x, y, roof_h, row, col)

    # نمای جلوی ساختمان
    if has_front:
        draw_facade(surf, grid, style, row, col, x, y, roof_h, rng)


# ---------------------------------------------------------------------
#                       پیاده‌رو و جاده
# ---------------------------------------------------------------------
_STRIP_SETS = []


def make_sidewalk_strips(seed):
    """نوار پیاده‌رو (کاشی، جدول، جوی آب) را در چهار جهت می‌سازد."""
    rng = random.Random(seed)
    C, s = CELL_SIZE, SIDE
    top = pygame.Surface((C, s + 3), pygame.SRCALPHA)
    for k in range(0, C, 10):
        tone = shade(SIDEWALK, rng.uniform(0.94, 1.06))
        pygame.draw.rect(top, tone, (k, 0, 10, s - 1))
        pygame.draw.line(top, SIDEWALK_SEAM, (k, 0), (k, s - 2))
    for _ in range(10):
        top.set_at(
            (rng.randrange(C), rng.randrange(s - 1)),
            shade(SIDEWALK, rng.choice((0.88, 1.1)))
        )
    pygame.draw.line(top, CURB_LIGHT, (0, s - 1), (C - 1, s - 1))
    pygame.draw.line(top, CURB_DARK, (0, s), (C - 1, s))
    pygame.draw.rect(top, (0, 0, 0, 40), (0, s + 1, C, 2))
    left = pygame.transform.rotate(top, 90)
    return {
        "top": top,
        "bottom": pygame.transform.flip(top, False, True),
        "left": left,
        "right": pygame.transform.flip(left, True, False),
    }


def get_strip_set(index):
    """چند مدل نوار پیاده‌رو می‌سازد و نگه می‌دارد."""
    while len(_STRIP_SETS) < 3:
        _STRIP_SETS.append(make_sidewalk_strips(31 + len(_STRIP_SETS) * 17))
    return _STRIP_SETS[index % 3]


def draw_corner_walk(surf, x, y, right, bottom):
    """گوشه‌ی کوچک پیاده‌رو (جایی که دو پیاده‌رو به هم می‌رسند)."""
    s = SIDE
    rx = x + (CELL_SIZE - s if right else 0)
    ry = y + (CELL_SIZE - s if bottom else 0)
    pygame.draw.rect(surf, SIDEWALK, (rx, ry, s, s))
    ix = rx if right else rx + s - 1
    iy = ry if bottom else ry + s - 1
    pygame.draw.line(surf, CURB_LIGHT, (ix, ry), (ix, ry + s - 1))
    pygame.draw.line(surf, CURB_LIGHT, (rx, iy), (rx + s - 1, iy))


def draw_road(surf, grid, row, col, x, y, rng):
    """
    جزئیات یک خانه‌ی جاده را می‌کشد (آسفالت پایه از قبل کشیده شده):
    بافت، ترک، وصله، خط‌کشی، پیاده‌رو، جدول و سایه‌ی ساختمان‌ها.
    """
    C = CELL_SIZE
    s = SIDE
    side_len = s + 3

    # دانه‌های آسفالت
    for _ in range(30):
        px = x + rng.randrange(C)
        py = y + rng.randrange(C)
        surf.set_at((px, py), rng.choice([ASPHALT_LIGHT, ASPHALT_DARK]))
    for _ in range(5):
        px = x + rng.randrange(C - 1)
        py = y + rng.randrange(C - 1)
        pygame.draw.rect(
            surf, rng.choice([ASPHALT_LIGHT, ASPHALT_DARK]), (px, py, 2, 2)
        )

    # وصله‌ی تعمیر
    if rng.random() < 0.08:
        pw, ph = rng.randrange(10, 20), rng.randrange(8, 16)
        px = x + rng.randrange(4, C - pw - 3)
        py = y + rng.randrange(4, C - ph - 3)
        pygame.draw.rect(surf, shade(ASPHALT, 0.88), (px, py, pw, ph))
        pygame.draw.rect(surf, shade(ASPHALT, 0.76), (px, py, pw, ph), 1)

    # لکه‌ی روغن
    if rng.random() < 0.10:
        stain = pygame.Surface((14, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(stain, (10, 10, 12, 50), (0, 0, 14, 10))
        surf.blit(stain, (x + rng.randrange(6, C - 20), y + rng.randrange(6, C - 16)))

    # ترک
    if rng.random() < 0.2:
        cx = x + rng.randrange(8, C - 8)
        cy = y + rng.randrange(8, C - 8)
        mid = (cx + rng.randrange(-6, 7), cy + rng.randrange(-6, 7))
        end = (mid[0] + rng.randrange(-6, 7), mid[1] + rng.randrange(-6, 7))
        pygame.draw.lines(surf, ASPHALT_DARK, False, [(cx, cy), mid, end], 1)

    # دریچه‌ی فاضلاب
    if rng.random() < 0.05:
        mx = x + rng.randrange(11, C - 11)
        my = y + rng.randrange(11, C - 11)
        pygame.draw.circle(surf, (44, 46, 52), (mx, my), 4)
        pygame.draw.circle(surf, (88, 90, 98), (mx, my), 4, 1)
        pygame.draw.line(surf, (88, 90, 98), (mx - 2, my), (mx + 2, my), 1)
        pygame.draw.line(surf, (88, 90, 98), (mx, my - 2), (mx, my + 2), 1)

    up = is_road(grid, row - 1, col)
    down = is_road(grid, row + 1, col)
    left = is_road(grid, row, col - 1)
    right = is_road(grid, row, col + 1)
    deg = int(up) + int(down) + int(left) + int(right)
    cx, cy = x + C // 2, y + C // 2

    # عابر پیاده: فقط در جاده‌ی مستقیم کنار چهارراه
    zebra = None
    if deg == 2:
        if left and right:
            if is_junction(grid, row, col + 1):
                zebra = "right"
            elif is_junction(grid, row, col - 1):
                zebra = "left"
        elif up and down:
            if is_junction(grid, row + 1, col):
                zebra = "down"
            elif is_junction(grid, row - 1, col):
                zebra = "up"
    if rng.random() > 0.8:
        zebra = None

    if zebra:
        for i in range(4):
            if zebra == "right":
                rect = (x + C - 20 + i * 5, y + 4, 3, C - 8)
            elif zebra == "left":
                rect = (x + 5 + i * 5, y + 4, 3, C - 8)
            elif zebra == "down":
                rect = (x + 4, y + C - 20 + i * 5, C - 8, 3)
            else:
                rect = (x + 4, y + 5 + i * 5, C - 8, 3)
            pygame.draw.rect(surf, ZEBRA_COLOR, rect)
            weather(surf, rect[0], rect[1], rect[2], rect[3], rng, 2)

    # خط‌چین وسط جاده (در چهارراه و سه‌راهی خط نمی‌کشیم)
    if deg < 3:
        segs = []
        if left and zebra != "left":
            segs.append((x + 5, cy - 1, 10, 2))
        if right and zebra != "right":
            segs.append((x + 25, cy - 1, 10, 2))
        if up and zebra != "up":
            segs.append((cx - 1, y + 5, 2, 10))
        if down and zebra != "down":
            segs.append((cx - 1, y + 25, 2, 10))
        for seg in segs:
            pygame.draw.rect(surf, LINE_COLOR, seg)
            weather(surf, seg[0], seg[1], seg[2], seg[3], rng, 3)

    # پیاده‌رو کنار ساختمان‌ها
    top_w = is_wall(grid, row - 1, col)
    bottom_w = is_wall(grid, row + 1, col)
    left_w = is_wall(grid, row, col - 1)
    right_w = is_wall(grid, row, col + 1)
    strips = get_strip_set(rng.randrange(3))

    if top_w:
        surf.blit(strips["top"], (x, y))
    if bottom_w:
        surf.blit(strips["bottom"], (x, y + C - side_len))
    if left_w:
        surf.blit(strips["left"], (x, y))
    if right_w:
        surf.blit(strips["right"], (x + C - side_len, y))

    # گوشه‌های پیاده‌رو (ساختمان فقط از گوشه مجاور است)
    if is_wall(grid, row - 1, col - 1) and not top_w and not left_w:
        draw_corner_walk(surf, x, y, False, False)
    if is_wall(grid, row - 1, col + 1) and not top_w and not right_w:
        draw_corner_walk(surf, x, y, True, False)
    if is_wall(grid, row + 1, col - 1) and not bottom_w and not left_w:
        draw_corner_walk(surf, x, y, False, True)
    if is_wall(grid, row + 1, col + 1) and not bottom_w and not right_w:
        draw_corner_walk(surf, x, y, True, True)

    # سایه‌ی نرم ساختمان روی جاده
    if top_w:
        surf.blit(
            vertical_gradient(C, 16, (6, 8, 20, 105), (0, 0, 0, 0)), (x, y)
        )
    if left_w:
        surf.blit(
            horizontal_gradient(14, C, (6, 8, 20, 90), (0, 0, 0, 0)), (x, y)
        )


def road_blotches(seed=3):
    """لکه‌های بزرگ و نرم روشن و تیره که یک‌دستی آسفالت را می‌شکنند."""
    rng = random.Random(seed)
    gw, gh = WIDTH // 8 + 2, HEIGHT // 8 + 2
    small = pygame.Surface((gw, gh), pygame.SRCALPHA)
    for gx in range(gw):
        for gy in range(gh):
            if rng.random() < 0.5:
                small.set_at((gx, gy), (255, 255, 255, rng.randrange(0, 12)))
            else:
                small.set_at((gx, gy), (0, 0, 0, rng.randrange(0, 20)))
    return pygame.transform.smoothscale(small, (WIDTH, HEIGHT))


# ---------------------------------------------------------------------
#                     چراغ خیابان و درخت کنار جاده
# ---------------------------------------------------------------------
_LAMP_GLOW = None


def lamp_glow():
    """هاله‌ی نور چراغ خیابان (یک بار ساخته می‌شود)."""
    global _LAMP_GLOW
    if _LAMP_GLOW is None:
        size = 36
        glow = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        for rr in range(17, 0, -1):
            alpha = int(4 + 30 * (1 - rr / 17) ** 2)
            pygame.draw.circle(glow, (255, 230, 150, alpha), (c, c), rr)
        _LAMP_GLOW = glow
    return _LAMP_GLOW


def draw_lamp(surf, px, py, dx, dy):
    """چراغ خیابان: پایه روی پیاده‌رو و بازوی کوتاه به سمت جاده."""
    hx, hy = px + dx * 5, py + dy * 5
    glow = lamp_glow()
    surf.blit(glow, glow.get_rect(center=(hx, hy)))
    pygame.draw.line(surf, (36, 38, 44), (px + 1, py + 2), (hx + 1, hy + 2), 2)
    pygame.draw.line(surf, (70, 72, 80), (px, py), (hx, hy), 2)
    pygame.draw.circle(surf, (60, 62, 70), (px, py), 2)
    pygame.draw.circle(surf, (84, 86, 94), (hx, hy), 4)
    pygame.draw.circle(surf, (255, 244, 200), (hx, hy), 3)
    pygame.draw.circle(surf, (255, 255, 240), (hx - 1, hy - 1), 1)


def draw_street_props(surf, grid):
    """چراغ‌های خیابان و درخت‌های کنار پیاده‌رو را می‌گذارد."""
    C = CELL_SIZE
    for row in range(len(grid)):
        for col in range(len(grid[0])):
            if grid[row][col] == WALL:
                continue
            sides = []
            if is_wall(grid, row - 1, col):
                sides.append("top")
            if is_wall(grid, row + 1, col):
                sides.append("bottom")
            if is_wall(grid, row, col - 1):
                sides.append("left")
            if is_wall(grid, row, col + 1):
                sides.append("right")
            if not sides:
                continue
            r = random.Random(row * 7127 + col * 313 + 11)
            roll = r.random()
            side = r.choice(sides)
            pos = r.randrange(11, C - 11)
            variant = r.randrange(3)
            x, y = col * C, row * C
            if side == "top":
                px, py, dx, dy = x + pos, y + 2, 0, 1
            elif side == "bottom":
                px, py, dx, dy = x + pos, y + C - 3, 0, -1
            elif side == "left":
                px, py, dx, dy = x + 2, y + pos, 1, 0
            else:
                px, py, dx, dy = x + C - 3, y + pos, -1, 0
            if roll < 0.10:
                draw_lamp(surf, px, py, dx, dy)
            elif roll < 0.19:
                sprite = tree_sprite(variant, 8)
                surf.blit(sprite, sprite.get_rect(center=(px, py)))


def apply_vignette(surf):
    """لبه‌های تصویر را کمی تیره می‌کند تا عمق و حال‌وهوای سینمایی بدهد."""
    vignette = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    steps = 48
    for i in range(steps):
        alpha = int(90 * (1 - i / steps) ** 2)
        pygame.draw.rect(
            vignette,
            (0, 0, 0, alpha),
            (i, i, WIDTH - 2 * i, HEIGHT - 2 * i),
            1
        )
    surf.blit(vignette, (0, 0))


def build_background(grid):
    """کل شهر را یک بار روی یک تصویر می‌کشد و برمی‌گرداند."""
    surf = pygame.Surface((WIDTH, HEIGHT))
    rng = random.Random(7)

    # 1) آسفالت یک‌پارچه برای همه‌جا + لکه‌های بزرگ (ساختمان‌ها بعداً روی آن می‌نشینند)
    surf.fill(ASPHALT)
    surf.blit(road_blotches(), (0, 0))

    # ساختمان‌ها را پیدا کن
    block_of, styles = find_buildings(grid)

    # 2) جزئیات جاده‌ها
    for row in range(len(grid)):
        for col in range(len(grid[0])):
            if grid[row][col] != WALL:
                draw_road(
                    surf, grid, row, col, col * CELL_SIZE, row * CELL_SIZE, rng
                )

    # 3) ساختمان‌ها
    for row in range(len(grid)):
        for col in range(len(grid[0])):
            if grid[row][col] == WALL:
                draw_building(
                    surf, grid, block_of, styles, row, col,
                    col * CELL_SIZE, row * CELL_SIZE
                )

    # 4) چراغ خیابان و درخت
    draw_street_props(surf, grid)

    apply_vignette(surf)
    return surf.convert()


# === GTA2_CITY_PATCH (auto) ===
try:
    import gta2_city as _gta2_city
    _base_build_background = build_background
    def build_background(*args, **kwargs):
        result = _base_build_background(*args, **kwargs)
        try:
            return _gta2_city.decorate_result(result, args, kwargs)
        except Exception as _exc:
            print("[gta2_city] skipped:", _exc)
            return result
except Exception as _exc:
    print("[gta2_city] not active:", _exc)
