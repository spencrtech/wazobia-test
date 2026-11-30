from django.shortcuts import render, redirect, reverse  # noqa
from django.contrib.auth import authenticate, login
from .forms import LoginForm


def login_view(request):
    next = request.GET.get("next", "/schema/swagger/")
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data["email"]
            password = form.cleaned_data["password"]
            # Authenticate the user
            user = authenticate(request, username=email, password=password)

            if user is not None:
                # If authentication is successful, log in the user
                login(request, user)
                return redirect(next) if next else redirect("swagger_schema")  # Redirect to swagger after login
            else:
                # If authentication fails, return an error message
                form.add_error(None, "Invalid email or password")
    else:
        if request.user.is_authenticated:
            return redirect(next) if next else redirect("swagger_schema")
        form = LoginForm()

    return render(request, "api_auth.html", {"form": form})
