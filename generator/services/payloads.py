import re
from urllib.parse import quote

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator

_validate_web_url = URLValidator(schemes=["http", "https"])

_HAS_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


class PayloadError(ValueError):
    def __init__(self, message: str, part: str = "") -> None:
        super().__init__(message)
        self.part = part


def url_payload(url: str) -> str:
    url = url.strip()
    if not _HAS_SCHEME.match(url):
        url = "https://" + url
    if not url.lower().startswith(("http://", "https://")):
        raise PayloadError("Only http:// and https:// web addresses can be encoded as a URL.")
    try:
        _validate_web_url(url)
    except ValidationError:
        raise PayloadError("That doesn't look like a web address. Check for spaces or typos.") from None
    return url


def text_payload(text: str) -> str:
    if not text.strip():
        raise PayloadError("Enter some text to encode.")
    return text


def email_payload(to: str, subject: str = "", body: str = "") -> str:
    params = []
    if subject:
        params.append("subject=" + quote(subject))
    if body:
        params.append("body=" + quote(body))
    query = ("?" + "&".join(params)) if params else ""
    return f"mailto:{to.strip()}{query}"


def normalize_phone(number: str) -> str:
    number = number.strip()
    plus = number.startswith("+")
    digits = "".join(ch for ch in number if ch.isdigit())
    if not 3 <= len(digits) <= 15:
        raise PayloadError("Enter a phone number with 3 to 15 digits, e.g. +92 300 1234567.")
    return ("+" if plus else "") + digits


def phone_payload(number: str) -> str:
    return f"tel:{normalize_phone(number)}"


def sms_payload(number: str, message: str = "") -> str:
    return f"SMSTO:{normalize_phone(number)}:{message}"


WIFI_SECURITY = {"WPA": "WPA/WPA2/WPA3", "WEP": "WEP", "nopass": "Open network (no password)"}


def _wifi_escape(value: str) -> str:
    for ch in ("\\", ";", ",", ":", '"'):
        value = value.replace(ch, "\\" + ch)
    return value


def wifi_payload(ssid: str, security: str, password: str = "", hidden: bool = False) -> str:
    if not ssid:
        raise PayloadError("Enter the network name (SSID).", "ssid")
    if len(ssid.encode("utf-8")) > 32:
        raise PayloadError("A Wi-Fi network name can be at most 32 bytes long.", "ssid")
    if security not in WIFI_SECURITY:
        raise PayloadError("Choose a valid security type.", "security")
    if security == "WPA" and not 8 <= len(password) <= 63:
        raise PayloadError("A WPA password must be 8 to 63 characters.", "password")
    if security == "WEP" and len(password) not in (5, 10, 13, 26):
        raise PayloadError("A WEP key must be 5 or 13 characters, or 10 or 26 hex digits.", "password")
    parts = [f"T:{security}", f"S:{_wifi_escape(ssid)}"]
    if security != "nopass":
        parts.append(f"P:{_wifi_escape(password)}")
    if hidden:
        parts.append("H:true")
    return "WIFI:" + ";".join(parts) + ";;"
