from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts.views import home
from profiles.views import search_page

urlpatterns = [
    path("admin/", admin.site.urls),

    path("", home, name="home"),
    path("search/", search_page, name="global_search"),
    path("jobs/", include("jobs.urls")),
    path("accounts/", include("accounts.urls")),
    path("profiles/", include("profiles.urls")),
    path("notify/", include("notify.urls")),
    path("chatbot/", include("chatbot.urls")),
]

# ============================
# Serve Media Files (Resumes & Images)
# ============================
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
