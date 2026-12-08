import re

HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")

MIN_CONTRAST = 4.0


class ColorError(ValueError):
    pass


def parse_hex(value: str) -> tuple[int, int, int]:
    value = (value or "").strip()
    if not HEX_COLOR.match(value):
        raise ColorError(f"'{value}' is not a colour in #RRGGBB form.")
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    def channel(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    la, lb = relative_luminance(a), relative_luminance(b)
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


def check_code_colors(foreground: str, background: str) -> float:
    fg, bg = parse_hex(foreground), parse_hex(background)
    if relative_luminance(fg) >= relative_luminance(bg):
        raise ColorError(
            "The code colour must be darker than the background. "
            "Inverted codes (light on dark) fail on many scanners."
        )
    ratio = contrast_ratio(fg, bg)
    if ratio < MIN_CONTRAST:
        raise ColorError(
            f"Contrast is {ratio:.1f}:1. Use at least {MIN_CONTRAST:.0f}:1 so scanners can "
            "tell the marks from the background."
        )
    return ratio
