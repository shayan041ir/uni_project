from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import CustomerProfile

STYLE = 'w-full rounded-xl border border-white/10 bg-white/5 px-4 py-3 text-white placeholder:text-white/35 focus:border-emerald-400 focus:outline-none'


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(label='نام', max_length=80)
    last_name = forms.CharField(label='نام خانوادگی', max_length=80)
    email = forms.EmailField(label='ایمیل')

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')
        labels = {'username': 'نام کاربری', 'password1': 'رمز عبور', 'password2': 'تکرار رمز عبور'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = STYLE

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            CustomerProfile.objects.get_or_create(user=user)
        return user


class CheckoutForm(forms.Form):
    full_name = forms.CharField(label='نام و نام خانوادگی گیرنده', max_length=120)
    phone = forms.RegexField(label='شماره موبایل', regex=r'^09\d{9}$', error_messages={'invalid': 'شماره موبایل باید با 09 شروع شود و ۱۱ رقم باشد.'})
    address = forms.CharField(label='نشانی کامل', widget=forms.Textarea(attrs={'rows': 3}))
    postal_code = forms.CharField(label='کد پستی', max_length=20, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = STYLE


class ProfileForm(forms.Form):
    first_name = forms.CharField(label='نام', max_length=80)
    last_name = forms.CharField(label='نام خانوادگی', max_length=80)
    email = forms.EmailField(label='ایمیل')
    phone = forms.RegexField(label='موبایل', regex=r'^09\d{9}$', error_messages={'invalid': 'شماره موبایل معتبر نیست.'})
    address = forms.CharField(label='نشانی پیش‌فرض', widget=forms.Textarea(attrs={'rows': 3}), required=False)
    postal_code = forms.CharField(label='کد پستی', max_length=20, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = STYLE

