from django import forms


class LoginForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "email-input", "placeholder": "Enter your email"}), label="Email"
    )

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "password-input", "placeholder": "Enter your password"}),
        label="Password",
    )
