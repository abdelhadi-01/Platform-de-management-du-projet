from django.shortcuts import render

# Create your views here.
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import UserRegistrationForm, UserLoginForm
from .models import CustomUser

def register_view(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Bienvenue {user.username} chez MedTech!')
            return redirect('welcome')
    else:
        form = UserRegistrationForm()
    return render(request, 'users/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Bienvenue {user.username}!')
                return redirect('home')
    else:
        form = UserLoginForm()
    return render(request, 'users/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, 'Vous avez été déconnecté.')
    return redirect('login')

@login_required
def welcome_view(request):
    return render(request, 'users/welcome.html', {'user': request.user})

@login_required
def profile_view(request):
    user = request.user
    try:
        # Calcul des heures
        total_hours = sum(
            assignment.estimated_hours 
            for assignment in user.assignments.all()
        ) if hasattr(user, 'assignments') else 0
        
        # Calcul du pourcentage de disponibilité
        weekly_availability = getattr(user, 'weekly_availability', 0)
        availability_percentage = (total_hours / weekly_availability * 100) if weekly_availability > 0 else 0
        
        context = {
            'user': user,
            'total_hours': total_hours,
            'weekly_availability': weekly_availability,
            'availability_percentage': availability_percentage,
        }
        return render(request, 'users/profile.html', context)
        
    except Exception as e:
        # En production, utilisez logging au lieu de print
        print(f"Error in profile view: {str(e)}")
        context = {
            'user': user,
            'total_hours': 0,
            'weekly_availability': 0,
            'availability_percentage': 0,
        }
        return render(request, 'users/profile.html', context)