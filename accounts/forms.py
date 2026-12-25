import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm
from django.contrib.auth.password_validation import password_validators_help_text_html

from .models import User


class EmailLoginForm(AuthenticationForm):
    username = forms.EmailField(
        label="Email", widget=forms.EmailInput(attrs={"autocomplete": "username", "autofocus": True})
    )
    password = forms.CharField(
        label="Password", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    error_messages = {
        "invalid_login": "Email atau password salah, atau akun sudah nonaktif.",
        "inactive": "Akun sudah nonaktif. Hubungi admin.",
    }

    def clean_username(self):
        return User.objects.normalize_email(self.cleaned_data["username"])


class ChangeTemporaryPasswordForm(SetPasswordForm):
    new_password1 = forms.CharField(
        label="Password baru", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text=password_validators_help_text_html,
    )
    new_password2 = forms.CharField(
        label="Ketik ulang password baru", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    error_messages = {"password_mismatch": "Kedua password baru harus sama."}

    def clean(self):
        data = super().clean()
        if data.get("new_password1") and self.user.check_password(data["new_password1"]):
            self.add_error("new_password1", "Gunakan password yang berbeda.")
        return data


class AdminPasswordChangeForm(ChangeTemporaryPasswordForm):
    old_password = forms.CharField(
        label="Password lama", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "autofocus": True}),
    )
    field_order = ["old_password", "new_password1", "new_password2"]

    def clean_old_password(self):
        password = self.cleaned_data["old_password"]
        if not self.user.check_password(password):
            raise forms.ValidationError("Password lama salah.")
        return password


class ActionForm(forms.Form):
    request_id = forms.UUIDField(widget=forms.HiddenInput)


class CreateWorkerForm(ActionForm):
    first_name = forms.CharField(label="Nama", max_length=150)
    email = forms.EmailField(label="Email", max_length=254)
    whatsapp = forms.CharField(
        label="Nomor WhatsApp (opsional)", max_length=32, required=False,
        widget=forms.TextInput(attrs={"inputmode": "tel", "autocomplete": "tel"}),
    )

    def clean_email(self):
        return User.objects.normalize_email(self.cleaned_data["email"])

    def clean_whatsapp(self):
        number = re.sub(r"[\s()-]", "", self.cleaned_data["whatsapp"])
        if not number:
            return ""
        if number.startswith("0"):
            number = "+62" + number[1:]
        if not re.fullmatch(r"\+[1-9][0-9]{7,14}", number):
            raise forms.ValidationError("Masukkan nomor dengan kode negara, misalnya +6281234567890.")
        return number


class VersionedActionForm(ActionForm):
    version = forms.IntegerField(min_value=0, widget=forms.HiddenInput)


class UpdateWorkerForm(VersionedActionForm):
    confirm_running = forms.BooleanField(
        label="Saya sudah memeriksa project yang masih berjalan.", required=False,
    )



class BackupForm(forms.Form):
    password = forms.CharField(
        label="Password akun admin", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )
    secret = forms.CharField(
        label="Frasa sandi backup", min_length=16, max_length=256, strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    confirm = forms.CharField(
        label="Ulangi frasa sandi backup", strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean(self):
        data = super().clean()
        if "secret" in data:
            if len(data["secret"].strip()) < 16:
                self.add_error("secret", "Gunakan minimal 16 karakter selain spasi di tepi.")
            elif data["secret"] == data.get("password"):
                self.add_error("secret", "Gunakan frasa yang berbeda dari password akun.")
            elif data["secret"] != data.get("confirm"):
                self.add_error("confirm", "Frasa sandi belum sama.")
        return data
