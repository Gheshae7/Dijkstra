"""
car_graphics.py  -  ساخت تصویر ماشین و جلوه‌هایش: بدنه، سایه، نور چراغ، دود، چراغ ترمز و مربع‌های جستجو.
"""
import pygame
from settings import CAR_H, CAR_SCALE, CAR_W, CELL_SIZE
from utils import shade


def make_car_surface(color):
    """تصویر ماشین را از نمای بالا و رو به راست می‌سازد."""
    S = CAR_SCALE
    big = pygame.Surface((CAR_W * S, CAR_H * S), pygame.SRCALPHA)

    def box(col, x, y, w, h, radius):
        """یک مستطیل گرد با مختصات مقیاس اصلی ماشین می‌کشد."""
        pygame.draw.rect(
            big,
            col,
            (int(x * S), int(y * S), int(w * S), int(h * S)),
            border_radius=max(0, int(radius * S))
        )

    dark = shade(color, 0.5)

    # چرخ‌ها
    tire = (16, 16, 18)
    for wx in (5, 23):
        box(tire, wx, 0, 9, 5, 2)
        box(tire, wx, 17, 9, 5, 2)
        box((52, 52, 58), wx + 1, 0.5, 7, 0.9, 0.4)
        box((52, 52, 58), wx + 1, 20.6, 7, 0.9, 0.4)
        box((85, 85, 92), wx + 3, 0.7, 3, 1.2, 0.5)
        box((85, 85, 92), wx + 3, 20.1, 3, 1.2, 0.5)

    # آینه‌های بغل
    box(dark, 21.5, 1.4, 3.6, 2.4, 1)
    box(dark, 21.5, 18.2, 3.6, 2.4, 1)
    box(shade(color, 0.9), 21.9, 1.6, 2.6, 1.2, 0.6)
    box(shade(color, 0.9), 21.9, 19.2, 2.6, 1.2, 0.6)

    # بدنه: لبه‌ی تیره و بعد لایه‌های روشن‌تر به سمت وسط (گرادیانت)
    box(shade(color, 0.36), 0.3, 2.6, 35.4, 16.8, 7.8)
    layers = 10
    for i in range(layers):
        t = i / (layers - 1)
        inset = 0.8 + i * 0.35
        box(
            shade(color, 0.7 + 0.45 * t),
            0.5 + inset,
            2.8 + inset,
            35 - 2 * inset,
            16.4 - 2 * inset,
            max(1.5, 7.5 - inset)
        )

    # سایه‌روشن بدنه
    box(shade(color, 1.28), 4, 4.4, 27, 2.6, 1.3)
    box(shade(color, 0.78), 4, 15, 27, 2.2, 1.1)
    box(shade(color, 1.5), 6, 4.7, 12, 0.9, 0.45)   # برق بدنه

    # صندوق عقب و کاپوت
    box(shade(color, 1.06), 2.2, 5, 4.5, 12, 2.2)
    box(shade(color, 1.12), 28, 5, 6, 12, 2.5)
    pygame.draw.line(
        big,
        shade(color, 0.7),
        (int(29 * S), int(11 * S)),
        (int(33.5 * S), int(11 * S)),
        max(1, int(0.5 * S))
    )

    # کابین و شیشه‌ها
    box((28, 38, 52), 9.5, 5.2, 19, 11.6, 4)
    box((150, 200, 232), 21, 5.9, 6.2, 10.2, 2.4)
    box((210, 236, 250), 22.2, 6.6, 1.2, 8.8, 0.6)
    box((85, 120, 155), 10.2, 6.1, 4.2, 9.8, 2)

    # سقف ماشین با گرادیانت
    for i in range(4):
        box(
            shade(color, 1.0 + 0.1 * i),
            14.8 + 0.3 * i,
            6 + 0.3 * i,
            6.8 - 0.6 * i,
            10 - 0.6 * i,
            2.2 - 0.3 * i
        )
    box(shade(color, 1.4), 15.6, 6.8, 5.2, 2.2, 1.1)

    # دستگیره‌ی درها
    box((222, 222, 228), 17.6, 4.2, 1.8, 0.6, 0.3)
    box((222, 222, 228), 17.6, 17.2, 1.8, 0.6, 0.3)

    # بازتاب نور روی شیشه‌ی جلو
    pygame.draw.line(
        big,
        (232, 247, 255),
        (int(22.4 * S), int(14.8 * S)),
        (int(25.4 * S), int(7.4 * S)),
        max(1, int(0.6 * S))
    )

    # جلوپنجره و چراغ‌ها
    box((25, 25, 28), 34, 9.6, 1.6, 2.8, 0.6)
    box((255, 248, 180), 33.6, 4.8, 2.2, 3.8, 1)
    box((255, 248, 180), 33.6, 13.4, 2.2, 3.8, 1)
    box((255, 255, 235), 34.1, 5.4, 1.0, 1.8, 0.5)
    box((255, 255, 235), 34.1, 14.0, 1.0, 1.8, 0.5)
    box((235, 45, 45), 0.3, 4.8, 2, 3.8, 1)
    box((235, 45, 45), 0.3, 13.4, 2, 3.8, 1)
    box((255, 120, 110), 0.6, 5.3, 0.9, 1.8, 0.4)
    box((255, 120, 110), 0.6, 13.9, 0.9, 1.8, 0.4)

    return pygame.transform.smoothscale(big, (CAR_W, CAR_H))


def make_shadow_surface():
    """سایه‌ی نرم زیر ماشین را می‌سازد."""
    S = CAR_SCALE
    big = pygame.Surface((CAR_W * S, CAR_H * S), pygame.SRCALPHA)
    layers = ((0, 14), (0.8, 22), (1.6, 32), (2.4, 44), (3.2, 58))
    for inset, alpha in layers:
        rect = (
            int(inset * S),
            int((2 + inset * 0.6) * S),
            int((CAR_W - 2 * inset) * S),
            int((CAR_H - 4 - inset * 1.2) * S)
        )
        pygame.draw.rect(
            big,
            (0, 0, 0, alpha),
            rect,
            border_radius=int(8 * S)
        )
    return pygame.transform.smoothscale(big, (CAR_W, CAR_H))


def make_light_surface():
    """نور چراغ جلوی ماشین را می‌سازد (مخروط نرم که به تدریج محو می‌شود)."""
    w, h = 40, 34
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    mid = h / 2
    for x in range(w):
        half = 3 + (h / 2 - 3) * x / w
        fade = (1 - x / w) ** 1.4
        for y in range(h):
            d = abs(y + 0.5 - mid)
            if d <= half:
                edge = 1 - (d / half) ** 2
                alpha = int(78 * fade * (0.35 + 0.65 * edge))
                if alpha > 0:
                    surf.set_at((x, y), (255, 245, 190, alpha))
    return surf


def make_smoke_frames(count=8):
    """تصاویر مختلف دود اگزوز را می‌سازد (بزرگ‌شونده و محو‌شونده با مرکز پررنگ‌تر)."""
    frames = []
    size = 20
    center = size // 2
    for i in range(count):
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        radius = int(3 + i * 0.85)
        total = 135 * (1 - i / count)
        for r in range(radius, 0, -1):
            alpha = int(total * (1 - 0.7 * r / radius))
            pygame.draw.circle(
                surf,
                (214, 214, 220, max(0, alpha)),
                (center, center),
                r
            )
        frames.append(surf)
    return frames


def make_brake_surface():
    """درخشش قرمز چراغ ترمز را می‌سازد."""
    size = 18
    c = size // 2
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    for r in range(8, 0, -1):
        alpha = int(30 + 200 * (1 - r / 8) ** 1.2)
        col = (255, 40 + int(100 * (1 - r / 8)), 40 + int(90 * (1 - r / 8)), alpha)
        pygame.draw.circle(surf, col, (c, c), r)
    return surf


def make_overlay_surface(color, alpha):
    """مربع نیمه‌شفاف برای نمایش خانه‌های بررسی‌شده می‌سازد."""
    overlay = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
    pygame.draw.rect(
        overlay,
        (color[0], color[1], color[2], alpha),
        (2, 2, CELL_SIZE - 4, CELL_SIZE - 4),
        border_radius=8
    )
    # لبه‌ی روشن‌تر دور مربع
    rim = shade(color, 1.35)
    pygame.draw.rect(
        overlay,
        (rim[0], rim[1], rim[2], min(255, alpha + 50)),
        (2, 2, CELL_SIZE - 4, CELL_SIZE - 4),
        2,
        border_radius=8
    )
    # برق نازک بالای مربع
    pygame.draw.line(
        overlay,
        (255, 255, 255, max(10, alpha // 3)),
        (9, 5),
        (CELL_SIZE - 10, 5),
        1
    )
    return overlay


def make_glow_surface(color):
    """هاله‌ی نیمه‌شفاف زیر مقصد را می‌سازد (گرادیانت شعاعی)."""
    glow = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
    c = CELL_SIZE // 2
    outer = c - 2
    for r in range(outer, 0, -1):
        alpha = int(18 + 78 * (1 - r / outer) ** 1.3)
        pygame.draw.circle(
            glow,
            (color[0], color[1], color[2], alpha),
            (c, c),
            r
        )
    return glow
