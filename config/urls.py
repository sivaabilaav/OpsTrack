
from django.contrib import admin
from django.urls import path, include


urlpatterns = [

    # Django admin panel
    path("admin/", admin.site.urls),

    # Main application URLs
    path("", include("operations.urls")),

    # API URLs
    path("api/", include("operations.api_urls")),

]
