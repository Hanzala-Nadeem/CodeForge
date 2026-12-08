from django import forms

from .services import barcodes, colors, logo as logo_service, payloads, qr

QR_TYPES = [
    ("url", "URL"),
    ("text", "Text"),
    ("email", "Email"),
    ("phone", "Phone"),
    ("sms", "SMS"),
    ("wifi", "Wi-Fi"),
]

COLOR = forms.TextInput(attrs={"type": "color"})


class StyleFieldsMixin(forms.Form):
    foreground = forms.CharField(initial="#222326", widget=COLOR, label="Code colour")
    background = forms.CharField(initial="#FFFFFF", widget=COLOR, label="Background")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.setdefault("aria-describedby", f"err-{name}")

    def clean_colors(self, cleaned: dict) -> None:
        fg, bg = cleaned.get("foreground"), cleaned.get("background")
        if fg and bg:
            try:
                colors.check_code_colors(fg, bg)
            except colors.ColorError as exc:
                self.add_error("background", str(exc))


class QRForm(StyleFieldsMixin):
    content_type = forms.ChoiceField(choices=QR_TYPES, initial="url", widget=forms.RadioSelect)

    url = forms.CharField(required=False, max_length=2000, label="Web address",
                          widget=forms.TextInput(attrs={"inputmode": "url", "autocomplete": "url", "spellcheck": "false", "placeholder": "https://example.com"}))
    text = forms.CharField(required=False, max_length=1500, label="Text",
                           widget=forms.Textarea(attrs={"rows": 4}))
    email_to = forms.EmailField(required=False, label="Recipient")
    email_subject = forms.CharField(required=False, max_length=200, label="Subject")
    email_body = forms.CharField(required=False, max_length=800, label="Message",
                                 widget=forms.Textarea(attrs={"rows": 3}))
    phone = forms.CharField(required=False, max_length=32, label="Phone number",
                            widget=forms.TextInput(attrs={"type": "tel", "placeholder": "+92 300 1234567"}))
    sms_number = forms.CharField(required=False, max_length=32, label="Phone number",
                                 widget=forms.TextInput(attrs={"type": "tel"}))
    sms_message = forms.CharField(required=False, max_length=500, label="Message",
                                  widget=forms.Textarea(attrs={"rows": 3}))
    wifi_ssid = forms.CharField(required=False, max_length=64, label="Network name (SSID)")
    wifi_security = forms.ChoiceField(required=False, choices=list(payloads.WIFI_SECURITY.items()),
                                      initial="WPA", label="Security")
    wifi_password = forms.CharField(required=False, max_length=63, label="Password",
                                    widget=forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false"}))
    wifi_hidden = forms.BooleanField(required=False, label="Hidden network")

    error = forms.ChoiceField(choices=list(qr.ERROR_LEVELS.items()), initial="M", label="Error correction")
    size = forms.IntegerField(min_value=qr.MIN_SIZE, max_value=qr.MAX_SIZE, initial=600, label="Target size (px)")
    border = forms.IntegerField(min_value=qr.MIN_BORDER, max_value=qr.MAX_BORDER, initial=4, label="Quiet zone (modules)")
    logo = forms.FileField(required=False, label="Logo (PNG or JPEG, up to 2 MB)",
                           widget=forms.ClearableFileInput(attrs={"accept": "image/png,image/jpeg"}))
    logo_size = forms.IntegerField(min_value=10, max_value=20, initial=18, label="Logo width (% of code)",
                                   widget=forms.NumberInput(attrs={"type": "range", "step": "1"}))

    payload: str = ""
    notes: list[str]

    def clean_logo(self):
        upload = self.cleaned_data.get("logo")
        if not upload:
            return None
        try:
            return logo_service.load_logo(upload.read(logo_service.MAX_LOGO_BYTES + 1))
        except logo_service.LogoError as exc:
            raise forms.ValidationError(str(exc)) from None

    ERROR_FIELDS = {
        "url": {"": "url"},
        "text": {"": "text"},
        "email": {"": "email_to"},
        "phone": {"": "phone"},
        "sms": {"": "sms_number"},
        "wifi": {"": "wifi_ssid", "ssid": "wifi_ssid", "password": "wifi_password", "security": "wifi_security"},
    }

    def clean(self):
        cleaned = super().clean()
        self.notes = []
        self.clean_colors(cleaned)
        kind = cleaned.get("content_type")
        if kind:
            try:
                self.payload = self._build_payload(kind, cleaned)
            except payloads.PayloadError as exc:
                fields = self.ERROR_FIELDS[kind]
                field = fields.get(exc.part, fields[""])
                if field not in self.errors:
                    self.add_error(field, str(exc))
        if cleaned.get("logo") is not None and cleaned.get("error") != "H":
            cleaned["error"] = "H"
            self.notes.append("Error correction was raised to H because a logo covers part of the code.")
        return cleaned

    def _build_payload(self, kind: str, c: dict) -> str:
        match kind:
            case "url":
                if not c.get("url"):
                    raise payloads.PayloadError("Enter a web address.")
                url = payloads.url_payload(c["url"])
                if url != c["url"].strip():
                    self.notes.append("Added https:// so phones open it as a web address.")
                return url
            case "text":
                return payloads.text_payload(c.get("text", ""))
            case "email":
                if not c.get("email_to"):
                    raise payloads.PayloadError("Enter the recipient's email address.")
                return payloads.email_payload(c["email_to"], c.get("email_subject", ""), c.get("email_body", ""))
            case "phone":
                return payloads.phone_payload(c.get("phone", ""))
            case "sms":
                return payloads.sms_payload(c.get("sms_number", ""), c.get("sms_message", ""))
            case "wifi":
                return payloads.wifi_payload(c.get("wifi_ssid", ""), c.get("wifi_security") or "WPA",
                                             c.get("wifi_password", ""), c.get("wifi_hidden", False))
        raise payloads.PayloadError("Choose what to encode.")

    def style(self) -> qr.QRStyle:
        c = self.cleaned_data
        return qr.QRStyle(
            foreground=c["foreground"], background=c["background"], target_size=c["size"],
            error=c["error"], border=c["border"], logo=c.get("logo"),
            logo_ratio=c["logo_size"] / 100,
        )


class BarcodeForm(StyleFieldsMixin):
    symbology = forms.ChoiceField(choices=[(s.key, s.label) for s in barcodes.SYMBOLOGIES.values()],
                                  initial="ean13", label="Format", widget=forms.RadioSelect)
    data = forms.CharField(max_length=100, label="Data to encode",
                           widget=forms.TextInput(attrs={"autocomplete": "off", "spellcheck": "false"}))
    module_width = forms.FloatField(min_value=0.2, max_value=0.6, initial=0.33, label="Bar width (mm)",
                                    widget=forms.NumberInput(attrs={"step": "0.01"}))
    bar_height = forms.FloatField(min_value=5, max_value=40, initial=18, label="Bar height (mm)",
                                  widget=forms.NumberInput(attrs={"step": "0.5"}))
    quiet_zone = forms.FloatField(min_value=2, max_value=15, initial=6.5, label="Quiet zone (mm)",
                                  widget=forms.NumberInput(attrs={"step": "0.5"}))
    show_text = forms.BooleanField(required=False, initial=True, label="Show human-readable text")
    font_size = forms.IntegerField(min_value=6, max_value=18, initial=10, label="Text size (pt)")
    code39_checksum = forms.BooleanField(required=False, label="Add Code 39 check character")

    value: str = ""
    notes: list[str]

    def clean(self):
        cleaned = super().clean()
        self.notes = []
        self.clean_colors(cleaned)
        if cleaned.get("symbology") and "data" in cleaned:
            try:
                normalized = barcodes.validate(cleaned["symbology"], cleaned["data"])
                self.value = normalized.value
                self.notes = list(normalized.notes)
            except barcodes.BarcodeError as exc:
                self.add_error("data", str(exc))
        return cleaned

    def style(self) -> barcodes.BarcodeStyle:
        c = self.cleaned_data
        return barcodes.BarcodeStyle(
            foreground=c["foreground"], background=c["background"], module_width=c["module_width"],
            bar_height=c["bar_height"], quiet_zone=c["quiet_zone"], show_text=c["show_text"],
            font_size=c["font_size"], code39_checksum=c["code39_checksum"],
        )
