"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views. Home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from django.http import HttpResponse
from django.urls import reverse
from django.views.decorators.http import require_GET

from Home.sitemaps import sitemaps


@require_GET
def robots_txt(request):
    sitemap_url = f"https://acharin.ir{reverse('sitemap')}"
    return HttpResponse(
        f"User-agent: *\nAllow: /\nSitemap: {sitemap_url}\n",
        content_type='text/plain; charset=utf-8',
    )


urlpatterns = [
                  path('robots.txt', robots_txt, name='robots_txt'),
                  path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
                  path('admin/', admin.site.urls),
                  path('', include('Home.urls', namespace='home')),
                  path('accounts/', include("accounts.urls", namespace='accounts')),
              ] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) + static(settings.MEDIA_URL,
                                                                                           document_root=settings.MEDIA_ROOT)
