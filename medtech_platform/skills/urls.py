from django.urls import path
from . import views

urlpatterns = [
    # Ajoutez vos URLs skills ici
    # Exemple :
    path('', views.skill_list, name='skill_list'),
]