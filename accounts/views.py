from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import StudentRegistrationForm, CoordinatorRegistrationForm, LoginForm


def register_student(request):
    if request.user.is_authenticated:
        return redirect('placements:dashboard')
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful! Welcome to the Placement Board.')
            return redirect('placements:dashboard')
    else:
        form = StudentRegistrationForm()
    return render(request, 'accounts/register.html', {'form': form, 'title': 'Student Registration'})


def register_coordinator(request):
    if request.user.is_authenticated:
        return redirect('placements:dashboard')
    if request.method == 'POST':
        form = CoordinatorRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Coordinator account created successfully.')
            return redirect('placements:dashboard')
    else:
        form = CoordinatorRegistrationForm()
    return render(request, 'accounts/register.html', {'form': form, 'title': 'Coordinator Registration'})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('placements:dashboard')
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
            return redirect('placements:dashboard')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = LoginForm()
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('accounts:login')


@login_required
def profile(request):
    return render(request, 'accounts/profile.html')
