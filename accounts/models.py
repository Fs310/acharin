from datetime import datetime, time

from django.db import models
from django.contrib.auth.models import User
from django import forms
from django.forms import ModelForm
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver
import jdatetime


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name='کاربر')
    city = models.CharField(max_length=100, blank=True, null=True, verbose_name='شهر')
    village = models.CharField(max_length=100, blank=True, null=True, verbose_name='روستا')
    address = models.TextField(blank=True, null=True, verbose_name='آدرس کامل محل خدمت')
    tel = models.CharField(max_length=11, blank=True, null=True, verbose_name='تلفن')
    date_birthday = models.DateTimeField(blank=True, null=True, verbose_name='تاریخ تولد')
    img_profile = models.ImageField(upload_to='profile', default='professional-img.png', verbose_name='عکس کاربر')

    class Meta:
        verbose_name = 'پروفایل'
        verbose_name_plural = " پروفایل ها"

    def __str__(self):
        return self.user.username


class JalaliDateTimeField(forms.DateTimeField):
    def to_python(self, value):
        if value in self.empty_values or isinstance(value, (datetime,)):
            return super().to_python(value)

        normalized_value = str(value).strip().translate(
            str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
        )
        for date_format in ('%Y/%m/%d', '%Y-%m-%d'):
            try:
                jalali_date = jdatetime.datetime.strptime(normalized_value, date_format).date()
                return datetime.combine(jalali_date.togregorian(), time.min)
            except (TypeError, ValueError, OverflowError):
                continue

        return super().to_python(value)


@receiver(post_save, sender=User)
def save_profile_user(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


class FormProfile(ModelForm):
    date_birthday = JalaliDateTimeField(
        required=False,
        label='تاریخ تولد',
        widget=forms.TextInput(attrs={'inputmode': 'numeric', 'placeholder': '۱۴۰۵/۰۹/۰۷'}),
    )

    city = forms.CharField(
        max_length=100,
        required=True,
        label='شهر',
    )
    village = forms.CharField(
        max_length=100,
        required=False,
        label='روستا (اختیاری)',
    )
    address = forms.CharField(
        required=True,
        label='آدرس کامل محل خدمت',
        widget=forms.Textarea,
    )

    class Meta:
        model = Profile
        fields = ['city', 'village', 'address', 'tel', 'img_profile', 'date_birthday']


class FormUser(ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']

