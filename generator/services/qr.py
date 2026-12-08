import base64
from dataclasses import dataclass
from io import BytesIO

import segno
from PIL import Image

ERROR_LEVELS = {
    "L": "Low: ~7% of the code can be damaged",
    "M": "Medium: ~15%",
    "Q": "Quartile: ~25%",
    "H": "High: ~30%, required with a logo",
}

MIN_SIZE, MAX_SIZE = 128, 2048
MIN_BORDER, MAX_BORDER = 2, 10
MAX_LOGO_RATIO = 0.20
MIN_LOGO_RATIO = 0.10
PRINT_DPI = 300
MIN_MODULE_PX = 6
DENSE_VERSION = 10
PRINT_MM_PER_MODULE = 0.5


class QRError(ValueError):
    pass


@dataclass(frozen=True)
class QRStyle:
    foreground: str = "#222326"
    background: str = "#FFFFFF"
    target_size: int = 600
    error: str = "M"
    border: int = 4
    logo: Image.Image | None = None
    logo_ratio: float = 0.18


@dataclass(frozen=True)
class QRInfo:
    version: str
    modules: int
    scale: int
    pixel_size: int
    error: str


@dataclass(frozen=True)
class _Box:
    x: int
    y: int
    w: int
    h: int


class QRRenderer:
    def __init__(self, payload: str, style: QRStyle):
        if style.error not in ERROR_LEVELS:
            raise QRError("Unknown error-correction level.")
        if style.logo is not None and style.error != "H":
            raise QRError("A logo requires error correction level H.")
        if not MIN_LOGO_RATIO <= style.logo_ratio <= MAX_LOGO_RATIO:
            raise QRError("Logo size is outside the safe range.")
        try:
            self.qr = segno.make(payload, error=style.error, micro=False,
                                 boost_error=False, encoding="utf-8")
        except segno.DataOverflowError:
            raise QRError(
                "Too much data for one QR code at this error-correction level. "
                "Shorten the content or choose a lower level."
            ) from None
        self.payload = payload
        self.style = style
        full_modules = self.qr.symbol_size(scale=1, border=style.border)[0]
        self.scale = max(MIN_MODULE_PX, style.target_size // full_modules)

    @property
    def info(self) -> QRInfo:
        modules = self.qr.symbol_size(scale=1, border=0)[0]
        pixel = self.qr.symbol_size(scale=self.scale, border=self.style.border)[0]
        return QRInfo(
            version=str(self.qr.version),
            modules=modules,
            scale=self.scale,
            pixel_size=pixel,
            error=self.qr.error.upper(),
        )

    @property
    def is_dense(self) -> bool:
        return self.qr.version >= DENSE_VERSION

    @property
    def min_print_mm(self) -> int:
        full_modules = self.qr.symbol_size(scale=1, border=self.style.border)[0]
        return round(full_modules * PRINT_MM_PER_MODULE)

    def _logo_layout(self) -> tuple[_Box, _Box, Image.Image]:
        info = self.info
        symbol_px = info.modules * self.scale
        max_side = max(1, int(symbol_px * self.style.logo_ratio))
        logo = self.style.logo.copy()
        logo.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        pad = self.scale
        plate_w, plate_h = logo.width + 2 * pad, logo.height + 2 * pad
        cx = cy = info.pixel_size // 2
        plate = _Box(cx - plate_w // 2, cy - plate_h // 2, plate_w, plate_h)
        logo_box = _Box(plate.x + pad, plate.y + pad, logo.width, logo.height)
        return plate, logo_box, logo

    def image(self) -> Image.Image:
        buf = BytesIO()
        self.qr.save(
            buf, kind="png", scale=self.scale, border=self.style.border,
            dark=self.style.foreground, light=self.style.background,
        )
        img = Image.open(BytesIO(buf.getvalue())).convert("RGB")
        if self.style.logo is not None:
            plate, box, logo = self._logo_layout()
            img.paste(self.style.background, (plate.x, plate.y, plate.x + plate.w, plate.y + plate.h))
            img.paste(logo, (box.x, box.y), mask=logo)
        return img

    def png(self) -> bytes:
        out = BytesIO()
        self.image().save(out, format="PNG", dpi=(PRINT_DPI, PRINT_DPI), optimize=True)
        return out.getvalue()

    def pdf(self) -> bytes:
        out = BytesIO()
        self.image().save(out, format="PDF", resolution=PRINT_DPI)
        return out.getvalue()

    def svg(self) -> bytes:
        buf = BytesIO()
        self.qr.save(
            buf, kind="svg", scale=self.scale, border=self.style.border,
            dark=self.style.foreground, light=self.style.background,
            xmldecl=True, svgclass=None, lineclass=None,
        )
        svg = buf.getvalue().decode("utf-8")
        if self.style.logo is not None:
            plate, box, logo = self._logo_layout()
            png = BytesIO()
            logo.save(png, format="PNG")
            data = base64.b64encode(png.getvalue()).decode("ascii")
            overlay = (
                f'<rect x="{plate.x}" y="{plate.y}" width="{plate.w}" height="{plate.h}" '
                f'fill="{self.style.background}"/>'
                f'<image x="{box.x}" y="{box.y}" width="{box.w}" height="{box.h}" '
                f'href="data:image/png;base64,{data}"/>'
            )
            end = svg.rfind("</svg>")
            svg = svg[:end] + overlay + svg[end:]
        return svg.encode("utf-8")
