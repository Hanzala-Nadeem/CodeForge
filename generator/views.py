from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import BarcodeForm, QRForm
from .generation import FORMATS, Generated, build_barcode, build_qr, generate
from .services import barcodes

WORKSPACES = {
    "qr": (QRForm, build_qr, "generator/qr.html"),
    "barcode": (BarcodeForm, build_barcode, "generator/barcode.html"),
}


def _download(result: Generated, fmt: str) -> HttpResponse:
    data, content_type, filename = result.file(fmt)
    response = HttpResponse(data, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response["Cache-Control"] = "no-store"
    return response


def _workspace(request: HttpRequest, mode: str) -> HttpResponse:
    form_class, builder, template = WORKSPACES[mode]
    result = None
    if request.method == "POST":
        form = form_class(request.POST, request.FILES)
        if form.is_valid():
            result = generate(form, builder)
            fmt = request.POST.get("download")
            if result is not None and fmt in FORMATS:
                return _download(result, fmt)
    else:
        form = form_class()
    context = {"form": form, "result": result, "mode": mode, "symbologies": barcodes.SYMBOLOGIES.values()}
    return render(request, template, context)


@require_http_methods(["GET", "POST"])
def qr_workspace(request: HttpRequest) -> HttpResponse:
    return _workspace(request, "qr")


@require_http_methods(["GET", "POST"])
def barcode_workspace(request: HttpRequest) -> HttpResponse:
    return _workspace(request, "barcode")


@require_POST
def preview(request: HttpRequest, mode: str) -> JsonResponse:
    if mode not in WORKSPACES:
        return JsonResponse({"ok": False, "errors": {"__all__": ["Unknown generator."]}}, status=404)
    form_class, builder, _ = WORKSPACES[mode]
    form = form_class(request.POST, request.FILES)
    result = generate(form, builder) if form.is_valid() else None
    if result is None:
        errors = {name: [e["message"] for e in errs] for name, errs in form.errors.get_json_data().items()}
        return JsonResponse({"ok": False, "errors": errors}, status=400)
    html = render_to_string("generator/_preview.html", {"result": result, "mode": mode}, request=request)
    return JsonResponse({"ok": True, "html": html})


@require_GET
def about(request: HttpRequest) -> HttpResponse:
    return render(request, "generator/about.html", {"mode": "about"})
