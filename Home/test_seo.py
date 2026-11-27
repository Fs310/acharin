from html.parser import HTMLParser
from xml.etree import ElementTree

from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Services, Sub_news


class CardTitleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.titles = []
        self._in_heading = False

    def handle_starttag(self, tag, attrs):
        if tag == 'h3':
            self._in_heading = True

    def handle_data(self, data):
        if self._in_heading:
            self.titles.append(data.strip())

    def handle_endtag(self, tag):
        if tag == 'h3':
            self._in_heading = False


@override_settings(ALLOWED_HOSTS=['acharin.ir'])
class SeoEndpointTests(TestCase):
    def assert_ajax_pages(self, path, card_class, titles):
        received_titles = []
        expected_pages = [titles[:4], titles[4:8], titles[8:]]

        for page_number, expected_titles in enumerate(expected_pages, start=1):
            response = self.client.get(
                f'{path}?page={page_number}',
                secure=True,
                HTTP_HOST='acharin.ir',
                HTTP_X_REQUESTED_WITH='XMLHttpRequest',
            )

            self.assertEqual(response.status_code, 200)
            payload = response.json()
            self.assertEqual(payload['has_next'], page_number < len(expected_pages))
            self.assertEqual(payload['html'].count(f'<article class="{card_class}">'), len(expected_titles))

            parser = CardTitleParser()
            parser.feed(payload['html'])
            self.assertEqual(parser.titles, expected_titles)
            received_titles.extend(parser.titles)

        self.assertEqual(received_titles, titles)

    def test_robots_txt_points_to_sitemap(self):
        response = self.client.get(reverse('robots_txt'), secure=True, HTTP_HOST='acharin.ir')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/plain; charset=utf-8')
        self.assertIn('Sitemap: https://acharin.ir/sitemap.xml', response.content.decode())

    def test_canonical_keeps_page_number_and_discards_other_query_parameters(self):
        response = self.client.get('/service?page=2&width=768', secure=True, HTTP_HOST='acharin.ir')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<link rel="canonical" href="https://acharin.ir/service?page=2">', html=True)

    def test_service_page_size_is_four_for_any_width(self):
        services = [Services.objects.create(title=f'Service {index}') for index in range(9)]

        narrow = self.client.get('/service?page=2&width=320', secure=True, HTTP_HOST='acharin.ir')
        wide = self.client.get('/service?page=2&width=1920', secure=True, HTTP_HOST='acharin.ir')

        self.assertEqual(narrow.status_code, 200)
        self.assertEqual(wide.status_code, 200)
        narrow_ids = [item.pk for item in narrow.context['page_obj']]
        wide_ids = [item.pk for item in wide.context['page_obj']]
        self.assertEqual(narrow_ids, wide_ids)
        self.assertEqual(len(narrow_ids), 4)

    def test_article_page_size_is_four_for_any_width(self):
        articles = [
            Sub_news.objects.create(sub_titer=f'Article {index}', slug=f'article-{index}')
            for index in range(9)
        ]

        narrow = self.client.get('/new?page=2&width=320', secure=True, HTTP_HOST='acharin.ir')
        wide = self.client.get('/new?page=2&width=1920', secure=True, HTTP_HOST='acharin.ir')

        self.assertEqual(narrow.status_code, 200)
        self.assertEqual(wide.status_code, 200)
        narrow_ids = [item.pk for item in narrow.context['page_obj']]
        wide_ids = [item.pk for item in wide.context['page_obj']]
        self.assertEqual(narrow_ids, wide_ids)
        self.assertEqual(len(narrow_ids), 4)

    def test_ajax_service_pages_return_four_then_final_remainder_without_gaps(self):
        Services.objects.all().delete()
        titles = [f'Service item {index}' for index in range(9)]
        for title in titles:
            Services.objects.create(title=title)

        self.assert_ajax_pages('/service', 'service-card', titles)

    def test_ajax_article_pages_return_four_then_final_remainder_without_gaps(self):
        Sub_news.objects.all().delete()
        titles = [f'Article item {index}' for index in range(9)]
        for index, title in enumerate(titles):
            Sub_news.objects.create(sub_titer=title, slug=f'article-item-{index}')

        self.assert_ajax_pages('/new', 'blog-card', titles)

    def test_request_alias_uses_one_canonical_url(self):
        response = self.client.get('/request/', secure=True, HTTP_HOST='acharin.ir')

        self.assertContains(response, '<link rel="canonical" href="https://acharin.ir/repair">', html=True)

    def test_account_page_is_noindex(self):
        response = self.client.get('/accounts/', secure=True, HTTP_HOST='acharin.ir')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<meta name="robots" content="noindex,follow">', html=True)

    def test_sitemap_contains_public_services_and_all_articles(self):
        service = Services.objects.create(title='تعمیر یخچال')
        published = Sub_news.objects.create(sub_titer='مقاله منتشرشده', slug='published-article', is_published=True)
        Sub_news.objects.create(sub_titer='مقاله پیش‌نویس', slug='draft-article', is_published=False)

        response = self.client.get(reverse('sitemap'), secure=True, HTTP_HOST='acharin.ir')

        self.assertEqual(response.status_code, 200)
        root = ElementTree.fromstring(response.content)
        locations = [node.text for node in root.findall('{*}url/{*}loc')]
        self.assertIn(f'https://acharin.ir/detail_service/{service.pk}', locations)
        self.assertIn(f'https://acharin.ir/detail_new/{published.slug}', locations)
        self.assertIn('https://acharin.ir/detail_new/draft-article', locations)
