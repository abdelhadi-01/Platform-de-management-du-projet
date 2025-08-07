from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from users import views as user_views
from projects import views as project_views
from assignments import views as assignment_views  # Ajoutez cette importation
from projects.views import (
    project_delete_view,  # Ajoutez cette importation
    # ... vos autres imports ...
)

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Authentication
    path('register/', user_views.register_view, name='register'),
    path('login/', user_views.login_view, name='login'),
    path('logout/', user_views.logout_view, name='logout'),
    
    # Users
    path('welcome/', user_views.welcome_view, name='welcome'),
    path('profile/', user_views.profile_view, name='profile'),
    
    # Projects
    path('', project_views.home_view, name='home'),
    path('projects/', project_views.project_list_view, name='project_list'),
    path('projects/<int:pk>/', project_views.project_detail_view, name='project_detail'),
    path('projects/new/', project_views.project_create_view, name='project_create'),
    path('projects/<int:pk>/edit/', project_views.project_update_view, name='project_update'),
    path('projects/<int:pk>/delete/', project_views.project_delete_view, name='project_delete'),
    
    # Assignments
    path('projects/<int:project_pk>/assign/', assignment_views.assignment_create_view, name='assignment_create'),
    path('assignments/<int:pk>/edit/', assignment_views.assignment_update_view, name='assignment_update'),
    path('assignments/<int:pk>/delete/', assignment_views.assignment_delete_view, name='assignment_delete'),
    path('workload/', assignment_views.workload_view, name='workload'),
    path('workload/pdf/', assignment_views.export_workload_pdf, name='export_workload_pdf'),
    path('workload/excel/', assignment_views.export_workload_excel, name='export_workload_excel'),

    path('projects/', include('projects.urls')), 
         
]