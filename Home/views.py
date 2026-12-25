from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.http import JsonResponse
from django.db.models import Avg
from urllib.parse import unquote

from .models import *
from .form import *
from accounts.models import *
import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def home(request):
    user = request.user

    if user.is_authenticated:
        profiles, _ = Profile.objects.get_or_create(user=user)
        form_profile = FormProfile(instance=profiles)
        form_user = FormUser(instance=user)
    else:
        form_profile = None
        form_user = None

    service = Services.objects.all()[:5]
    news = Sub_news.objects.all()[:4]
    review = Review.objects.filter(is_approved=True).select_related('factor__client_fact', 'service')[:5]
    return render(request, 'Home/home.html', {
        'service': service,
        'form_user': form_user,
        'form_profile': form_profile,
        'news': news,
        'review': review,
    })


def service(request):
    services = Services.objects.all().order_by('pk')
    paginator = Paginator(services, 4)
    page_obj = paginator.get_page(request.GET.get('page'))

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        html = render_to_string(
            "Home/partials/service_cards.html",
            {'page_obj': page_obj},
            request=request
        )
        return JsonResponse({
            "html": html,
            "has_next": page_obj.has_next()
        })

    return render(request, 'Home/service.html', {'page_obj': page_obj})


def detail_service(request, id):
    service_detail = get_object_or_404(Services, id=id)
    return render(request, 'Home/detail_service.html', {'service': service_detail})


def new(request):
    sub_news = Sub_news.objects.all().order_by('pk')
    paginator = Paginator(sub_news, 4)
    page_obj = paginator.get_page(request.GET.get('page'))

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        html = render_to_string(
            "Home/partials/news_cards.html",
            {'page_obj': page_obj},
            request=request
        )
        return JsonResponse({
            "html": html,
            "has_next": page_obj.has_next()
        })

    return render(request, 'Home/news.html', {
        'sub_news': page_obj,
        'page_obj': page_obj,
    })


def detail_new(request, slug):
    slug = unquote(slug)

    new_detail = get_object_or_404(Sub_news, slug=slug)
    related_articles = Sub_news.objects.exclude(pk=new_detail.pk)[:5]
    all_articles = Sub_news.objects.exclude(pk=new_detail.pk)[:10]

    description = new_detail.sub_description or ""
    lines = description.splitlines()
    first_line = lines[0] if lines else ""
    remaining_description = "\n".join(lines[1:]) if len(lines) > 1 else ""

    return render(request, 'Home/detail_new.html', {
        'new': new_detail,
        'related_articles': related_articles,
        'all_articles': all_articles,
        'first_line': first_line,
        'remaining_description': remaining_description,
    })


def search_results(request):
    return None


def clients(request):
    if request.method == 'POST':
        client_form = ClientForm(request.POST)
        request_form = ServiceRequestForm(request.POST)

        client_valid = client_form.is_valid()
        request_valid = request_form.is_valid()

        print("CLIENT ERRORS:", client_form.errors)
        print("REQUEST ERRORS:", request_form.errors)

        if client_valid and request_valid:
            tel = client_form.cleaned_data['tel']
            cname = client_form.cleaned_data['Cname']
            today = timezone.localdate()

            client = Client.objects.filter(tel=tel).first()

            if client is None:
                client = Client.objects.create(
                    Cname=cname,
                    tel=tel,
                    user=request.user if request.user.is_authenticated else None
                )
            elif request.user.is_authenticated and client.user is None:
                client.user = request.user
                client.save(update_fields=['user'])

            if ServiceRequest.objects.filter(
                    client=client,
                    request_date=today
            ).exists():
                messages.error(
                    request,
                    'شما امروز قبلاً یک درخواست ثبت کرده‌اید.'
                )
                return redirect('home:homes')

            service_request = request_form.save(commit=False)
            service_request.client = client
            service_request.save()

            # ساخت جزئیات درخواست از روی فیلدهای فرم
            request_details = []

            for field_name, value in request_form.cleaned_data.items():
                field = request_form.fields[field_name]

                if field.widget.is_hidden or value is None or value == '':
                    continue

                display_method = getattr(
                    service_request,
                    f'get_{field_name}_display',
                    None
                )

                if callable(display_method):
                    value = display_method()
                elif isinstance(value, (list, tuple)):
                    value = ', '.join(map(str, value))

                request_details.append(
                    f"{field.label or field_name}: {value}"
                )

            email_body = f"""
یک درخواست تعمیر جدید در اچارین ثبت شده است.

نام مشتری: {cname}
شماره تماس: {tel}

جزئیات درخواست:
{chr(10).join(request_details)}

تاریخ ثبت: {timezone.localtime().strftime('%Y-%m-%d %H:%M')}
"""

            # ارسال ایمیل اطلاع‌رسانی به کارفرما
            try:
                send_mail(
                    subject='درخواست تعمیر جدید - اچارین',
                    message=email_body,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=['masoodsalar68@gmail.com'],
                    fail_silently=False,
                )
            except Exception:
                logger.exception(
                    "Failed to send service request notification email."
                )

            messages.success(
                request,
                'درخواست شما با موفقیت ثبت شد.'
            )

            return redirect('home:homes')

    else:
        client_form = ClientForm()
        request_form = ServiceRequestForm()

    return render(request, 'Home/request.html', {
        'client_form': client_form,
        'request_form': request_form,
    })


def comments(request):
    comment = Review.objects.filter(is_approved=True).select_related('factor__client_fact', 'service').order_by(
        '-created_at')
    avg_rating = comment.aggregate(average=Avg('rating'))['average']
    paginator = Paginator(comment, 6)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'Home/comment.html', {
        'page_obj': page_obj,
        'avg_rating': avg_rating,
    })


def about(request):
    return render(request, 'Home/about.html')


def contact(request):
    if request.method == 'POST':
        form = ContactMessageForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(
                request,
                'پیام شما با موفقیت ارسال شد.'
            )
            return redirect('home:contact')

        messages.error(
            request,
            'لطفاً اطلاعات واردشده را بررسی کنید.'
        )
    else:
        form = ContactMessageForm()

    return render(request, 'Home/contact.html', {
        'form': form
    })
