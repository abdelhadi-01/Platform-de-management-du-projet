from django.urls import path
from . import views

urlpatterns = [
path('workload/', views.workload_view, name='workload'),
]