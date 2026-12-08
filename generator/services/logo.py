from io import BytesIO

from PIL import Image, UnidentifiedImageError

MAX_LOGO_BYTES = 2 * 1024 * 1024
MAX_LOGO_SIDE = 2000
ALLOWED_FORMATS = {"PNG", "JPEG"}


class LogoError(ValueError):
    pass


def load_logo(data: bytes) -> Image.Image:
    if len(data) > MAX_LOGO_BYTES:
        raise LogoError("The logo must be 2 MB or smaller.")
    try:
        probe = Image.open(BytesIO(data))
        fmt = probe.format
        width, height = probe.size
        probe.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError):
        raise LogoError("The logo is not a readable PNG or JPEG image.") from None

    if fmt not in ALLOWED_FORMATS:
        raise LogoError("Upload the logo as a PNG or JPEG file.")
    if width > MAX_LOGO_SIDE or height > MAX_LOGO_SIDE:
        raise LogoError(f"The logo can be at most {MAX_LOGO_SIDE}×{MAX_LOGO_SIDE} pixels.")
    if width < 16 or height < 16:
        raise LogoError("The logo is too small. Use at least 16×16 pixels.")

    image = Image.open(BytesIO(data))
    image.load()
    return image.convert("RGBA")
