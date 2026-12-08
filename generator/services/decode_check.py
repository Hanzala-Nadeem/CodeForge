from dataclasses import dataclass

from PIL import Image

try:
    import zxingcpp

    AVAILABLE = True
except ImportError:
    AVAILABLE = False


@dataclass(frozen=True)
class CheckResult:
    status: str
    message: str


UNAVAILABLE = CheckResult("unavailable", "Decode check unavailable on this server (zxing-cpp not installed).")


def _read(image: Image.Image, formats) -> list[str]:
    results = zxingcpp.read_barcodes(image.convert("L"), formats=formats, try_invert=False)
    return [r.text for r in results]


def check_qr(image: Image.Image, expected: str) -> CheckResult:
    if not AVAILABLE:
        return UNAVAILABLE
    found = _read(image, zxingcpp.BarcodeFormat.QRCode)
    if expected in found:
        return CheckResult("passed", "Read back by a scanner library and matched exactly.")
    if found:
        return CheckResult("failed", "A scanner library read this code but got different data back.")
    return CheckResult("failed", "A scanner library could not read this code. Try more contrast, a larger border or a smaller logo.")


def _formats(symbology: str):
    f = zxingcpp.BarcodeFormat
    return {
        "ean13": f.EAN13,
        "ean8": f.EAN8,
        "upca": (f.UPCA, f.EAN13),
        "code128": f.Code128,
        "code39": f.Code39,
        "itf": f.ITF,
    }[symbology]


def check_barcode(image: Image.Image, symbology: str, expected: str) -> CheckResult:
    if not AVAILABLE:
        return UNAVAILABLE
    accepted = {expected}
    if symbology == "upca":
        accepted.add("0" + expected)
    found = _read(image, _formats(symbology))
    if any(value in accepted for value in found):
        return CheckResult("passed", "Read back by a scanner library and matched exactly.")
    if found:
        return CheckResult("failed", "A scanner library read this barcode but got different data back.")
    return CheckResult("failed", "A scanner library could not read this barcode. Try wider bars, more height or more contrast.")
