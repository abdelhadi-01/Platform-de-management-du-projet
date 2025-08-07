from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import CustomUser

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    weekly_availability = forms.IntegerField(
        min_value=1,
        max_value=168,
        initial=40,
        help_text="Disponibilité hebdomadaire en heures"
    )
    
    class Meta:
        model = CustomUser
        fields = ['username', 'email', 'first_name', 'last_name', 'weekly_availability', 'password1', 'password2']
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.weekly_availability = self.cleaned_data['weekly_availability']
        if commit:
            user.save()
        return user

class UserLoginForm(AuthenticationForm):
    username = forms.CharField(label='Nom d\'utilisateur ou Email')