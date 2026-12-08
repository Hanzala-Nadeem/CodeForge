from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse

MESSAGE = "The request is too large. Logos must be 2 MB or smaller."


class RequestSizeLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        try:
            length = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        if length > settings.CODEFORGE_MAX_REQUEST_BYTES:
            if request.path.startswith("/api/"):
                return JsonResponse({"ok": False, "errors": {"logo": [MESSAGE]}}, status=413)
            return HttpResponse(MESSAGE, status=413, content_type="text/plain; charset=utf-8")
        return self.get_response(request)
