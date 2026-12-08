from django.urls import path

from . import views

urlpatterns = [
    path("", views.qr_workspace, name="qr"),
    path("barcode/", views.barcode_workspace, name="barcode"),
    path("about/", views.about, name="about"),
    path("api/preview/<slug:mode>/", views.preview, name="preview"),
]
