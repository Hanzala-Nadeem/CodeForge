import base64
import re
from dataclasses import dataclass, field
from io import BytesIO
from typing import Callable

from .forms import BarcodeForm, QRForm
from .services import barcodes, decode_check, qr

FORMATS = {
    "png": "image/png",
    "svg": "image/svg+xml",
    "pdf": "application/pdf",
}


@dataclass
class Generated:
    renderer: qr.QRRenderer | barcodes.BarcodeRenderer
    preview_png: bytes
    check: decode_check.CheckResult
    facts: list[tuple[str, str]]
    notes: list[str] = field(default_factory=list)
    filename_stem: str = "codeforge"
    retail_notice: bool = False

    @property
    def preview_data_uri(self) -> str:
        return "data:image/png;base64," + base64.b64encode(self.preview_png).decode("ascii")

    def file(self, fmt: str) -> tuple[bytes, str, str]:
        if fmt == "png":
            data = self.preview_png
        elif fmt == "svg":
            data = self.renderer.svg()
        elif fmt == "pdf":
            data = self.renderer.pdf()
        else:
            raise ValueError(f"Unknown format {fmt!r}")
        return data, FORMATS[fmt], f"{self.filename_stem}.{fmt}"


def _safe_stem(*parts: str) -> str:
    text = "-".join(p for p in parts if p)
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return ("codeforge-" + text)[:60].rstrip("-")


def _png(image) -> bytes:
    out = BytesIO()
    image.save(out, format="PNG", dpi=(qr.PRINT_DPI, qr.PRINT_DPI), optimize=True)
    return out.getvalue()


def build_qr(form: QRForm) -> Generated:
    renderer = qr.QRRenderer(form.payload, form.style())
    image = renderer.image()
    info = renderer.info
    facts = [
        ("Version", info.version),
        ("Modules", f"{info.modules} × {info.modules}"),
        ("Error correction", info.error),
        ("Module size", f"{info.scale} px"),
        ("Output", f"{info.pixel_size} × {info.pixel_size} px"),
        ("Print at 300 dpi", f"{info.pixel_size / qr.PRINT_DPI * 25.4:.0f} mm"),
    ]
    notes = list(form.notes)
    target = form.cleaned_data["size"]
    if info.pixel_size > target:
        notes.append(
            f"Output raised to {info.pixel_size} px so each module is at least {qr.MIN_MODULE_PX} px. "
            "Smaller modules blur on screens and in print."
        )
    elif target - info.pixel_size > target * 0.03:
        notes.append(
            f"Output is {info.pixel_size} px, the closest size to {target} px "
            "that keeps every module a whole number of pixels."
        )
    if renderer.is_dense:
        notes.append(
            f"Dense code ({info.modules} × {info.modules} modules). Print it at least "
            f"{renderer.min_print_mm} mm wide, or use 'View full size' to scan it from a screen. "
            "Shorter content or error correction L makes it simpler."
        )
    return Generated(
        renderer=renderer,
        preview_png=_png(image),
        check=decode_check.check_qr(image, form.payload),
        facts=facts,
        notes=notes,
        filename_stem=_safe_stem("qr", form.cleaned_data["content_type"]),
    )


def build_barcode(form: BarcodeForm) -> Generated:
    key = form.cleaned_data["symbology"]
    renderer = barcodes.BarcodeRenderer(key, form.value, form.style())
    image = renderer.image()
    encoded = renderer.encoded
    sym = barcodes.SYMBOLOGIES[key]
    width_mm = image.width / barcodes.PRINT_DPI * 25.4
    height_mm = image.height / barcodes.PRINT_DPI * 25.4
    facts = [
        ("Format", sym.label),
        ("Encoded", encoded),
        ("Characters", str(len(encoded))),
        ("Output", f"{image.width} × {image.height} px"),
        ("Print at 300 dpi", f"{width_mm:.0f} × {height_mm:.0f} mm"),
    ]
    notes = list(form.notes)
    if key == "code39" and encoded != form.value:
        notes.append(f"Check character '{encoded[-1]}' was added.")
    return Generated(
        renderer=renderer,
        preview_png=_png(image),
        check=decode_check.check_barcode(image, key, encoded),
        facts=facts,
        notes=notes,
        filename_stem=_safe_stem(key, encoded),
        retail_notice=sym.retail,
    )


Builder = Callable[[QRForm | BarcodeForm], Generated]


def generate(form: QRForm | BarcodeForm, builder: Builder) -> Generated | None:
    try:
        return builder(form)
    except (qr.QRError, barcodes.BarcodeError) as exc:
        form.add_error(None, str(exc))
        return None
