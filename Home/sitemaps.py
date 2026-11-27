from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .models import Services, Sub_news


class StaticPagesSitemap(Sitemap):
    protocol = 'https'
    priority = 0.7
    changefreq = 'monthly'

    def items(self):
        return [
            'home:homes',
            'home:services',
            'home:new',
            'home:comments',
            'home:about',
            'home:contact',
            'home:clients',
        ]

    def location(self, item):
        return reverse(item)


class ServiceSitemap(Sitemap):
    protocol = 'https'
    changefreq = 'monthly'
    priority = 0.8

    def items(self):
        return Services.objects.all().order_by('pk')

    def location(self, item):
        return reverse('home:detail_service', args=[item.pk])

    def lastmod(self, item):
        return item.update_date


class ArticleSitemap(Sitemap):
    protocol = 'https'
    changefreq = 'monthly'
    priority = 0.7

    def items(self):
        return Sub_news.objects.all().order_by('-sub_update_date')

    def location(self, item):
        return reverse('home:detail_new', args=[item.slug])

    def lastmod(self, item):
        return item.sub_update_date


sitemaps = {
    'static': StaticPagesSitemap,
    'services': ServiceSitemap,
    'articles': ArticleSitemap,
}
