from dataclasses import dataclass, field
from io import BytesIO

import barcode
from barcode.writer import ImageWriter, SVGWriter
from PIL import Image

PRINT_DPI = 300


class BarcodeError(ValueError):
    pass


@dataclass(frozen=True)
class Normalized:
    value: str
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Symbology:
    key: str
    label: str
    library_name: str
    summary: str
    example: str
    retail: bool


SYMBOLOGIES: dict[str, Symbology] = {
    s.key: s
    for s in [
        Symbology("ean13", "EAN-13", "ean13", "13 digits. Retail products worldwide.", "590123412345", True),
        Symbology("ean8", "EAN-8", "ean8", "8 digits. Small retail packages.", "9638507", True),
        Symbology("upca", "UPC-A", "upca", "12 digits. Retail products in North America.", "03600029145", True),
        Symbology("code128", "Code 128", "code128", "Letters, digits and symbols. Shipping and logistics.", "CF-2026-0042", False),
        Symbology("code39", "Code 39", "code39", "Upper-case letters, digits and - . $ / + % space. Industry and ID badges.", "PART-7731", False),
        Symbology("itf", "ITF", "itf", "Even number of digits. Cartons and outer packaging.", "12345670", False),
    ]
}


def gs1_check_digit(body: str) -> str:
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
    return str((10 - total % 10) % 10)


def _digits_only(raw: str) -> str:
    value = raw.strip().replace(" ", "")
    if not value:
        raise BarcodeError("Enter the digits to encode.")
    if not value.isdigit():
        raise BarcodeError("This format accepts digits only (0-9).")
    return value


def _validate_gs1(raw: str, length: int, label: str) -> Normalized:
    value = _digits_only(raw)
    if len(value) == length - 1:
        check = gs1_check_digit(value)
        return Normalized(value + check, [f"Check digit {check} was calculated and added."])
    if len(value) == length:
        expected = gs1_check_digit(value[:-1])
        if value[-1] != expected:
            raise BarcodeError(
                f"The check digit is wrong: the last digit should be {expected}, not {value[-1]}. "
                f"Check for a typo, or enter only the first {length - 1} digits."
            )
        return Normalized(value)
    raise BarcodeError(f"{label} needs {length - 1} digits (check digit added for you) or all {length}.")


def _validate_itf(raw: str) -> Normalized:
    value = _digits_only(raw)
    if len(value) % 2:
        raise BarcodeError(
            f"ITF encodes digits in pairs, so the length must be even. Try a leading zero: 0{value}."
        )
    if not 6 <= len(value) <= 80:
        raise BarcodeError("ITF needs 6 to 80 digits; very short ITF codes are easily misread.")
    return Normalized(value)


def _validate_code128(raw: str) -> Normalized:
    value = raw.strip()
    if not value:
        raise BarcodeError("Enter the text to encode.")
    if len(value) > 80:
        raise BarcodeError("Code 128 is limited to 80 characters here; longer codes become too wide to scan.")
    bad = sorted({ch for ch in value if not 32 <= ord(ch) <= 126})
    if bad:
        raise BarcodeError("Code 128 supports standard ASCII characters only. Not allowed: " + " ".join(bad))
    return Normalized(value)


CODE39_ALLOWED = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-. $/+%")


def _validate_code39(raw: str) -> Normalized:
    value = raw.strip()
    notes = []
    if not value:
        raise BarcodeError("Enter the text to encode.")
    if value != value.upper():
        value = value.upper()
        notes.append("Code 39 has no lower-case letters, so the text was converted to upper case.")
    bad = sorted({ch for ch in value if ch not in CODE39_ALLOWED})
    if bad:
        raise BarcodeError("Code 39 cannot encode: " + " ".join(bad))
    if len(value) > 43:
        raise BarcodeError("Code 39 is limited to 43 characters.")
    return Normalized(value, notes)


def validate(symbology: str, raw: str) -> Normalized:
    match symbology:
        case "ean13":
            return _validate_gs1(raw, 13, "EAN-13")
        case "ean8":
            return _validate_gs1(raw, 8, "EAN-8")
        case "upca":
            return _validate_gs1(raw, 12, "UPC-A")
        case "itf":
            return _validate_itf(raw)
        case "code128":
            return _validate_code128(raw)
        case "code39":
            return _validate_code39(raw)
    raise BarcodeError("Unsupported barcode format.")


@dataclass(frozen=True)
class BarcodeStyle:
    foreground: str = "#222326"
    background: str = "#FFFFFF"
    module_width: float = 0.33
    bar_height: float = 18.0
    quiet_zone: float = 6.5
    show_text: bool = True
    font_size: int = 10
    code39_checksum: bool = False


class BarcodeRenderer:
    def __init__(self, symbology: str, value: str, style: BarcodeStyle):
        if symbology not in SYMBOLOGIES:
            raise BarcodeError("Unsupported barcode format.")
        self.symbology = SYMBOLOGIES[symbology]
        self.value = value
        self.style = style

    def _build(self, writer):
        cls = barcode.get_barcode_class(self.symbology.library_name)
        if self.symbology.key == "code39":
            return cls(self.value, writer=writer, add_checksum=self.style.code39_checksum)
        return cls(self.value, writer=writer)

    @property
    def encoded(self) -> str:
        return self._build(None).get_fullcode()

    def _options(self) -> dict:
        s = self.style
        return {
            "module_width": s.module_width,
            "module_height": s.bar_height,
            "quiet_zone": s.quiet_zone,
            "font_size": s.font_size,
            "text_distance": max(2.0, s.font_size * 0.4),
            "foreground": s.foreground,
            "background": s.background,
            "write_text": s.show_text,
        }

    def image(self) -> Image.Image:
        code = self._build(ImageWriter(format="PNG", dpi=PRINT_DPI))
        return code.render(self._options()).convert("RGB")

    def png(self) -> bytes:
        out = BytesIO()
        self.image().save(out, format="PNG", dpi=(PRINT_DPI, PRINT_DPI), optimize=True)
        return out.getvalue()

    def pdf(self) -> bytes:
        out = BytesIO()
        self.image().save(out, format="PDF", resolution=PRINT_DPI)
        return out.getvalue()

    def svg(self) -> bytes:
        out = BytesIO()
        self._build(SVGWriter()).write(out, options=self._options())
        return out.getvalue()
