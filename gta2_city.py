# gta2_city.py (Enhanced 3D Architectural Depth Edition)
import math
import random
import zlib
import pygame

try:
    import settings as _s
    ROWS = int(getattr(_s, "ROWS", 15))
    COLS = int(getattr(_s, "COLS", 20))
    CELL = int(getattr(_s, "CELL_SIZE", 40))
except Exception:
    ROWS, COLS, CELL = 15, 20, 40

# ---------------- تنظیمات ظاهری ----------------
ENABLED = True
ROAD_BASE_COLOR = (44, 47, 54)        # آسفالت تیره و تمیز
CENTER_LINE_COLOR = (245, 248, 252)  # خط ممتد و براق وسط خیابان
EDGE_LINE_COLOR = (235, 238, 244)    # خط ممتد حاشیه جدول
BUILDING_3D_SCALE = 1.05             # ضریب عمق سه‌بعدی ساختمان‌ها
STREETLIGHT_CHANCE = 0.22            # تراکم تیر چراغ برق
NEON_ACCENT_CHANCE = 0.32            # نئون لبه‌ی پنت‌هاوس‌ها
PARK_CHANCE = 0.27                   # تراکم پارک‌ها و فضای سبز
STREET_TREE_CHANCE = 0.48            # درختان کنار پیاده‌رو
DEBUG_SAVE_PNG = False
# ------------------------------------------------

DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1)]
SAMPLES = [
    (0.28, 0.28), (0.50, 0.28), (0.72, 0.28),
    (0.28, 0.50),               (0.72, 0.50),
    (0.28, 0.72), (0.50, 0.72), (0.72, 0.72),
]

# پالت‌های معماری غنی (دیوار جنوب، دیوار شرق، لبه بام، کف بام، نور پنجره، رنگ نئون)
ARCH_STYLES = [
    # 0: شیشه و فولاد مدرن (آبی نفتی و شیشه‌های رفلکس)
    ((62, 78, 98), (42, 54, 70), (124, 136, 152), (50, 58, 68), (220, 240, 255), (70, 220, 255)),
    # 1: آجر قرمز و گرانیت کلاسیک نیویورکی
    ((118, 62, 52), (82, 40, 34), (156, 142, 134), (64, 58, 56), (255, 214, 120), None),
    # 2: بتن مدرن تجاری با کتیبه‌های سنگی
    ((88, 94, 104), (58, 64, 72), (146, 150, 158), (56, 60, 68), (255, 228, 145), (255, 175, 50)),
    # 3: برج مدرن تاریک شرکتی (Midnight Corporate)
    ((52, 62, 80), (34, 42, 56), (112, 122, 136), (40, 46, 54), (255, 235, 165), (255, 80, 100)),
    # 4: ماسه‌سنگ و معماری آرت دکو (بژ/شنی)
    ((116, 106, 92), (82, 74, 64), (162, 154, 142), (68, 64, 60), (255, 220, 130), None),
    # 5: صنعتی و لوفت‌های مدرن (سبز زیتونی سنگی)
    ((72, 84, 80), (48, 58, 56), (128, 136, 132), (52, 58, 56), (245, 222, 140), (90, 245, 185)),
]

TREE_PALETTES = [
    ((30, 78, 42), (48, 108, 56), (78, 144, 74), (122, 182, 100)),
    ((28, 72, 50), (44, 98, 64), (68, 130, 88), (110, 168, 122)),
    ((42, 90, 38), (64, 120, 48), (98, 158, 66), (146, 194, 88)),
    ((66, 80, 32), (100, 114, 42), (138, 148, 58), (182, 180, 86)),
    ((116, 58, 32), (158, 86, 38), (198, 120, 50), (228, 162, 72)),
    ((38, 88, 52), (64, 122, 70), (206, 132, 162), (242, 196, 210)),
]
FLOWER_COLS = [(226, 70, 80), (244, 200, 60), (236, 236, 240), (190, 90, 200), (240, 140, 60)]
STATS = {}

def _clamp(v, lo=0, hi=255):
    return max(lo, min(hi, int(v)))

def _tint(col, delta):
    return (_clamp(col[0] + delta), _clamp(col[1] + delta), _clamp(col[2] + delta))

def _frand(seed, *key):
    h = zlib.crc32(repr((seed,) + key).encode("utf-8")) & 0xFFFFFFFF
    return (h % 1000003) / 1000003.0

def _variant_from(x):
    if x < 0.30: return 0
    if x < 0.55: return 1
    if x < 0.80: return 2
    if x < 0.90: return 3
    if x < 0.95: return 4
    return 5

def _is_asphalt_px(p):
    r, g, b = p[0], p[1], p[2]
    if max(r, g, b) - min(r, g, b) > 35:
        return False
    return (r + g + b) / 3.0 <= 108

def _detect_roads_from_surf(surf):
    w, h = surf.get_size()
    road = [[False] * COLS for _ in range(ROWS)]
    for r in range(ROWS):
        for c in range(COLS):
            x0, y0 = c * CELL, r * CELL
            votes = 0
            for fx, fy in SAMPLES:
                x = min(w - 1, int(x0 + fx * CELL))
                y = min(h - 1, int(y0 + fy * CELL))
                if _is_asphalt_px(surf.get_at((x, y))):
                    votes += 1
            road[r][c] = votes >= 4
    return road

def _extract_roads(args, kwargs, surf):
    candidates = list(args) + list(kwargs.values())
    for item in candidates:
        if isinstance(item, (list, tuple)) and len(item) == ROWS:
            first = item[0]
            if isinstance(first, (list, tuple)) and len(first) == COLS:
                if all(isinstance(v, (int, bool)) for row in item for v in row):
                    score_true, n_true = 0, 0
                    score_false, n_false = 0, 0
                    for r in range(ROWS):
                        for c in range(COLS):
                            p = surf.get_at((c * CELL + CELL // 2, r * CELL + CELL // 2))
                            asph = 1 if _is_asphalt_px(p) else 0
                            if item[r][c]:
                                score_true += asph
                                n_true += 1
                            else:
                                score_false += asph
                                n_false += 1
                    r_true = score_true / float(max(1, n_true))
                    r_false = score_false / float(max(1, n_false))
                    truthy_is_road = r_true >= r_false
                    return [[(bool(item[r][c]) if truthy_is_road else not bool(item[r][c]))
                             for c in range(COLS)] for r in range(ROWS)]
    return _detect_roads_from_surf(surf)

def _is_road(road, r, c):
    return 0 <= r < ROWS and 0 <= c < COLS and road[r][c]

def _open_count(road, r, c):
    if not _is_road(road, r, c): return 0
    n = 0
    for d in DIRS:
        if _is_road(road, r + d[0], c + d[1]): n += 1
    return n

def _edge_rect(x0, y0, d, a, b, s=0, e=None):
    if e is None: e = CELL
    dr, dc = d
    if dr == -1: return pygame.Rect(x0 + s, y0 + a, e - s, b - a)
    if dr == 1:  return pygame.Rect(x0 + s, y0 + CELL - b, e - s, b - a)
    if dc == -1: return pygame.Rect(x0 + a, y0 + s, b - a, e - s)
    return pygame.Rect(x0 + CELL - b, y0 + s, b - a, e - s)

def _side_pt(x0, y0, d, off, along):
    dr, dc = d
    if dr == -1: return (x0 + along, y0 + off)
    if dr == 1:  return (x0 + along, y0 + CELL - off)
    if dc == -1: return (x0 + off, y0 + along)
    return (x0 + CELL - off, y0 + along)

_GLOW_CACHE = {}
def _radial_glow(radius, color, max_alpha=70):
    key = (radius, tuple(color[:3]), max_alpha)
    s = _GLOW_CACHE.get(key)
    if s is None:
        s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for i in range(radius, 0, -1):
            t = 1.0 - (i / float(radius))
            a = int(max_alpha * (t * t))
            pygame.draw.circle(s, (color[0], color[1], color[2], a), (radius, radius), i)
        _GLOW_CACHE[key] = s
    return s

# ---------------- 1. رندر آسفالت تمیز و خطوط ممتد ----------------
def _draw_asphalt_cell(surf, road, r, c, seed):
    x0, y0 = c * CELL, r * CELL
    v = int(_frand(seed, "tone", r, c) * 3) - 1
    base = (ROAD_BASE_COLOR[0] + v, ROAD_BASE_COLOR[1] + v, ROAD_BASE_COLOR[2] + v)
    pygame.draw.rect(surf, base, (x0, y0, CELL, CELL))
    rng = random.Random(zlib.crc32(("%d_%d_%d" % (seed, r, c)).encode()))
    for _ in range(25):
        px = x0 + rng.randint(0, CELL - 1)
        py = y0 + rng.randint(0, CELL - 1)
        dv = rng.choice([-2, -1, 1, 2])
        surf.set_at((px, py), (_clamp(base[0] + dv), _clamp(base[1] + dv), _clamp(base[2] + dv)))

def _draw_bend_center_solid(M, x0, y0, d1, d2):
    east = (d1[1] > 0 or d2[1] > 0)
    south = (d1[0] > 0 or d2[0] > 0)
    cx = x0 + (CELL if east else 0)
    cy = y0 + (CELL if south else 0)
    if not south and not east:
        a0 = 0.0
    elif not south and east:
        a0 = math.pi * 0.5
    elif south and east:
        a0 = math.pi
    else:
        a0 = math.pi * 1.5
    radius = CELL * 0.5
    steps = 12
    pts = []
    pts_sh = []
    for i in range(steps + 1):
        t = a0 + (i / float(steps)) * (math.pi * 0.5)
        px = cx + radius * math.cos(t)
        py = cy + radius * math.sin(t)
        pts.append((int(round(px)), int(round(py))))
        pts_sh.append((int(round(px)) + 1, int(round(py)) + 1))
    pygame.draw.lines(M, (18, 20, 24, 140), False, pts_sh, 3)
    pygame.draw.lines(M, CENTER_LINE_COLOR, False, pts, 2)
    STATS["solid_line"] = STATS.get("solid_line", 0) + 1

def _draw_road_curbs_and_lines(surf, M, road, r, c, seed):
    x0, y0 = c * CELL, r * CELL
    open_dirs = [d for d in DIRS if _is_road(road, r + d[0], c + d[1])]
    walls = [d for d in DIRS if d not in open_dirs]
    
    for d in walls:
        pygame.draw.rect(surf, (156, 160, 166), _edge_rect(x0, y0, d, 0, 3))
        curb_col = (215, 218, 224) if (d[0] == -1 or d[1] == -1) else (120, 124, 130)
        pygame.draw.rect(surf, curb_col, _edge_rect(x0, y0, d, 3, 4))
        pygame.draw.rect(surf, (26, 28, 32), _edge_rect(x0, y0, d, 4, 5))
        edge_col = (EDGE_LINE_COLOR[0], EDGE_LINE_COLOR[1], EDGE_LINE_COLOR[2], 180)
        pygame.draw.rect(M, edge_col, _edge_rect(x0, y0, d, 6, 8))

    for sx in (-1, 1):
        for sy in (-1, 1):
            if (_is_road(road, r + sy, c) and _is_road(road, r, c + sx)
                    and not _is_road(road, r + sy, c + sx)):
                cx = x0 + (CELL - 4 if sx > 0 else 0)
                cy = y0 + (CELL - 4 if sy > 0 else 0)
                pygame.draw.rect(surf, (26, 28, 32), (cx, cy, 4, 4))
                ix = x0 + (CELL - 3 if sx > 0 else 0)
                iy = y0 + (CELL - 3 if sy > 0 else 0)
                pygame.draw.rect(surf, (156, 160, 166), (ix, iy, 3, 3))

    cnt = len(open_dirs)
    if cnt == 0:
        return
    cxm, cym = x0 + CELL // 2, y0 + CELL // 2

    if cnt == 2:
        d1, d2 = open_dirs[0], open_dirs[1]
        opposite = (d1[0] == -d2[0] and d1[1] == -d2[1])
        if opposite:
            if d1[0] == 0:
                pygame.draw.line(M, (18, 20, 24, 140), (x0, cym + 1), (x0 + CELL, cym + 1), 3)
                pygame.draw.line(M, CENTER_LINE_COLOR, (x0, cym), (x0 + CELL, cym), 2)
            else:
                pygame.draw.line(M, (18, 20, 24, 140), (cxm + 1, y0), (cxm + 1, y0 + CELL), 3)
                pygame.draw.line(M, CENTER_LINE_COLOR, (cxm, y0), (cxm, y0 + CELL), 2)
            STATS["solid_line"] = STATS.get("solid_line", 0) + 1
            return
        else:
            _draw_bend_center_solid(M, x0, y0, d1, d2)
            return

    for d in open_dirs:
        dr, dc = d
        ex = cxm + dc * (CELL // 2)
        ey = cym + dr * (CELL // 2)
        pygame.draw.line(M, (18, 20, 24, 140), (cxm + 1, cym + 1), (ex + 1, ey + 1), 3)
        pygame.draw.line(M, CENTER_LINE_COLOR, (cxm, cym), (ex, ey), 2)
        STATS["solid_line"] = STATS.get("solid_line", 0) + 1

    if cnt >= 3:
        pygame.draw.circle(M, (18, 20, 24, 140), (cxm + 1, cym + 1), 2)
        pygame.draw.circle(M, CENTER_LINE_COLOR, (cxm, cym), 2)

# ---------------- 2. پیاده‌رو، بلوک‌بندی، پارک ----------------
def _draw_block_sidewalk_base(surf, road):
    for r in range(ROWS):
        for c in range(COLS):
            if road[r][c]:
                continue
            x0, y0 = c * CELL, r * CELL
            pygame.draw.rect(surf, (150, 154, 160), (x0, y0, CELL, CELL))
            for k in range(0, CELL, 10):
                pygame.draw.line(surf, (132, 136, 142), (x0 + k, y0), (x0 + k, y0 + CELL - 1))
                pygame.draw.line(surf, (132, 136, 142), (x0, y0 + k), (x0 + CELL - 1, y0 + k))

def _pack_buildings(road, seed):
    used = [[road[r][c] for c in range(COLS)] for r in range(ROWS)]
    shapes = [(2, 3), (3, 2), (2, 2), (2, 2), (1, 3), (3, 1), (1, 2), (2, 1), (1, 1)]
    buildings = []
    rng = random.Random(seed ^ 0x5A3C)
    for r in range(ROWS):
        for c in range(COLS):
            if used[r][c]:
                continue
            order = list(shapes[:-1])
            rng.shuffle(order)
            order.append((1, 1))
            for bh, bw in order:
                if r + bh > ROWS or c + bw > COLS:
                    continue
                ok = True
                for rr in range(r, r + bh):
                    for cc in range(c, c + bw):
                        if used[rr][cc]:
                            ok = False
                            break
                    if not ok:
                        break
                if ok:
                    for rr in range(r, r + bh):
                        for cc in range(c, c + bw):
                            used[rr][cc] = True
                    buildings.append((r, c, bh, bw))
                    break
    return buildings

def _choose_parks(buildings, seed):
    keep, parks = [], []
    for (r0, c0, bh, bw) in buildings:
        area = bh * bw
        p = PARK_CHANCE if area >= 2 else PARK_CHANCE * 0.45
        if _frand(seed, "park", r0, c0) < p:
            parks.append((r0, c0, bh, bw))
        else:
            keep.append((r0, c0, bh, bw))
    return keep, parks

_TREE_CACHE = {}
def _tree_sprite(radius, variant):
    key = (radius, variant)
    s = _TREE_CACHE.get(key)
    if s is not None:
        return s
    dark, mid, light, hi = TREE_PALETTES[variant % len(TREE_PALETTES)]
    size = radius * 2 + 4
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    cx = cy = size // 2
    rng = random.Random(radius * 131 + variant * 17)
    pygame.draw.circle(s, dark, (cx, cy), radius)
    lobes = []
    n = 6 if radius >= 6 else 5
    for i in range(n):
        a = 6.2831853 * i / n + rng.random() * 0.5
        dd = radius * 0.5
        lobes.append((int(cx + math.cos(a) * dd), int(cy + math.sin(a) * dd),
                      max(2, int(radius * 0.55))))
    for lx, ly, lr in lobes:
        pygame.draw.circle(s, mid, (lx, ly), lr)
    for lx, ly, lr in lobes:
        pygame.draw.circle(s, light, (lx - 1, ly - 1), max(1, lr - 2))
    pygame.draw.circle(s, hi, (cx - radius // 3, cy - radius // 3), max(1, radius // 3))
    for _ in range(radius * 2):
        a = rng.random() * 6.2831853
        dd = rng.random() * radius * 0.85
        s.set_at((int(cx + math.cos(a) * dd), int(cy + math.sin(a) * dd)), dark)
    pygame.draw.circle(s, dark, (cx, cy), radius, 1)
    shade = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(shade, (0, 0, 20, 70), (cx, cy), radius)
    pygame.draw.circle(shade, (0, 0, 0, 0), (cx - 2, cy - 2), max(1, radius - 1))
    s.blit(shade, (0, 0))
    _TREE_CACHE[key] = s
    return s

def _draw_trees(surf, SH, trees):
    trees.sort(key=lambda t: t[1])
    for (x, y, rad, var) in trees:
        pygame.draw.circle(SH, (0, 0, 0, 58), (x + rad // 2 + 2, y + rad // 2 + 3), rad)
    surf.blit(SH, (0, 0))
    for (x, y, rad, var) in trees:
        spr = _tree_sprite(rad, var)
        surf.blit(spr, (x - spr.get_width() // 2, y - spr.get_height() // 2))

def _collect_street_trees(road, seed, trees):
    if STREET_TREE_CHANCE <= 0:
        return
    for r in range(ROWS):
        for c in range(COLS):
            if not road[r][c]:
                continue
            open_dirs = [d for d in DIRS if _is_road(road, r + d[0], c + d[1])]
            if len(open_dirs) != 2:
                continue
            a, b = open_dirs
            if not (a[0] == -b[0] and a[1] == -b[1]):
                continue
            if (_open_count(road, r + a[0], c + a[1]) >= 3
                    or _open_count(road, r + b[0], c + b[1]) >= 3):
                continue
            x0, y0 = c * CELL, r * CELL
            for d in DIRS:
                if d in open_dirs:
                    continue
                nr, nc = r + d[0], c + d[1]
                if not (0 <= nr < ROWS and 0 <= nc < COLS):
                    continue
                if _frand(seed, "st", r, c, d[0], d[1]) > STREET_TREE_CHANCE:
                    continue
                along = 11 if _frand(seed, "sa", r, c, d[0], d[1]) > 0.5 else 29
                px, py = _side_pt(x0, y0, d, -2, along)
                rad = 4 if _frand(seed, "sr", r, c, d[0], d[1]) < 0.55 else 5
                var = _variant_from(_frand(seed, "sv", r, c, d[0], d[1]))
                trees.append((px, py, rad, var))
                STATS["street_tree"] = STATS.get("street_tree", 0) + 1

def _park_bench(surf, SH, rect):
    pygame.draw.rect(SH, (0, 0, 0, 60), rect.move(1, 2))
    pygame.draw.rect(surf, (58, 44, 34), rect.inflate(2, 2))
    pygame.draw.rect(surf, (150, 104, 60), rect)
    if rect.width >= rect.height:
        pygame.draw.line(surf, (110, 72, 40), (rect.left, rect.centery), (rect.right - 1, rect.centery))
    else:
        pygame.draw.line(surf, (110, 72, 40), (rect.centerx, rect.top), (rect.centerx, rect.bottom - 1))

def _draw_fountain(surf, cx, cy, R):
    pygame.draw.circle(surf, (150, 152, 156), (cx, cy), R)
    pygame.draw.circle(surf, (118, 120, 126), (cx, cy), R, 1)
    pygame.draw.circle(surf, (86, 152, 198), (cx, cy), R - 2)
    pygame.draw.circle(surf, (120, 186, 224), (cx - 1, cy - 1), R - 4)
    pygame.draw.circle(surf, (170, 214, 238), (cx, cy), max(2, R - 7), 1)
    pygame.draw.circle(surf, (214, 238, 250), (cx, cy), 2)
    surf.set_at((cx, cy), (255, 255, 255))
    pygame.draw.arc(surf, (240, 250, 255),
                    pygame.Rect(cx - R + 3, cy - R + 3, 2 * (R - 3), 2 * (R - 3)), 2.4, 3.4, 1)

def _draw_flowerbed(surf, cx, cy, R, rng):
    pygame.draw.circle(surf, (170, 162, 140), (cx, cy), R + 1)
    pygame.draw.circle(surf, (74, 122, 62), (cx, cy), R)
    base = rng.choice(FLOWER_COLS)
    alt = rng.choice(FLOWER_COLS)
    for _ in range(R * 3):
        a = rng.random() * 6.2831853
        dd = rng.random() * (R - 1.5)
        px = int(cx + math.cos(a) * dd)
        py = int(cy + math.sin(a) * dd)
        col = base if rng.random() < 0.6 else alt
        surf.set_at((px, py), col)
        if rng.random() < 0.3:
            surf.set_at((px + 1, py), col)
    pygame.draw.circle(surf, (50, 98, 50), (cx, cy), max(1, R // 3))

def _draw_pond(surf, px, py, rng):
    w = rng.randint(16, 20)
    h = rng.randint(11, 14)
    rect = pygame.Rect(0, 0, w, h)
    rect.center = (px, py)
    pygame.draw.ellipse(surf, (176, 168, 140), rect.inflate(4, 4))
    pygame.draw.ellipse(surf, (66, 126, 176), rect)
    pygame.draw.ellipse(surf, (96, 160, 206), rect.inflate(-4, -4))
    hl = pygame.Rect(rect.left + 3, rect.top + 2, max(3, w // 3), max(2, h // 5))
    pygame.draw.ellipse(surf, (170, 214, 238), hl)
    for _ in range(3):
        lx = px + rng.randint(-(w // 4), w // 4)
        ly = py + rng.randint(-(h // 4), h // 4)
        pygame.draw.circle(surf, (60, 140, 70), (lx, ly), 2)
        surf.set_at((lx + 1, ly - 1), (236, 150, 190))

def _draw_park(surf, SH, trees, road, park, seed):
    r0, c0, bh_c, bw_c = park
    rng = random.Random(zlib.crc32(("park_%d_%d_%d" % (seed, r0, c0)).encode("utf-8")))
    x0, y0 = c0 * CELL, r0 * CELL
    w0, h0 = bw_c * CELL, bh_c * CELL
    n_road = any(_is_road(road, r0 - 1, cc) for cc in range(c0, c0 + bw_c))
    s_road = any(_is_road(road, r0 + bh_c, cc) for cc in range(c0, c0 + bw_c))
    w_road = any(_is_road(road, rr, c0 - 1) for rr in range(r0, r0 + bh_c))
    e_road = any(_is_road(road, rr, c0 + bw_c) for rr in range(r0, r0 + bh_c))
    ml = 4 if w_road else 2
    mt = 4 if n_road else 2
    mr = 4 if e_road else 2
    mb = 4 if s_road else 2
    outer = pygame.Rect(x0 + ml, y0 + mt, w0 - ml - mr, h0 - mt - mb)
    inner = outer.inflate(-6, -6)
    area = bh_c * bw_c

    pygame.draw.rect(surf, (176, 178, 176), outer.inflate(2, 2), border_radius=4)
    pygame.draw.rect(surf, (44, 94, 52), outer, border_radius=3)
    for _ in range((outer.width + outer.height) * 2):
        px = rng.randint(outer.left, outer.right - 1)
        py = rng.randint(outer.top, outer.bottom - 1)
        if inner.collidepoint(px, py):
            continue
        surf.set_at((px, py), (66, 122, 66) if rng.random() < 0.6 else (30, 70, 40))
    pygame.draw.line(surf, (96, 154, 86), (outer.left + 2, outer.top), (outer.right - 3, outer.top))
    pygame.draw.line(surf, (96, 154, 86), (outer.left, outer.top + 2), (outer.left, outer.bottom - 3))
    pygame.draw.line(surf, (24, 58, 34), (outer.left + 2, outer.bottom - 1), (outer.right - 3, outer.bottom - 1))
    pygame.draw.line(surf, (24, 58, 34), (outer.right - 1, outer.top + 2), (outer.right - 1, outer.bottom - 3))

    pygame.draw.rect(surf, (96, 146, 78), inner, border_radius=2)
    i = 0
    for sx in range(inner.left, inner.right, 7):
        if i % 2:
            pygame.draw.rect(surf, (90, 139, 73),
                             (sx, inner.top, min(7, inner.right - sx), inner.height))
        i += 1
    for _ in range(max(2, area * 3)):
        bx = rng.randint(inner.left + 6, inner.right - 6)
        by = rng.randint(inner.top + 6, inner.bottom - 6)
        col = (101, 151, 83) if rng.random() < 0.5 else (86, 134, 69)
        pygame.draw.circle(surf, col, (bx, by), rng.randint(3, 5))
    for _ in range(inner.width * inner.height // 14):
        px = rng.randint(inner.left, inner.right - 1)
        py = rng.randint(inner.top, inner.bottom - 1)
        surf.set_at((px, py), (114, 164, 92) if rng.random() < 0.5 else (78, 124, 64))

    cx, cy = inner.center
    obst = []
    path_h = inner.width >= 40
    path_v = inner.height >= 40
    path_edge = (166, 158, 136)
    path_col = (206, 198, 174)
    if path_h:
        xa = outer.left if w_road else inner.left
        xb = outer.right if e_road else inner.right
        pygame.draw.rect(surf, path_edge, (xa, cy - 4, xb - xa, 8))
        pygame.draw.rect(surf, path_col, (xa, cy - 3, xb - xa, 6))
    if path_v:
        ya = outer.top if n_road else inner.top
        yb = outer.bottom if s_road else inner.bottom
        pygame.draw.rect(surf, path_edge, (cx - 4, ya, 8, yb - ya))
        pygame.draw.rect(surf, path_col, (cx - 3, ya, 6, yb - ya))

    plaza_R = 0
    if area >= 2:
        plaza_R = max(0, min(11, min(inner.width, inner.height) // 2 - 4))
    if plaza_R >= 6:
        pygame.draw.circle(surf, path_edge, (cx, cy), plaza_R + 2)
        pygame.draw.circle(surf, path_col, (cx, cy), plaza_R + 1)
        fountain_p = 0.6 if area >= 4 else 0.4
        if rng.random() < fountain_p:
            _draw_fountain(surf, cx, cy, plaza_R)
        else:
            _draw_flowerbed(surf, cx, cy, plaza_R, rng)
        obst.append((cx, cy, plaza_R + 2))

    if area >= 4 and rng.random() < 0.6:
        qx = rng.choice((-1, 1))
        qy = rng.choice((-1, 1))
        px = cx + qx * (inner.width // 4)
        py = cy + qy * (inner.height // 4)
        _draw_pond(surf, px, py, rng)
        obst.append((px, py, 11))

    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        if rng.random() > 0.5:
            continue
        fx = inner.centerx + sx * (inner.width // 2 - 5)
        fy = inner.centery + sy * (inner.height // 2 - 5)
        base = rng.choice(FLOWER_COLS)
        for _ in range(9):
            px = fx + rng.randint(-3, 3)
            py = fy + rng.randint(-3, 3)
            surf.set_at((px, py), base)
            surf.set_at((px + 1, py), _tint(base, -40))
        obst.append((fx, fy, 5))

    off = max(plaza_R, 6) + 10
    if path_h and off + 6 < inner.width // 2:
        for sx, sy in ((-1, -1), (1, 1)):
            b = pygame.Rect(0, 0, 9, 3)
            b.center = (cx + sx * off, cy + sy * 9)
            _park_bench(surf, SH, b)
            obst.append((b.centerx, b.centery, 6))
    if path_v and off + 6 < inner.height // 2:
        for sx, sy in ((1, -1), (-1, 1)):
            b = pygame.Rect(0, 0, 3, 9)
            b.center = (cx + sx * 9, cy + sy * off)
            _park_bench(surf, SH, b)
            obst.append((b.centerx, b.centery, 6))

    if area == 1:
        trees.append((cx + rng.randint(-2, 2), cy + rng.randint(-2, 2), 8,
                      _variant_from(rng.random())))
    else:
        n_trees = 2 + area * 2 + rng.randint(0, 2)
        placed = []
        for _ in range(n_trees):
            for _try in range(30):
                rr = rng.randint(6, 9)
                px = rng.randint(inner.left + rr, inner.right - rr)
                py = rng.randint(inner.top + rr, inner.bottom - rr)
                ok = True
                if path_h and abs(py - cy) < 4 + rr // 2:
                    ok = False
                if ok and path_v and abs(px - cx) < 4 + rr // 2:
                    ok = False
                if ok:
                    for (ox, oy, orad) in obst:
                        if math.hypot(px - ox, py - oy) < orad + rr * 0.6:
                            ok = False
                            break
                if ok:
                    for (ox, oy, orad) in placed:
                        if math.hypot(px - ox, py - oy) < (rr + orad) * 0.65:
                            ok = False
                            break
                if ok:
                    placed.append((px, py, rr))
                    trees.append((px, py, rr, _variant_from(rng.random())))
                    break
    STATS["park"] = STATS.get("park", 0) + 1

# ---------------- 3. موتور رندر سه‌بعدی پیشرفته ساختمان‌ها (Ultra 3D) ----------------
def _draw_building_shadow(S_BLDG, bx, by, bw, bh, dx, dy):
    # ۱. سایه محکم و عمیق تماسی چسبیده به پی ساختمان (Ambient Contact Occlusion)
    poly_contact = [
        (bx + 1, by + bh),
        (bx + bw, by + 1),
        (bx + bw + 4, by + 1 + 5),
        (bx + bw + 4, by + bh + 5),
        (bx + 1 + 4, by + bh + 5),
    ]
    pygame.draw.polygon(S_BLDG, (0, 0, 0, 105), poly_contact)

    # ۲. سایه کشیده افکنده شده به سمت جنوب شرق (Cast Shadow)
    sx = dx + 8
    sy = dy + 11
    poly_outer = [
        (bx + 2, by + bh),
        (bx + bw, by + 2),
        (bx + bw + sx + 3, by + 2 + sy + 3),
        (bx + bw + sx + 3, by + bh + sy + 3),
        (bx + 2 + sx + 3, by + bh + sy + 3),
    ]
    poly_inner = [
        (bx + 2, by + bh),
        (bx + bw, by + 2),
        (bx + bw + sx - 1, by + 2 + sy - 1),
        (bx + bw + sx - 1, by + bh + sy - 1),
        (bx + 2 + sx - 1, by + bh + sy - 1),
    ]
    pygame.draw.polygon(S_BLDG, (0, 0, 0, 42), poly_outer)
    pygame.draw.polygon(S_BLDG, (0, 0, 0, 72), poly_inner)

def _draw_3d_south_wall(surf, rx, ry, rw, rh, bx, by, bw, bh, style, n_floors, rng):
    wall_s, _, parapet_col, _, win_lit, _ = style
    tl = (rx, ry + rh)
    tr = (rx + rw, ry + rh)
    br = (bx + bw, by + bh)
    bl = (bx + 2, by + bh)
    
    # گرادیان عمقی بدنه دیوار
    pygame.draw.polygon(surf, wall_s, [tl, tr, br, bl])
    
    # ستون‌های عمودی نما (Mullions / Vertical Accent Lines)
    cols = max(2, rw // 7)
    for c_idx in range(cols + 1):
        u = c_idx / float(cols)
        p_top = (int(tl[0] + (tr[0] - tl[0]) * u), tl[1])
        p_bot = (int(bl[0] + (br[0] - bl[0]) * u), bl[1])
        pygame.draw.line(surf, _tint(wall_s, -12), p_top, p_bot, 1)

    # طبقات و پنجره‌های فرورفته (Recessed Inset Windows)
    for fl in range(n_floors):
        t0 = (fl + 0.16) / float(n_floors)
        t1 = (fl + 0.78) / float(n_floors)
        tf = (fl + 1.0) / float(n_floors)
        
        # کتیبه و لبه برجسته افقی بین طبقات (Floor Cornice)
        lx0 = int(tl[0] + (bl[0] - tl[0]) * tf)
        ly0 = int(tl[1] + (bl[1] - tl[1]) * tf)
        lx1 = int(tr[0] + (br[0] - tr[0]) * tf)
        ly1 = int(tr[1] + (br[1] - tr[1]) * tf)
        pygame.draw.line(surf, _tint(wall_s, 22), (lx0, ly0 - 1), (lx1, ly1 - 1), 1)  # خط نور بالای لبه
        pygame.draw.line(surf, _tint(wall_s, -28), (lx0, ly0), (lx1, ly1), 1)          # خط سایه زیر لبه

        wy_top = int(tl[1] + (bl[1] - tl[1]) * t0)
        wy_bot = int(tl[1] + (bl[1] - tl[1]) * t1)
        if wy_bot <= wy_top:
            continue
            
        for k in range(cols):
            u0 = (k + 0.18) / float(cols)
            u1 = (k + 0.82) / float(cols)
            wx0 = int(tl[0] + (tr[0] - tl[0]) * u0)
            wx1 = int(tl[0] + (tr[0] - tl[0]) * u1)
            
            p1 = (wx0, wy_top)
            p2 = (wx1, wy_top)
            p3 = (wx1, wy_bot)
            p4 = (wx0, wy_bot)
            
            lit = rng.random() < 0.28
            wcol = win_lit if lit else (26, 36, 48)
            
            # فرورفتگی قاب پنجره (Sill Depth Shadow)
            pygame.draw.polygon(surf, (14, 18, 24), [p1, p2, p3, p4])
            inner_rect = pygame.Rect(wx0 + 1, wy_top + 1, max(1, wx1 - wx0 - 1), max(1, wy_bot - wy_top - 1))
            pygame.draw.rect(surf, wcol, inner_rect)
            
            # خط انعکاس شیشه روی پنجره‌های خاموش
            if not lit and inner_rect.width >= 2 and inner_rect.height >= 2:
                pygame.draw.line(surf, (82, 108, 136), (inner_rect.left, inner_rect.bottom - 1),
                                 (inner_rect.right - 1, inner_rect.top), 1)

    # حاشیه پایین و بالای دیوار
    pygame.draw.line(surf, (18, 20, 24), bl, br, 1)
    pygame.draw.line(surf, _tint(parapet_col, -30), tl, tr, 1)

def _draw_3d_east_wall(surf, rx, ry, rw, rh, bx, by, bw, bh, style, n_floors, rng):
    _, wall_e, parapet_col, _, win_lit, _ = style
    tl = (rx + rw, ry)
    bl = (rx + rw, ry + rh)
    br = (bx + bw, by + bh)
    tr = (bx + bw, by + 2)
    
    # بدنه دیوار شرق در سایه اصلی
    pygame.draw.polygon(surf, wall_e, [tl, bl, br, tr])
    rows_v = max(2, rh // 8)
    
    for fl in range(n_floors):
        t0 = (fl + 0.18) / float(n_floors)
        t1 = (fl + 0.78) / float(n_floors)
        tf = (fl + 1.0) / float(n_floors)
        
        lx0 = int(tl[0] + (tr[0] - tl[0]) * tf)
        ly0 = int(tl[1] + (tr[1] - tl[1]) * tf)
        lx1 = int(bl[0] + (br[0] - bl[0]) * tf)
        ly1 = int(bl[1] + (br[1] - bl[1]) * tf)
        pygame.draw.line(surf, _tint(wall_e, 16), (lx0, ly0 - 1), (lx1, ly1 - 1), 1)
        pygame.draw.line(surf, _tint(wall_e, -22), (lx0, ly0), (lx1, ly1), 1)
        
        wx_left = int(tl[0] + (tr[0] - tl[0]) * t0)
        wx_right = int(tl[0] + (tr[0] - tl[0]) * t1)
        if wx_right <= wx_left:
            continue
            
        wy0_l = tl[1] + (tr[1] - tl[1]) * t0
        wy1_l = bl[1] + (br[1] - bl[1]) * t0
        wy0_r = tl[1] + (tr[1] - tl[1]) * t1
        wy1_r = bl[1] + (br[1] - bl[1]) * t1
        
        for k in range(rows_v):
            u0 = (k + 0.18) / float(rows_v)
            u1 = (k + 0.78) / float(rows_v)
            p1 = (wx_left, int(wy0_l + (wy1_l - wy0_l) * u0))
            p2 = (wx_right, int(wy0_r + (wy1_r - wy0_r) * u0))
            p3 = (wx_right, int(wy0_r + (wy1_r - wy0_r) * u1))
            p4 = (wx_left, int(wy0_l + (wy1_l - wy0_l) * u1))
            
            lit = rng.random() < 0.18
            wcol = _tint(win_lit, -42) if lit else (18, 24, 34)
            pygame.draw.polygon(surf, (10, 14, 20), [p1, p2, p3, p4])
            pygame.draw.polygon(surf, wcol, [(p1[0] + 1, p1[1]), p2, p3, (p4[0] + 1, p4[1])])
            
    pygame.draw.line(surf, _tint(wall_e, 26), bl, br, 1)
    pygame.draw.line(surf, (14, 16, 20), tr, br, 1)
    pygame.draw.line(surf, _tint(parapet_col, -40), tl, bl, 1)

def _draw_mini_3d_box(surf, x, y, w, h, dx, dy, top_col, s_col, e_col):
    # سایه جعبه
    pygame.draw.polygon(
        surf, (18, 20, 24),
        [(x + 1, y + h), (x + w, y + 1), (x + w + dx + 2, y + h + dy + 2), (x + 1 + dx, y + h + dy + 2)]
    )
    # دیوار جنوب
    tl_s, tr_s = (x, y + h), (x + w, y + h)
    br_s, bl_s = (x + w + dx, y + h + dy), (x + dx, y + h + dy)
    pygame.draw.polygon(surf, s_col, [tl_s, tr_s, br_s, bl_s])
    pygame.draw.line(surf, _tint(s_col, 20), tl_s, tr_s, 1)
    # دیوار شرق
    tl_e, bl_e = (x + w, y), (x + w, y + h)
    br_e, tr_e = (x + w + dx, y + h + dy), (x + w + dx, y + dy)
    pygame.draw.polygon(surf, e_col, [tl_e, bl_e, br_e, tr_e])
    # سقف
    pygame.draw.rect(surf, top_col, (x, y, w, h))
    pygame.draw.rect(surf, _tint(top_col, 32), (x, y, w, h), 1)

def _draw_water_tower(surf, cx, cy, rad=5):
    # ۱. سایه برج آب روی سقف
    pygame.draw.ellipse(surf, (18, 20, 24), (cx + 2, cy + 3, rad * 2, rad * 2 - 2))
    # ۲. پایه‌های فلزی ۴ تایی
    pygame.draw.line(surf, (42, 46, 52), (cx - 3, cy - 2), (cx - 4, cy + 4), 1)
    pygame.draw.line(surf, (42, 46, 52), (cx + 3, cy - 2), (cx + 4, cy + 4), 1)
    pygame.draw.line(surf, (42, 46, 52), (cx - 3, cy + 4), (cx + 3, cy - 2), 1)
    # ۳. تانکر چوبی / فلزی با کلاهک مخروطی
    pygame.draw.circle(surf, (108, 74, 52), (cx, cy - 1), rad)
    pygame.draw.circle(surf, (148, 104, 76), (cx - 1, cy - 2), rad - 1)
    pygame.draw.circle(surf, (196, 154, 118), (cx - 1, cy - 2), max(1, rad - 3))
    pygame.draw.circle(surf, (54, 36, 24), (cx, cy - 1), rad, 1)

def _draw_antenna_mast(surf, GLOW, cx, cy, height=14):
    # سایه دکل مخابراتی
    pygame.draw.line(surf, (18, 20, 24), (cx + 1, cy + 1), (cx + height // 2 + 2, cy + height // 2 + 2), 1)
    # پایه دکل و بدنه
    pygame.draw.circle(surf, (40, 44, 50), (cx, cy), 2)
    pygame.draw.line(surf, (180, 186, 196), (cx, cy), (cx, cy - height), 1)
    pygame.draw.line(surf, (120, 126, 136), (cx - 2, cy - height // 2), (cx + 2, cy - height // 2), 1)
    # چراغ قرمز هشدار هوایی (Blinking Aviation Light)
    surf.set_at((cx, cy - height), (255, 60, 60))
    surf.set_at((cx, cy - height - 1), (255, 200, 200))
    g = _radial_glow(6, (255, 50, 50), 90)
    GLOW.blit(g, (cx - 6, cy - height - 6))

def _draw_solar_panels(surf, x, y, w, h):
    pygame.draw.rect(surf, (22, 26, 32), (x + 1, y + 2, w, h))
    pygame.draw.rect(surf, (34, 58, 92), (x, y, w, h))
    pygame.draw.rect(surf, (140, 150, 166), (x, y, w, h), 1)
    for gx in range(x + 3, x + w - 1, 4):
        pygame.draw.line(surf, (80, 118, 162), (gx, y + 1), (gx, y + h - 2))
    for gy in range(y + 3, y + h - 1, 4):
        pygame.draw.line(surf, (80, 118, 162), (x + 1, gy), (x + w - 2, gy))

def _draw_ac_unit(surf, x, y, w=8, h=8):
    _draw_mini_3d_box(surf, x, y, w, h, 2, 2, (146, 152, 160), (96, 102, 110), (70, 76, 84))
    cx, cy = x + w // 2, y + h // 2
    r = max(2, min(w, h) // 2 - 2)
    pygame.draw.circle(surf, (28, 32, 38), (cx, cy), r)
    pygame.draw.line(surf, (116, 122, 130), (cx - r + 1, cy), (cx + r - 1, cy))
    pygame.draw.line(surf, (116, 122, 130), (cx, cy - r + 1), (cx, cy + r - 1))

def _draw_skylight(surf, x, y, w, h):
    pygame.draw.rect(surf, (24, 28, 34), (x + 1, y + 2, w, h))
    pygame.draw.rect(surf, (108, 116, 126), (x, y, w, h))
    inner = pygame.Rect(x + 2, y + 2, max(2, w - 4), max(2, h - 4))
    pygame.draw.rect(surf, (42, 74, 102), inner)
    pygame.draw.line(surf, (135, 195, 235), (inner.left + 1, inner.bottom - 2), (inner.right - 2, inner.top + 1), 1)
    for gx in range(inner.left + 4, inner.right - 1, 5):
        pygame.draw.line(surf, (86, 94, 106), (gx, inner.top), (gx, inner.bottom - 1))

def _draw_helipad(surf, cx, cy, size):
    pad = pygame.Rect(cx - size // 2, cy - size // 2, size, size)
    pygame.draw.rect(surf, (44, 48, 54), pad, border_radius=4)
    pygame.draw.rect(surf, (98, 104, 112), pad, 1, border_radius=4)
    r = size // 2 - 3
    pygame.draw.circle(surf, (228, 198, 72), (cx, cy), r, 1)
    hs = max(3, r - 4)
    pygame.draw.line(surf, (238, 242, 246), (cx - hs, cy - hs), (cx - hs, cy + hs), 2)
    pygame.draw.line(surf, (238, 242, 246), (cx + hs, cy - hs), (cx + hs, cy + hs), 2)
    pygame.draw.line(surf, (238, 242, 246), (cx - hs, cy), (cx + hs, cy), 2)
    for px, py in ((pad.left + 2, pad.top + 2), (pad.right - 3, pad.top + 2),
                   (pad.left + 2, pad.bottom - 3), (pad.right - 3, pad.bottom - 3)):
        surf.set_at((px, py), (255, 195, 55))

def _draw_rooftop_details(surf, GLOW, rx, ry, rw, rh, bh_cells, bw_cells, style, rng):
    _, _, parapet_col, deck_col, _, neon_col = style
    
    # لبه بام (Parapet Coping) با نورگیری سه‌بعدی
    pygame.draw.rect(surf, parapet_col, (rx, ry, rw, rh))
    pygame.draw.line(surf, _tint(parapet_col, 42), (rx, ry), (rx + rw - 1, ry))
    pygame.draw.line(surf, _tint(parapet_col, 32), (rx, ry), (rx, ry + rh - 1))
    pygame.draw.line(surf, _tint(parapet_col, -42), (rx, ry + rh - 1), (rx + rw - 1, ry + rh - 1))
    pygame.draw.line(surf, _tint(parapet_col, -52), (rx + rw - 1, ry), (rx + rw - 1, ry + rh - 1))
    
    pad = 3 if (rw >= 24 and rh >= 22) else 2
    ix, iy, iw, ih = rx + pad, ry + pad, rw - pad * 2, rh - pad * 2
    if iw <= 4 or ih <= 4:
        return
        
    # کف پشت‌بام با بافت قیری و درز انبساط
    pygame.draw.rect(surf, deck_col, (ix, iy, iw, ih))
    seam_col = _tint(deck_col, -8)
    for sy in range(iy + 6, iy + ih - 2, 8):
        pygame.draw.line(surf, seam_col, (ix + 1, sy), (ix + iw - 2, sy))
    for sx in range(ix + 8, ix + iw - 2, 10):
        pygame.draw.line(surf, seam_col, (sx, iy + 1), (sx, iy + ih - 2))
        
    # سایه عمق درونی لبه‌های شمال و غرب (Parapet AO - فرورفتگی واقعی سقف)
    pygame.draw.rect(surf, _tint(deck_col, -28), (ix, iy, iw, 2))
    pygame.draw.rect(surf, _tint(deck_col, -22), (ix, iy, 2, ih))
    
    area = bh_cells * bw_cells

    # برج‌های بزرگ: نیم‌طبقه پله‌ای (Setback Penthouse Tier) و تجهیزات لوکس
    if area >= 4 and iw >= 36 and ih >= 34:
        roll = rng.random()
        if roll < 0.40:
            # پنت‌هاوس مرکزی پله‌ای (Setback Tower Top)
            tw, th = iw - 16, ih - 14
            tx, ty = ix + 5, iy + 4
            _draw_mini_3d_box(
                surf, tx, ty, tw, th, 4, 5,
                _tint(deck_col, 8), _tint(parapet_col, -36), _tint(parapet_col, -58)
            )
            _draw_antenna_mast(surf, GLOW, tx + tw // 2, ty + th // 2, 15)
            _draw_ac_unit(surf, ix + iw - 11, iy + ih - 12, 7, 7)
            _draw_water_tower(surf, ix + 7, iy + ih - 8, 4)
        elif roll < 0.72:
            # هلی‌پد و اتاق آسانسور
            hsize = min(24, min(iw, ih) - 12)
            _draw_helipad(surf, ix + iw - hsize // 2 - 4, iy + ih - hsize // 2 - 4, hsize)
            _draw_mini_3d_box(
                surf, ix + 4, iy + 4, 14, 11, 3, 4,
                _tint(parapet_col, -6), _tint(parapet_col, -42), _tint(parapet_col, -64)
            )
            _draw_ac_unit(surf, ix + 4, iy + 19, 8, 8)
            _draw_antenna_mast(surf, GLOW, ix + 10, iy + 9, 13)
        else:
            # آرایه پنل‌های خورشیدی و فن‌های بزرگ تهویه
            _draw_solar_panels(surf, ix + 5, iy + 5, iw - 18, min(14, ih // 2))
            _draw_water_tower(surf, ix + iw - 8, iy + 8, 4)
            _draw_ac_unit(surf, ix + 6, iy + ih - 11, 8, 8)
            _draw_ac_unit(surf, ix + 18, iy + ih - 11, 8, 8)
            _draw_skylight(surf, ix + iw - 15, iy + ih - 12, 11, 8)
            
    elif area >= 2 and iw >= 18 and ih >= 16:
        roll = rng.random()
        if roll < 0.45:
            _draw_mini_3d_box(
                surf, ix + 4, iy + 4, min(13, iw - 8), min(10, ih - 8), 2, 3,
                _tint(parapet_col, -6), _tint(parapet_col, -42), _tint(parapet_col, -62)
            )
            _draw_water_tower(surf, ix + iw - 7, iy + ih - 7, 4)
        elif roll < 0.80:
            if iw >= 28:
                _draw_solar_panels(surf, ix + 4, iy + 4, iw - 8, min(10, ih - 8))
            else:
                _draw_skylight(surf, ix + 3, iy + 3, iw - 6, min(10, ih - 6))
            _draw_ac_unit(surf, ix + iw - 10, iy + ih - 10, 6, 6)
        else:
            _draw_antenna_mast(surf, GLOW, ix + iw // 2, iy + ih // 2, 12)
            _draw_ac_unit(surf, ix + 3, iy + 3, 6, 6)
    else:
        if iw >= 14 and ih >= 12:
            if rng.random() < 0.50:
                _draw_water_tower(surf, ix + iw // 2, iy + ih // 2, 3)
            elif rng.random() < 0.80:
                _draw_ac_unit(surf, ix + 3, iy + 3, 7, 7)
            else:
                _draw_skylight(surf, ix + 3, iy + 3, min(11, iw - 6), min(8, ih - 6))
                
    # نوار نورانی نئون لبه‌ی سقف (Neon Edge Trim)
    if neon_col is not None and rng.random() < NEON_ACCENT_CHANCE:
        pygame.draw.line(GLOW, (neon_col[0], neon_col[1], neon_col[2], 110),
                         (rx + 1, ry + rh), (rx + rw - 1, ry + rh), 3)
        pygame.draw.line(surf, neon_col, (rx + 2, ry + rh - 1), (rx + rw - 2, ry + rh - 1), 1)

def _draw_all_buildings(surf, S_BLDG, GLOW, road, buildings, seed):
    geom = []
    for (r0, c0, bh_c, bw_c) in buildings:
        rng = random.Random(zlib.crc32(("bldg_%d_%d_%d" % (seed, r0, c0)).encode()))
        style = ARCH_STYLES[rng.randint(0, len(ARCH_STYLES) - 1)]
        x0, y0 = c0 * CELL, r0 * CELL
        w0, h0 = bw_c * CELL, bh_c * CELL
        n_road = any(_is_road(road, r0 - 1, c) for c in range(c0, c0 + bw_c))
        s_road = any(_is_road(road, r0 + bh_c, c) for c in range(c0, c0 + bw_c))
        w_road = any(_is_road(road, r, c0 - 1) for r in range(r0, r0 + bh_c))
        e_road = any(_is_road(road, r, c0 + bw_c) for r in range(r0, r0 + bh_c))
        ml = 5 if w_road else 2
        mt = 5 if n_road else 2
        mr = 6 if e_road else 2
        mb = 6 if s_road else 2
        bx, by = x0 + ml, y0 + mt
        bw, bh = w0 - ml - mr, h0 - mt - mb
        area = bh_c * bw_c
        if area >= 4:
            dx, dy, n_floors = 10, 13, 4
        elif area >= 2:
            dx, dy, n_floors = 8, 11, 3
        else:
            dx, dy, n_floors = 6, 9, 2
        dx = max(4, min(bw - 12, int(round(dx * BUILDING_3D_SCALE))))
        dy = max(5, min(bh - 12, int(round(dy * BUILDING_3D_SCALE))))
        rx, ry = bx, by
        rw, rh = bw - dx, bh - dy
        _draw_building_shadow(S_BLDG, bx, by, bw, bh, dx, dy)
        geom.append((r0, c0, bh_c, bw_c, bx, by, bw, bh, rx, ry, rw, rh, style, n_floors, rng))
        
    surf.blit(S_BLDG, (0, 0))
    for (r0, c0, bh_c, bw_c, bx, by, bw, bh, rx, ry, rw, rh, style, n_floors, rng) in geom:
        _draw_3d_south_wall(surf, rx, ry, rw, rh, bx, by, bw, bh, style, n_floors, rng)
        _draw_3d_east_wall(surf, rx, ry, rw, rh, bx, by, bw, bh, style, n_floors, rng)
        _draw_rooftop_details(surf, GLOW, rx, ry, rw, rh, bh_c, bw_c, style, rng)

# ---------------- 4. چراغ خیابان و اتمسفر ----------------
def _draw_streetlights(surf, GLOW, road, seed):
    for r in range(ROWS):
        for c in range(COLS):
            if not road[r][c]:
                continue
            if (r + c) % 3 != 0:
                continue
            if _frand(seed, "sl", r, c) > STREETLIGHT_CHANCE:
                continue
            x0, y0 = c * CELL, r * CELL
            walls = [d for d in DIRS if not _is_road(road, r + d[0], c + d[1])]
            if not walls:
                continue
            d = walls[int(_frand(seed, "sld", r, c) * len(walls)) % len(walls)]
            dr, dc = d
            if dr == -1:
                px, py, lx, ly = x0 + 20, y0 + 2, x0 + 20, y0 + 8
            elif dr == 1:
                px, py, lx, ly = x0 + 20, y0 + CELL - 3, x0 + 20, y0 + CELL - 9
            elif dc == -1:
                px, py, lx, ly = x0 + 2, y0 + 20, x0 + 8, y0 + 20
            else:
                px, py, lx, ly = x0 + CELL - 3, y0 + 20, x0 + CELL - 9, y0 + 20
            g = _radial_glow(18, (255, 228, 155), 52)
            GLOW.blit(g, (lx - 18, ly - 18))
            pygame.draw.line(surf, (24, 26, 30), (px + 1, py + 1), (lx + 1, ly + 1), 2)
            pygame.draw.line(surf, (112, 118, 126), (px, py), (lx, ly), 2)
            pygame.draw.circle(surf, (62, 66, 74), (px, py), 2)
            pygame.draw.circle(surf, (255, 244, 204), (lx, ly), 2)

def _apply_gta2_atmosphere(surf):
    w, h = surf.get_size()
    small = pygame.Surface((4, 4), 0, 32)
    for y in range(4):
        for x in range(4):
            t = (x + y) / 6.0
            small.set_at((x, y), (255 - int(22 * t), 254 - int(20 * t), 248 - int(10 * t)))
    try:
        grad = pygame.transform.smoothscale(small, (w, h))
    except Exception:
        grad = pygame.transform.scale(small, (w, h))
    surf.blit(grad, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    vig = pygame.Surface((w, h), pygame.SRCALPHA)
    steps = 24
    for i in range(steps):
        a = int(38 * ((1.0 - i / float(steps)) ** 2))
        if a <= 0:
            continue
        pygame.draw.rect(vig, (0, 0, 0, a), (i, i, w - 2 * i, h - 2 * i), 1)
    surf.blit(vig, (0, 0))

# ---------------- تابع اصلی ----------------
def render_gta2_city(surf, args=(), kwargs=None):
    if not ENABLED:
        return surf
    if kwargs is None:
        kwargs = {}
    if surf.get_size() != (COLS * CELL, ROWS * CELL):
        return surf
    road = _extract_roads(args, kwargs, surf)
    road_count = sum(1 for row in road for v in row if v)
    if road_count == 0 or road_count == ROWS * COLS:
        return surf
    STATS.clear()
    seed = zlib.crc32(
        "".join("".join("1" if v else "0" for v in row) for row in road).encode("utf-8")
    ) & 0xFFFFFFFF
    W, H = surf.get_size()
    M = pygame.Surface((W, H), pygame.SRCALPHA)
    S_BLDG = pygame.Surface((W, H), pygame.SRCALPHA)
    GLOW = pygame.Surface((W, H), pygame.SRCALPHA)
    SH = pygame.Surface((W, H), pygame.SRCALPHA)
    
    _draw_block_sidewalk_base(surf, road)
    for r in range(ROWS):
        for c in range(COLS):
            if road[r][c]:
                _draw_asphalt_cell(surf, road, r, c, seed)
    for r in range(ROWS):
        for c in range(COLS):
            if road[r][c]:
                _draw_road_curbs_and_lines(surf, M, road, r, c, seed)
    surf.blit(M, (0, 0))
    
    buildings = _pack_buildings(road, seed)
    buildings, parks = _choose_parks(buildings, seed)
    trees = []
    for p in parks:
        _draw_park(surf, SH, trees, road, p, seed)
    _draw_all_buildings(surf, S_BLDG, GLOW, road, buildings, seed)
    _collect_street_trees(road, seed, trees)
    _draw_trees(surf, SH, trees)
    _draw_streetlights(surf, GLOW, road, seed)
    surf.blit(GLOW, (0, 0))
    _apply_gta2_atmosphere(surf)
    
    if DEBUG_SAVE_PNG:
        try:
            pygame.image.save(surf, "debug_background.png")
        except Exception:
            pass
    print("[gta2_city] ok: roads=%d buildings=%d parks=%d trees=%d lines=%d" % (
        road_count, len(buildings), len(parks), len(trees),
        STATS.get("solid_line", 0)))
    return surf

def decorate_result(result, args=(), kwargs=None):
    size = (COLS * CELL, ROWS * CELL)
    if isinstance(result, pygame.Surface) and result.get_size() == size:
        render_gta2_city(result, args, kwargs)
        return result
    if isinstance(result, (list, tuple)):
        for item in result:
            if isinstance(item, pygame.Surface) and item.get_size() == size:
                render_gta2_city(item, args, kwargs)
                break
    return result
