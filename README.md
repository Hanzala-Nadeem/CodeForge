# CodeForge

A web app for making QR codes and barcodes. You type what you want to encode, see a live preview, and download the result as PNG, SVG or PDF. Before a code is offered for download, the app reads it back with a scanner library to make sure it decodes to exactly what you entered.

Built with Django, Segno, python-barcode, Pillow and ZXing-C++. There is no database and nothing is stored. Each code is generated in memory and sent straight back to the browser.

## Contents

1. [How to use the application](#1-how-to-use-the-application)
2. [Running it on your own machine](#2-running-it-on-your-own-machine)
3. [Architecture](#3-architecture)

---

## 1. How to use the application

The app has two pages: **QR code** and **Barcode**. Switch between them with the tabs at the top.

### Making a QR code

1. Open the **QR code** page.
2. Under **Content**, choose what the code should hold:

   | Type   | What you fill in                          | What the phone does when scanned       |
   |--------|-------------------------------------------|----------------------------------------|
   | URL    | A web address                             | Opens the page in the browser          |
   | Text   | Any text, up to 1500 characters           | Shows the text                         |
   | Email  | Recipient, and optionally subject and body | Opens a new email                      |
   | Phone  | A phone number                            | Offers to call the number              |
   | SMS    | A phone number and optional message       | Opens a new text message               |
   | Wi-Fi  | Network name, security type and password  | Offers to join the network             |

3. Under **Appearance**, you can change:
   - **Code colour** and **Background**. The code must be darker than the background with at least 4:1 contrast, otherwise many scanners fail.
   - **Error correction** (L, M, Q, H). Higher levels survive more damage but make the code denser.
   - **Target size** in pixels (128 to 2048) and the **quiet zone** (the white border, 2 to 10 modules).
   - **Logo**. An optional PNG or JPEG, up to 2 MB, placed in the centre. Adding a logo switches error correction to H automatically, and the logo can cover at most 20% of the code's width.
4. The preview on the right updates as you type. Under it you will see:
   - **Decode check passed** or **failed**. Passed means a scanner library read the image and got back exactly your data.
   - Details such as QR version, module count, output size and the printed size at 300 dpi.
   - Any notes, for example when the code is dense and needs to be printed larger.
5. Click **View full size** to see the code large on screen, which is handy for scanning long codes with your phone.
6. Click **PNG**, **SVG** or **PDF** to download.

### Making a barcode

1. Open the **Barcode** page.
2. Choose a **Format**:

   | Format   | Accepts                                          | Typical use                 |
   |----------|--------------------------------------------------|-----------------------------|
   | EAN-13   | 12 or 13 digits                                  | Retail products worldwide   |
   | EAN-8    | 7 or 8 digits                                    | Small retail packages       |
   | UPC-A    | 11 or 12 digits                                  | Retail in North America     |
   | Code 128 | Letters, digits and symbols, up to 80 characters | Shipping and logistics      |
   | Code 39  | Upper-case letters, digits and `- . $ / + %` and space | Industry, ID badges   |
   | ITF      | An even number of digits, 6 to 80               | Cartons and outer packaging |

3. Enter the **Data to encode**, or click **Use example** to fill in a valid sample.
   - For EAN and UPC you can leave out the last digit and the check digit is calculated for you. If you enter the full number and the check digit is wrong, the app tells you the correct one instead of silently changing it.
   - Code 39 has no lower-case letters, so lower-case input is converted to upper case and you get a note saying so.
4. Adjust bar width, bar height, quiet zone, text size and whether the digits are printed under the bars.
5. Check the preview and the decode result, then download as PNG, SVG or PDF.

### Things to know

- The decode check reads a clean digital image. It is a strong sign the code is correct, but always test a printed code with a real phone before printing many copies.
- Drawing an EAN or UPC number does not register it. Numbers for products sold in shops are issued by GS1.
- Nothing is saved. Once you leave the page, the code is gone unless you downloaded it.
- The app also works without JavaScript. You just press **Generate preview** instead of getting a live preview.

---

## 2. Running it on your own machine

### Requirements

- Python 3.12 or newer (Django 6 needs at least 3.12)
- Git
- No database, Docker or system libraries are needed. All dependencies install with pip.

### Step 1: Get the code

```bash
git clone https://github.com/Hanzala-Nadeem/codeforge.git
cd codeforge
```

### Step 2: Create a virtual environment

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell refuses to run the activate script, run this once and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install the dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Create your settings file

Copy the example file to `.env`.

Windows (PowerShell):

```powershell
Copy-Item .env.example .env
```

macOS / Linux:

```bash
cp .env.example .env
```

The defaults are fine for running locally. `.env` is listed in `.gitignore`, so it never gets committed.

### Step 5: Start the server

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000 in your browser. There are no migrations to run because the app has no database.

### Configuration

All settings are read from environment variables (or from `.env`):

| Variable                         | Default               | Meaning |
|----------------------------------|-----------------------|---------|
| `CODEFORGE_DEBUG`                | `0`                   | `1` for local development. Keep it `0` in production. |
| `CODEFORGE_SECRET_KEY`           | none                  | Required when debug is off. Use a long random string. |
| `CODEFORGE_ALLOWED_HOSTS`        | `localhost,127.0.0.1` | Comma-separated host names the site is served on. |
| `CODEFORGE_CSRF_TRUSTED_ORIGINS` | empty                 | Comma-separated origins, for example `https://example.com`, when served over HTTPS. |
| `CODEFORGE_SSL_REDIRECT`         | `1`                   | Only used when debug is off. Set to `0` if your host already handles HTTPS redirects. |

To generate a secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

### Running in production

1. Set `CODEFORGE_DEBUG=0`, a real `CODEFORGE_SECRET_KEY`, and your domain in `CODEFORGE_ALLOWED_HOSTS` and `CODEFORGE_CSRF_TRUSTED_ORIGINS`.
2. Collect the static files:

   ```bash
   python manage.py collectstatic --noinput
   ```

3. Point your host's WSGI configuration at `config.wsgi.application`. WhiteNoise serves the static files, so no separate static file server is needed.

The app is a good fit for small free hosts such as PythonAnywhere, since it needs no database and no background workers.

### Common problems

| Problem | Fix |
|---------|-----|
| `ImproperlyConfigured: Set CODEFORGE_SECRET_KEY` | Debug is off and no secret key is set. Create `.env` from `.env.example` or set the variable. |
| `DisallowedHost` / 400 Bad Request | Add the host name you are using to `CODEFORGE_ALLOWED_HOSTS`. |
| Page has no styling with debug off | Run `python manage.py collectstatic`. |
| "Decode check unavailable" | `zxing-cpp` did not install. Run `pip install zxing-cpp` and check that your Python version has a wheel for it. |

---

## 3. Architecture

### Overview

CodeForge is a single Django project with one app, `generator`. It has no database, no user accounts and no sessions. Every request carries everything needed to build the code, and the response is either an HTML page, a small JSON object with preview HTML, or the downloaded file.

The code is split into layers, and each layer only talks to the one below it:

```
Browser
  |
  |  form POST (download)  or  fetch POST /api/preview/<mode>/ (live preview)
  v
views.py          HTTP only: picks the form, returns a page, JSON or a file
  |
  v
forms.py          Reads and validates input, builds the exact text to encode
  |
  v
generation.py     Joins a valid form to the right renderer and runs the decode check
  |
  v
services/         Pure Python, no Django: payloads, colours, logo, QR, barcodes, decode check
```

Because `services/` does not import Django, the encoding and rendering code can be reused outside the web app (in a script or another framework) without changes.

### Folder structure

```
codeforge/
├── manage.py
├── requirements.txt
├── .env.example
├── config/
│   ├── settings.py          Settings read from environment variables, security headers, upload limits
│   ├── urls.py              Sends every URL to the generator app
│   └── wsgi.py              Entry point for the production server
├── generator/
│   ├── apps.py
│   ├── urls.py              /, /barcode/, /about/, /api/preview/<mode>/
│   ├── views.py             Page views, preview endpoint, file downloads
│   ├── forms.py             QRForm and BarcodeForm with all validation
│   ├── generation.py        Builds a Generated result from a valid form
│   ├── middleware.py        Rejects requests larger than 3 MB
│   └── services/
│       ├── payloads.py      URL, text, email, phone, SMS and Wi-Fi encoding
│       ├── colors.py        Hex parsing and contrast check
│       ├── logo.py          Logo validation with Pillow
│       ├── qr.py            QRRenderer: sizing, logo placement, PNG/SVG/PDF
│       ├── barcodes.py      Formats, check digits, BarcodeRenderer
│       └── decode_check.py  Reads the generated image back with ZXing-C++
├── templates/
│   ├── base.html            Page shell: header, navigation, footer
│   └── generator/
│       ├── qr.html          QR page
│       ├── barcode.html     Barcode page
│       ├── about.html       "How it works" page
│       ├── _preview.html    Preview panel, used by full pages and the JSON endpoint
│       ├── _check.html      Decode check badge
│       ├── _field.html      One form field with label, help text and error
│       ├── _modes.html      QR / Barcode tabs
│       ├── _empty.html      Empty preview state
│       └── _mark.svg        Logo mark
└── static/
    ├── css/app.css          All styles
    ├── js/workspace.js      Live preview and full-size view
    └── img/favicon.svg
```

### Request flow

**Live preview.** When you type, `workspace.js` waits 300 ms after the last keystroke, then posts the whole form to `/api/preview/qr/` or `/api/preview/barcode/`. Any request still in flight is cancelled, and a counter makes sure an older response can never replace a newer one. The `preview` view validates the form and returns `{"ok": true, "html": "..."}` with the rendered `_preview.html`, or `{"ok": false, "errors": {...}}` with status 400. The script then swaps in the new preview or shows the errors next to the fields.

**Download.** The PNG, SVG and PDF buttons are normal submit buttons with `name="download"`. The form is posted to the page URL, the view validates it, builds the code, and returns the file with a `Content-Disposition: attachment` header. This works with JavaScript turned off.

**Example: a Wi-Fi QR code**

1. The form receives SSID `Home`, security `WPA`, password `secret123`.
2. `QRForm.clean()` sees the content type is Wi-Fi and calls `payloads.wifi_payload()`, which checks the password length for WPA (8 to 63 characters), escapes special characters and returns `WIFI:T:WPA;S:Home;P:secret123;;`.
3. `generation.build_qr()` creates a `QRRenderer` with that text and the chosen style.
4. `QRRenderer` asks Segno for the smallest QR version that fits at the chosen error correction, then picks a whole-number pixel size per module so the image is never blurred.
5. `decode_check.check_qr()` reads the PNG with ZXing-C++ and compares the result with the original text.
6. The view renders the preview, or returns the file in the requested format.

**Example: an EAN-13 barcode**

1. The form receives `590123412345` (12 digits).
2. `barcodes.validate("ean13", ...)` calculates the GS1 check digit `7` and returns `5901234123457` with a note that the digit was added.
3. `BarcodeRenderer` draws the bars with python-barcode at 300 dpi using the chosen bar width, height and quiet zone.
4. `decode_check.check_barcode()` reads the image back, limited to the EAN-13 format, and compares.

### What each main file does

**`generator/views.py`**
Keeps a small table, `WORKSPACES`, that maps each mode (`qr`, `barcode`) to its form class, builder function and template. One shared function handles both pages: on GET it shows an empty form, on POST it validates, builds the code and either shows the preview or returns a download. The `preview` view does the same work but returns JSON.

**`generator/forms.py`**
`QRForm` has fields for every content type, but `clean()` only validates the fields of the selected type and turns them into the final text through `payloads.py`. It also forces error correction to H when a logo is uploaded. `BarcodeForm` passes the data to `barcodes.validate()`. Both share `StyleFieldsMixin`, which handles the two colour fields and the contrast check, and links each input to its error message for screen readers.

**`generator/generation.py`**
Defines `Generated`, the single result object passed to templates and to downloads. It holds the renderer, a preview PNG, the decode check result, a list of facts (version, size, print size), notes and a file name. `build_qr()` and `build_barcode()` create it from a valid form. `generate()` catches rendering errors and turns them into form errors, so the user sees a message instead of a server error.

**`generator/services/qr.py`**
`QRRenderer` wraps Segno. Main points:
- Modules are always a whole number of pixels, at least 6 px each. The output size is the closest match to the requested size, and a note explains any difference.
- Codes at version 10 or higher are marked as dense, with a recommended minimum print width of 0.5 mm per module.
- With a logo, the centre area is cleared and the logo is placed on a background pad, never larger than 20% of the code's width.
- Text is always encoded as UTF-8 so non-English text scans correctly on phones.

**`generator/services/barcodes.py`**
Holds the list of supported formats with their labels, descriptions and example values. `validate()` applies the rules for each format. `BarcodeRenderer` builds the image with python-barcode's `ImageWriter` for PNG and PDF, and `SVGWriter` for SVG.

**`generator/services/decode_check.py`**
Converts the image to greyscale and reads it with ZXing-C++, restricted to the expected format. It returns `passed`, `failed` or `unavailable` with a short message. UPC-A is also accepted when read as EAN-13 with a leading 0, since that is the same number.

**`generator/middleware.py`**
Django's own size limits do not count uploaded files, so this middleware checks `Content-Length` and rejects anything over 3 MB with status 413 before the body is read. Uploads are kept in memory only and never written to disk.

**`static/js/workspace.js`**
Handles the live preview (debounce, cancel, ordering), keeps colour and range readouts in sync, fills the barcode example, and opens the full-size view in a `<dialog>`. Without JavaScript the page still works through normal form posts.

**`static/css/app.css`**
All styling. The field groups for each QR content type are hidden by default and the selected one is shown with the CSS `:has()` selector, so switching types needs no JavaScript.

### Libraries and why they were chosen

| Library        | Used for | Why |
|----------------|----------|-----|
| Django 6       | Web framework | Forms with built-in validation, CSRF protection, templates, and built-in Content Security Policy support. |
| Segno          | QR codes | Pure Python, follows the QR standard closely, picks the smallest version automatically, and writes clean SVG. |
| python-barcode | Barcodes | Supports the common 1D formats and writes both images and SVG. |
| Pillow         | Images | Checks uploaded logos, places the logo on the QR code, and writes PNG and PDF. |
| zxing-cpp      | Decode check | A fast, widely used scanner library with ready-made wheels, so no system packages are needed. |
| WhiteNoise     | Static files | Serves CSS, JS and images in production without a separate web server. |
| python-dotenv  | Settings | Loads `.env` for local development. |

### Validation rules

| Input | Rule |
|-------|------|
| URL | `https://` is added if missing. Must be http or https and pass Django's URL validator. |
| Email | Valid address. Subject and body are URL-encoded into a `mailto:` link. |
| Phone / SMS | Spaces, dashes and brackets removed. 3 to 15 digits, optional leading `+`. |
| Wi-Fi | Network name at most 32 bytes. WPA passwords 8 to 63 characters. WEP passwords 5 or 13 characters (or 10 or 26 hex). Open networks take no password. Special characters are escaped. |
| Colours | `#RRGGBB`. Code darker than the background, contrast at least 4:1. |
| Logo | Real PNG or JPEG (checked from the file contents, not the name), at most 2 MB and 2000 x 2000 px, at least 16 x 16 px. |
| EAN-13 / EAN-8 / UPC-A | Digits only. Check digit added if missing, rejected if wrong. |
| ITF | Even number of digits, 6 to 80. |
| Code 128 | Printable ASCII, at most 80 characters. |
| Code 39 | `A-Z 0-9 - . $ / + %` and space, at most 43 characters. |

### Security

- CSRF protection on every form and on the preview endpoint.
- Content Security Policy that only allows the site's own scripts, plus Google Fonts for styles and fonts.
- `X-Frame-Options: DENY`, `nosniff` and a same-origin referrer policy.
- Requests over 3 MB are rejected before they are read. Uploads stay in memory.
- SVG logos are not accepted, since SVG files can contain scripts.
- With debug off: HTTPS redirect, secure cookies and HSTS.
- Downloaded file names are built only from safe characters.

### Limits

- UPC-E is not supported because python-barcode has no UPC-E encoder.
- The decode check is a software read of a perfect digital image, not a test with a phone camera or a printed copy.
- No history or editing. Each code is generated once and not stored.
